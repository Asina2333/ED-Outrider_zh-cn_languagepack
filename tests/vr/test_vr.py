"""Synthetic only. No SteamVR initialisation, game server or global input."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import json
import sys
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault("QT_QPA_PLATFORM", "windows" if sys.platform == "win32" else "offscreen")
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication
from outrider_vr import config, adapter, transforms, runtime, input, backend, guides, connection
from outrider_vr.settings import Settings

QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
APP = QApplication.instance() or QApplication(["OutriderVR"])


class FakeOpenVR:
    def __init__(self):
        self.frames = {}
        self.markers = {}
        self.origin = transforms.pose()
        self.stopped = False

    def head(self):
        return self.origin

    def events(self):
        if self.stopped:
            raise ConnectionError("stopped")
        return []

    def submit(self, name, style, pixels):
        if pixels:
            raw, w, h = pixels
            assert len(raw) == w*h*4
            assert max(raw[3::4]) > 0
            self.frames[name] = (w, h)

    def hide(self, name):
        self.frames.pop(name, None)

    def guide(self, name, matrix, width, colour, marker):
        self.markers[name] = matrix, width, colour, marker

    def hide_guides(self, keep=()):
        self.markers = {k:v for k,v in self.markers.items() if k in keep}

    def close(self):
        self.frames.clear()


class Tests(unittest.TestCase):
    def test_tablet_empty_queue_returns_to_qt(self):
        import openvr
        b = backend.Backend.__new__(backend.Backend)
        b.vr, b.handles, b.overlay = openvr, {"tablet":1}, Mock()
        # Exercise the installed wrapper without starting SteamVR. Stop the old
        # loop deterministically if it tries to poll after the empty result.
        b.overlay.pollNextOverlayEvent = openvr.IVROverlay.pollNextOverlayEvent.__get__(b.overlay)
        poll = b.overlay.function_table.pollNextOverlayEvent
        poll.side_effect = [0, AssertionError("empty queue polled again")]
        self.assertEqual(list(b.typed()), [])
        poll.assert_called_once()

    def test_tablet_keyboard_once_and_bounded_poll(self):
        import openvr
        b = backend.Backend.__new__(backend.Backend)
        b.vr, b.handles, b.overlay = openvr, {"tablet":1}, Mock()
        event = openvr.VREvent_t()
        event.eventType = openvr.VREvent_KeyboardDone
        poll = b.overlay.pollNextOverlayEvent
        poll.side_effect = [(True,event),(False,event),AssertionError("stale event")]
        def keyboard(buf, size):
            buf.value = "测试".encode()
        b.overlay.function_table.getKeyboardText.side_effect = keyboard
        self.assertEqual(list(b.typed()), ["测试"])
        poll.reset_mock()
        poll.side_effect = [(True,openvr.VREvent_t())]*32 + [AssertionError("unbounded")]
        self.assertEqual(list(b.typed()), [])
        self.assertEqual(poll.call_count,32)

    def test_port_resolution(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"scratch.toml"
            self.assertEqual(connection.configured_port(path), 8025)
            path.write_text('[server]\nport="18025"', encoding="utf-8-sig")
            self.assertEqual(connection.resolve(None, path), "http://127.0.0.1:18025")
            self.assertEqual(connection.resolve(12345, path), "http://127.0.0.1:12345")
            for invalid in (True, 65536, 0, -1, "bad", 2.4):
                with self.assertRaises(ValueError):
                    connection.port_number(invalid)

    def test_start_and_reuse(self):
        url = "http://127.0.0.1:19876"
        with tempfile.TemporaryDirectory() as folder, patch.object(connection.socket,"create_connection") as probe, \
                patch.object(connection.subprocess,"Popen") as start, patch.object(connection,"fetch") as fetch:
            path = Path(folder)/"scratch.toml"
            path.write_text("[server]\nport=19876")
            connection.ensure_server(url, path)
            fetch.assert_called_once_with(url, None)
            start.assert_not_called()
            fetch.side_effect = ValueError("not Outrider")
            with self.assertRaises(ValueError):
                connection.ensure_server(url, path)
            start.assert_not_called()
            probe.side_effect = ConnectionRefusedError()
            connection.ensure_server(url, path)
            self.assertEqual(start.call_args.args[0][-2:], ["--port","19876"])
            self.assertEqual(start.call_args.kwargs["env"]["OUTRIDER_NO_OVERLAY_WINDOW"], "1")
            probe.side_effect = [ConnectionRefusedError(), Mock(__enter__=Mock(),__exit__=Mock())]
            with self.assertRaises(RuntimeError):
                connection.ensure_server("http://127.0.0.1:19877", path)
            start.assert_called_once()

    def test_gui_reconnect(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(config,"HOME",Path(folder)), \
                patch.object(connection,"configured_port", return_value=19876):
            rt = runtime.Runtime(config.defaults(), "http://127.0.0.1:19876", factory=FakeOpenVR)
            window = Settings(rt)
            old, browser = Mock(), Mock()
            rt.future, rt.tablet, rt.data = old, browser, adapter.sample("en")
            window.connect_port(19877)
            self.assertEqual(connection.override(),19877)
            self.assertTrue(rt.url.endswith(":19877"))
            self.assertIsNone(rt.data)
            old.cancel.assert_called_once()
            browser.close.assert_called_once()
            window.connect_port(None)
            self.assertIsNone(connection.override())
            self.assertTrue(rt.url.endswith(":19876"))
            window.front_tablet()
            self.assertTrue(rt.cfg["tablet"])
            self.assertTrue(rt.cfg["layout"]["tablet"]["follow"])
            self.assertEqual(rt.cfg["layout"]["tablet"]["x"], 0)
            window.close()
            rt.close()

    def test_drag_faces_head(self):
        frame = transforms.pose(.15,.1,-.05,25)
        head = transforms.pose(.25,-.1,.2,15)
        for base in (frame, head):
            p = config.panel("system")
            for x in (-.65, 0, .68):
                p["x"] = x
                guides.face(p, base, head)
                world = transforms.compose(base, transforms.pose(**p))
                expected = guides.unit(guides.sub(guides.position(head), guides.position(world)))
                self.assertAlmostEqual(transforms.dot(expected, [row[2] for row in world]),1)

    def test_beam_and_xyz(self):
        rt = runtime.Runtime(config.defaults(1), "unused", True, FakeOpenVR)
        self.addCleanup(rt.close)
        rt.tick()
        rt.fine = rt.edit = True
        rt.changed = Mock()
        head = transforms.pose()
        vr = rt.scene.backend
        ray = ((.2,-.2,-.25),(0,0,-1))
        target = (.75,.5,.5,"hud")
        rt.point(head,ray,None,False,0)
        self.assertEqual(vr.markers["beam"][2],guides.IDLE)
        rt.point(head,ray,target,False,0)
        self.assertEqual(vr.markers["beam"][2],guides.HOVER)
        rt.point(head,ray,target,True,0)
        self.assertEqual(vr.markers["tip"][2],guides.HELD)
        rt.point(head,((.6,-.2,-.25),ray[1]),None,True,0)
        p = rt.cfg["layout"]["hud"]
        self.assertLess(p["yaw"],0)
        rt.point(head,ray,None,False,0)
        rt.changed.assert_called_once()
        self.assertIn("handle2",vr.markers)
        for i,key in enumerate("xyz"):
            point = guides.position(vr.markers[f"handle{i}"][0])
            new_ray = (ray[0], guides.unit(guides.sub(point,ray[0])))
            rt.point(head,new_ray,None,True,0)
            before = p.copy()
            rt.point(head,((.3,-.1,-.15),new_ray[1]),None,True,0)
            for k in "xyz":
                self.assertAlmostEqual(p[k]-before[k],.05 if k == key else 0)
            rt.point(head,ray,None,False,0)
        rt.stop_pointing()
        self.assertFalse(vr.markers)

    def test_guide_texture_reuse(self):
        import openvr
        b = backend.Backend.__new__(backend.Backend)
        b.vr, b.overlay, b.guides, b.visible_guides = openvr, Mock(), {}, set()
        for c in (guides.IDLE,guides.HOVER,guides.HELD):
            guides.draw(b,transforms.pose(),((.1,0,0),(0,0,-1)),1,c,[],None)
        self.assertEqual(b.overlay.setOverlayRaw.call_count,2)
        self.assertEqual(b.overlay.setOverlayColor.call_count,6)
        b.hide_guides()
        self.assertEqual(b.overlay.hideOverlay.call_count,2)

    def test_contract(self):
        self.assertIsNone(adapter.parse({"version":"v", "same":True}, "v"))
        for data in ({}, None, {"version":"x","same":True},
                     {"version":"v","layout":{}, "panels":[{}]}):
            with self.assertRaises(ValueError):
                adapter.parse(data, "v")
        for url in ("file:///x", "http://example.com", "http://localhost@host/"):
            with self.assertRaises(ValueError):
                adapter.endpoint(url)

    def test_upstream(self):
        vr = FakeOpenVR()
        scene = runtime.Scene(vr)
        cfg = config.defaults()
        cfg["hud"] = True
        for lang in ("en", "zh-CN"):
            data = adapter.parse(adapter.sample(lang), None)
            names = scene.panels(data, cfg)
            self.assertEqual(names, config.POSITIONS.keys() - {"tablet"})
            before = scene.uploads
            cfg["layout"]["strip"]["x"] += .1
            scene.panels(data, cfg)
            self.assertEqual(scene.uploads, before)
            self.assertEqual(set(vr.frames), names)
            scene.retain(scene.panels(dict(data, panels=[]), cfg))
            self.assertFalse(vr.frames)
        data["panels"][0]["id"] = "future"
        self.assertIn("future", scene.panels(data, cfg))

    def test_transform(self):
        m = transforms.pose(.2, .1, -.8, 30, -40, 5)
        point = (.2, .3, -.9)
        back = transforms.transform(transforms.inverse(m), transforms.transform(m, point))
        for a, b in zip(point, back):
            self.assertAlmostEqual(a, b)
        self.assertEqual(transforms.hit(transforms.pose(z=-1), 1, 2, (.25, .125, 0), (0,0,-1)),
                         (1, .75, .25))
        self.assertIsNone(transforms.hit(m, 1, 2, (0,0,0), (0,0,1)))
        self.assertAlmostEqual(transforms.centre(m)[0][3], .2)

    def test_large_radar_and_font(self):
        cfg = config.defaults()
        cfg["layout"]["radar"]["font"] = 2.
        scene = runtime.Scene(FakeOpenVR())
        scene.panels(adapter.sample("en"), cfg)
        self.assertAlmostEqual(scene.styles["radar"]["width"], .76)
        self.assertGreater(scene.backend.frames["radar"][1], 0)

    def test_tablet_failure_leaves_hud(self):
        rt = runtime.Runtime(config.defaults(1), "unused", True, FakeOpenVR)
        self.addCleanup(rt.close)
        with patch.object(rt, "web", side_effect=OSError("offline")), self.assertLogs(level="ERROR"):
            rt.tick()
        self.assertIn("hud", rt.scene.keys)
        self.assertEqual(rt.input_error, "offline")

    def test_edit(self):
        p = config.panel("hud")
        frame = transforms.pose()
        ray = ((0,0,0), (0,0,-1))
        args = ({"hud":p}, {"hud":2}, frame, frame, ray)
        self.assertFalse(input.pick(*args, False))
        self.assertTrue(input.pick(*args, True))
        p["locked"] = True
        self.assertFalse(input.pick(*args, True))
        offset = input.move(p, frame, ray, 1, None, 0)
        input.move(p, frame, ((.1,0,0),ray[1]), 1, offset, 1)
        self.assertEqual(p["x"], .1)
        self.assertGreater(p["width"], 1.65)

    def test_configuration(self):
        cfg = config.validate({"hud":True})
        self.assertEqual(cfg["version"], 1)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"layout.json"
            config.save(path, cfg)
            self.assertEqual(config.read(path), cfg)
            path.write_text("{")
            with self.assertRaises(ValueError):
                config.read(path)
        for raw in ({"poll":float("nan")}, {"layout":{"system":{"width":-1}}}, {"version":9}):
            with self.assertRaises(ValueError):
                config.validate(raw)

    def test_demo_restart(self):
        rt = runtime.Runtime(config.defaults(), "unused", True, FakeOpenVR)
        self.addCleanup(rt.close)
        rt.tick()
        self.assertEqual(len(rt.scene.keys), 7)
        rt.scene.backend.stopped = True
        with self.assertLogs(level="ERROR"):
            rt.tick()
        self.assertIsNone(rt.scene)
        rt.retry = 0
        rt.tick()
        self.assertEqual(len(rt.scene.keys), 7)

    def test_offline(self):
        rt = runtime.Runtime(config.defaults(), "unused", factory=FakeOpenVR)
        self.addCleanup(rt.close)
        rt.data = adapter.sample("en")
        rt.last, rt.poll = 1, 99
        rt.update_data(4)
        self.assertIsNone(rt.data)
        rt.future = Mock()
        rt.future.result.return_value = adapter.sample("en")
        rt.update_data(5)
        self.assertEqual(rt.data["language"], "en")

    def test_settings(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(config,"HOME",Path(folder)):
            rt = runtime.Runtime(config.defaults(), "unused", True, FakeOpenVR)
            window = Settings(rt)
            window.language(1)
            window.preset(1)
            window.select(3)
            self.assertTrue(config.read(window.path)["hud"])
            window.close()
            rt.close()

    def test_native_bridge(self):
        import openvr
        b = backend.Backend.__new__(backend.Backend)
        b.vr, b.handles, b.overlay, b.origin = openvr, {}, Mock(), transforms.pose()
        p = config.panel("hud")
        b.submit("hud", p, (b"abcd",1,1))
        b.overlay.setOverlayTransformAbsolute.assert_called_once()
        self.assertEqual(bytes(b.overlay.setOverlayRaw.call_args.args[1]), b"abcd")
        p["follow"] = True
        b.submit("hud", p)
        b.overlay.setOverlayTransformTrackedDeviceRelative.assert_called_once()
        self.assertEqual(b.overlay.setOverlayRaw.call_count, 1)

    def test_bindings(self):
        root = Path(input.__file__).parent/"resources"
        actions = json.loads((root/"actions.json").read_text(encoding="utf-8"))
        for binding in actions["default_bindings"]:
            source = (root/binding["binding_url"]).read_text(encoding="utf-8")
            self.assertEqual(json.loads(source)["controller_type"], binding["controller_type"])
            for a in actions["actions"]:
                self.assertIn(a["name"], source)

    def test_tablet(self):
        from PyQt6.QtTest import QTest
        from outrider_vr.tablet import Tablet
        class Page(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(b'<body style="margin:0;background:#12ab35;height:3000px">'
                                 b'<input style="width:300px;height:100px" oninput="document.title=this.value">'
                                 b'<button style="position:absolute;top:120px;left:0;width:200px;height:80px" '
                                 b'onclick="document.title=\'clicked\'">Click</button>'
                                 b'<script>onscroll=()=>document.title="scroll"</script>')

        def wait(predicate):
            for _ in range(200):
                QTest.qWait(25)
                if predicate():
                    return
            self.fail("WebEngine timeout")

        with tempfile.TemporaryDirectory() as folder, ThreadingHTTPServer(("127.0.0.1",0),Page) as server:
            Thread(target=server.serve_forever, daemon=True).start()
            t = Tablet(f"http://127.0.0.1:{server.server_port}",Path(folder),800)
            try:
                wait(lambda:t.loaded)
                wait(lambda:t.image().pixelColor(600,250).name()=="#12ab35")
                t.pointer((.1,.1), True)
                t.pointer((.1,.1))
                QTest.qWait(150)
                t.text("abc")
                wait(lambda:t.view.title()=="abc")
                t.pointer((.1,.32), True)
                t.pointer((.1,.32))
                wait(lambda:t.view.title()=="clicked")
                t.pointer((.6,.6),False,-5)
                wait(lambda:t.view.title()=="scroll")
            finally:
                t.close()
                QTest.qWait(200)
                server.shutdown()

    def test_browser_process(self):
        from outrider_vr.web_process import Browser
        from PyQt6.QtTest import QTest
        class Page(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(b'<body style="background:#12ab35">test</body>')
        with tempfile.TemporaryDirectory() as folder, ThreadingHTTPServer(("127.0.0.1",0),Page) as server:
            Thread(target=server.serve_forever, daemon=True).start()
            browser = Browser(f"http://127.0.0.1:{server.server_port}",Path(folder),800,1.)
            try:
                for _ in range(200):
                    QTest.qWait(40)
                    img = browser.image()
                    if img and img.pixelColor(500,250).name()=="#12ab35":
                        return
                self.fail("No frame from the WebEngine worker")
            finally:
                browser.close()
                server.shutdown()

    def test_tablet_only_runtime_renders_and_accepts_click(self):
        from PyQt6.QtTest import QTest
        import openvr
        class Page(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(b'<body style="margin:0;height:100vh;background:#12ab35" '
                                 b'onclick="this.style.background=\'#bb2244\'">Tablet</body>')

        class VR(FakeOpenVR):
            vr = openvr
            handles = {"tablet": 1}
            overlay = Mock()
            typed = backend.Backend.typed
            colour = None

            def submit(self, name, style, pixels):
                super().submit(name, style, pixels)
                if pixels:
                    raw, w, h = pixels
                    offset = 4*(w*(h//3)+w//3)
                    self.colour = raw[offset:offset+3].hex()

        with tempfile.TemporaryDirectory() as folder, ThreadingHTTPServer(("127.0.0.1",0),Page) as server, \
                patch.object(config,"HOME",Path(folder)), patch.object(runtime,"Actions") as actions:
            Thread(target=server.serve_forever, daemon=True).start()
            rt = runtime.Runtime(config.defaults(), f"http://127.0.0.1:{server.server_port}", factory=VR)
            rt.cfg.update(hud=False, panels=False, tablet=True, pixels=800)
            rt.cfg["layout"]["tablet"].update(x=0., y=0., yaw=0., pitch=0.)
            rt.data = adapter.sample("en")
            rt.update_data = Mock()
            vr = VR()
            rt.scene = runtime.Scene(vr)
            vr.overlay.pollNextOverlayEvent.side_effect = [(False,openvr.VREvent_t())]*500
            clicked = False
            try:
                for _ in range(350):
                    down = not clicked and vr.colour == "12ab35"
                    clicked |= down
                    actions.return_value.read.return_value = ((0,0,0),(0,0,-1),down,False,0,False)
                    rt.tick()
                    self.assertFalse(rt.input_error or rt.message, rt.input_error or rt.message)
                    if vr.colour == "bb2244":
                        break
                    QTest.qWait(30)
                self.assertTrue(clicked)
                self.assertEqual(vr.colour,"bb2244")
                self.assertGreater(rt.tablet_frames,1)
                rt.cfg["tablet"] = False
                rt.tick()
                self.assertFalse(vr.frames)
                self.assertIsNone(rt.tablet)
            finally:
                rt.close()
                server.shutdown()
