"""SteamVR Input actions. No OS keyboard or pointer injection."""
from pathlib import Path
from .transforms import compose, transform, inverse, pose, hit
from .config import LIMITS


class Actions:
    def __init__(self, v):
        self.v = v
        self.api = v.VRInput()
        self.api.setActionManifestPath(str(Path(__file__).with_name("resources") / "actions.json"))
        self.sets = (v.VRActiveActionSet_t * 1)()
        self.sets[0].ulActionSet = self.api.getActionSetHandle("/actions/main")
        self.keys = {k: self.api.getActionHandle("/actions/main/in/" + k)
                     for k in ("aim", "click", "grip", "scroll", "keyboard")}

    def read(self):
        self.api.updateActionState(self.sets)
        data = self.api.getPoseActionDataRelativeToNow(self.keys["aim"], self.v.TrackingUniverseSeated, 0., 0)
        if not data.bActive or not data.pose.bPoseIsValid:
            return None
        m = data.pose.mDeviceToAbsoluteTracking.m
        def button(name):
            b = self.api.getDigitalActionData(self.keys[name], 0)
            return bool(b.bActive and b.bState)
        wheel = self.api.getAnalogActionData(self.keys["scroll"], 0)
        return (tuple(r[3] for r in m), tuple(-r[2] for r in m), button("click"),
                button("grip"), wheel.y if wheel.bActive else 0., button("keyboard"))


def pick(styles, aspects, origin, head, ray, edit):
    hits = []
    for name, aspect in aspects.items():
        p = styles[name]
        if (not edit and name != "tablet") or (edit and p["locked"]):
            continue
        frame = head if p["follow"] else origin
        point = hit(compose(frame, pose(**p)), p["width"], aspect, *ray)
        if point:
            hits.append((*point, name))
    return min(hits, default=None)


def move(p, frame, ray, distance, offset, wheel):
    start, direction = ray
    xyz = transform(inverse(frame), [a + distance*b for a, b in zip(start, direction)])
    if offset is None:
        offset = [p[k] - v for k, v in zip("xyz", xyz)]
    for k, value in zip("xyz", [a+b for a, b in zip(xyz, offset)]):
        low, high = LIMITS[k]
        p[k] = max(low, min(high, value))
    p["width"] = max(.08, min(3., p["width"] + wheel*.008))
    return offset
