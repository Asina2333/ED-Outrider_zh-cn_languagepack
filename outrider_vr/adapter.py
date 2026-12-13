"""Only dependency on the upstream drawing and HTTP contracts."""
import http.client
import json
from urllib.parse import urlencode, urlsplit

from outrider import overlay, overlay_window, overlay_i18n


def endpoint(url):
    u = urlsplit(url)
    if (u.scheme != "http" or u.hostname not in ("localhost", "127.0.0.1", "::1")
            or u.username is not None or u.path not in ("", "/") or u.query or u.fragment):
        raise ValueError("Local HTTP URL required / 仅限本机 HTTP 地址")
    return u.hostname, u.port or 80


def fetch(url, since):
    client = http.client.HTTPConnection(*endpoint(url), timeout=1)
    try:
        query = "?" + urlencode({"since": since}) if since else ""
        client.request("GET", "/api/overlay" + query, headers={"User-Agent": "OutriderVR/1"})
        response = client.getresponse()
        if response.status != 200:
            raise ValueError(f"HTTP {response.status}")
        return parse(json.loads(response.read(4_194_304)), since)
    finally:
        client.close()


def parse(data, since):
    if not isinstance(data, dict) or not isinstance(data.get("version"), str):
        raise ValueError("overlay.version")
    if data.get("same") and since and data["version"] == since:
        return None
    if (not isinstance(data.get("panels"), list) or not isinstance(data.get("layout"), dict)
            or not isinstance(data.get("enabled"), bool)):
        raise ValueError("overlay.panels/layout")
    for p in data["panels"]:
        if (not isinstance(p, dict) or not isinstance(p.get("id"), str) or not p["id"]
                or not isinstance(p.get("items"), list) or not all(isinstance(i, dict) for i in p["items"])):
            raise ValueError("panel")
        for key in ("w", "h"):
            if type(p.get(key)) not in (int, float) or not 0 < p[key] <= 16384:
                raise ValueError(key)
    return data


def sample(language):
    with overlay_i18n.using_language(language):
        return dict(version="demo-" + language, enabled=True, language=language,
                    layout=overlay.clean_layout(None), panels=overlay.test_panels(overlay.palette()))


def canvas(data, name, style, width):
    height = width * 9 // 16
    if name == "hud":
        return width, height
    p = next(p for p in data["panels"] if p["id"] == name)
    scale = overlay.effective_scale(height, style["font"], 1., overlay.smallest_font(p))
    # Keep the virtual viewport unchanged even for a tall radar or a long strip.
    return min(8192, int(p["w"] * scale) + 2), min(4096, int(p["h"] * scale) + 2)


def draw(painter, data, name, style, w, h):
    panels = data["panels"] if name == "hud" else [p for p in data["panels"] if p["id"] == name]
    layout = {}
    for p in panels:
        key = p["id"]
        entry = dict(overlay.LAYOUT_DEFAULT["system"], **data["layout"].get(key, {}))
        if name != "hud":
            entry.update(corner="nw", x=0, y=0, scale=1.)
        entry.update(bg=style["bg"], alpha=1.)
        layout[key] = entry
    return overlay_window.paint(painter, dict(data, panels=panels, layout=layout), w, h,
                                all_pct=round(style["font"] * 100))
