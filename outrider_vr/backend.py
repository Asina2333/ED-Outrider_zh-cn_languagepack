"""All OpenVR calls run on the Qt thread."""
import ctypes
import logging
from .transforms import pose, compose, centre


class Backend:
    def __init__(self):
        import openvr as vr
        self.vr = vr
        self.handles = {}
        self.origin = pose()
        self.system = vr.init(vr.VRApplication_Overlay)
        try:
            self.overlay = vr.VROverlay()
            self.poses = (vr.TrackedDevicePose_t * 1)()
        except Exception:
            vr.shutdown()
            raise

    def events(self):
        v = self.vr
        event = v.VREvent_t()
        while self.system.pollNextEvent(event):
            if event.eventType == v.VREvent_Quit:
                self.system.acknowledgeQuit_Exiting()
                raise ConnectionError("SteamVR stopped / 已退出")
            if event.eventType == v.VREvent_SeatedZeroPoseReset:
                self.origin = pose()
                yield "reset"

    def head(self):
        self.system.getDeviceToAbsoluteTrackingPose(self.vr.TrackingUniverseSeated, 0, self.poses)
        if self.poses[0].bPoseIsValid:
            return [tuple(row) for row in self.poses[0].mDeviceToAbsoluteTracking.m]

    def keyboard(self):
        self.overlay.showKeyboardForOverlay(self.handles["tablet"], 0, 0, 0, "Outrider VR", 512, "", 0)

    def typed(self):
        event = self.vr.VREvent_t()
        while self.overlay.pollNextOverlayEvent(self.handles["tablet"], event):
            if event.eventType == self.vr.VREvent_KeyboardDone:
                # pyopenvr 2.18 passes the buffer twice in getKeyboardText().
                buf = ctypes.create_string_buffer(4096)
                self.overlay.function_table.getKeyboardText(buf, len(buf))
                yield buf.value.decode("utf-8")

    def recenter(self):
        head = self.head()
        if head is not None:
            self.origin = centre(head)
            return True
        return False

    def submit(self, name, style, pixels=None):
        ov, v = self.overlay, self.vr
        if name not in self.handles:
            self.handles[name] = ov.createOverlay("org.ed-outrider.vr." + name, "Outrider " + name)
        h = self.handles[name]
        m = pose(**style)
        if not style["follow"]:
            m = compose(self.origin, m)
        mat = v.HmdMatrix34_t()
        for i, row in enumerate(m):
            mat.m[i][:] = row
        if style["follow"]:
            ov.setOverlayTransformTrackedDeviceRelative(h, v.k_unTrackedDeviceIndex_Hmd, mat)
        else:
            ov.setOverlayTransformAbsolute(h, v.TrackingUniverseSeated, mat)
        ov.setOverlayWidthInMeters(h, style["width"])
        ov.setOverlayAlpha(h, style["alpha"])
        if pixels is not None:
            raw, w, height = pixels
            ov.setOverlayRaw(h, ctypes.create_string_buffer(raw, len(raw)), w, height, 4)
        ov.showOverlay(h)

    def hide(self, name):
        if name in self.handles:
            self.overlay.hideOverlay(self.handles[name])

    def close(self):
        for h in self.handles.values():
            try:
                self.overlay.destroyOverlay(h)
            except Exception:
                logging.exception("destroyOverlay")
        self.handles.clear()
        self.vr.shutdown()
