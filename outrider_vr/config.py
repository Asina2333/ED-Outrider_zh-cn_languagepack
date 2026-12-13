"""Local preferences, separate from Outrider and the browser."""
import json
import math
import os
from pathlib import Path

HOME = Path(os.getenv("LOCALAPPDATA") or Path.home() / ".local/share") / "ED-Outrider-VR"
POSITIONS = {
    "hud": (0, 0, 1.65), "strip": (0, .48, .78), "alerts": (0, .34, .45),
    "system": (-.58, .25, .44), "body": (.58, .25, .44), "now": (-.62, -.03, .38),
    "radar": (-.55, -.34, .38), "bio": (.55, -.34, .44), "tablet": (-.34, -.48, .63),
}
LIMITS = {"x": (-4, 4), "y": (-4, 4), "z": (-5, -.15), "yaw": (-180, 180),
          "pitch": (-180, 180), "roll": (-180, 180), "width": (.08, 3),
          "alpha": (.05, 1), "bg": (0, 1), "font": (.5, 2), "brightness": (.1, 2)}
RATES = {"poll": (.25, 2), "fps": (1, 30), "active_fps": (1, 30),
         "pixels": (800, 2560), "hud_pixels": (1280, 3840)}


def panel(name):
    x, y, width = POSITIONS.get(name, (0, -.3, .4))
    return dict(x=x, y=y, z=-1., yaw=round(-x * 42), pitch=round(y * 35), roll=0,
                width=width, alpha=1., bg=.65, font=1., brightness=1.,
                follow=False, locked=False, visible=True)


def defaults(preset=0):
    panels = {k: panel(k) for k in POSITIONS}
    if preset == 2:
        for k in ("system", "body", "now"):
            panels[k]["visible"] = False
        panels["radar"].update(x=-.38, y=0, width=.58)
    return dict(version=1, language="zh-CN", hud=preset == 1, panels=preset != 1,
                tablet=False, poll=1., fps=15, active_fps=30, pixels=1280, hud_pixels=1920,
                layout=panels)


def validate(raw):
    if not isinstance(raw, dict) or raw.get("version", 0) not in (0, 1):
        raise ValueError("Unsupported layout / 无法识别布局")
    result = defaults()
    for key in result.keys() - {"layout", "version"}:
        if key in raw:
            result[key] = raw[key]
    if result["language"] not in ("en", "zh-CN"):
        result["language"] = "en"
    layout = raw.get("layout", {})
    if not isinstance(layout, dict):
        raise ValueError("layout")
    for k, p in result["layout"].items():
        item = layout.get(k, {})
        if not isinstance(item, dict):
            raise ValueError(k)
        p.update({f: item[f] for f in p if f in item})
        check(p, LIMITS, ("visible", "locked", "follow"))
    check(result, RATES, ("hud", "panels", "tablet"))
    for k in RATES.keys() - {"poll"}:
        result[k] = int(result[k])
    return result


def check(values, limits, switches):
    for key, (low, high) in limits.items():
        v = values[key]
        if type(v) not in (int, float) or not math.isfinite(v) or not low <= v <= high:
            raise ValueError(key)
    for key in switches:
        if type(values[key]) is not bool:
            raise ValueError(key)


def read(path):
    return validate(json.loads(path.read_text(encoding="utf-8-sig")))


def save(path, cfg):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(validate(cfg), indent=2), encoding="utf-8")
    temp.replace(path)
