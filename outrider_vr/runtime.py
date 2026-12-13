"""Single-threaded compositor with one outstanding HTTP request."""
import logging
from concurrent.futures import ThreadPoolExecutor
from time import monotonic
from . import adapter, config, guides
from .backend import Backend
from .input import Actions, pick, move
from .renderer import render, rgba


class Scene:
    def __init__(self, backend):
        self.backend = backend
        self.styles = {}
        self.keys = {}
        self.aspects = {}
        self.uploads = 0

    def show(self, name, style, key, make):
        pixels = None
        if key != self.keys.get(name):
            pixels = rgba(make(), style["brightness"])
        elif self.styles.get(name) == style:
            return
        self.backend.submit(name, style, pixels)
        if pixels:
            self.uploads += 1
            self.aspects[name] = pixels[1]/pixels[2]
        self.keys[name] = key
        self.styles[name] = style.copy()

    def retain(self, names):
        for name in self.keys.keys() - names:
            self.backend.hide(name)
            del self.keys[name], self.aspects[name], self.styles[name]

    def panels(self, data, cfg):
        names = set()
        if data and data["enabled"] and data["panels"]:
            if cfg["hud"]:
                names.add("hud")
            if cfg["panels"]:
                names.update(p["id"] for p in data["panels"] if p["id"] not in ("tablet", "hud"))
        for name in names.copy():
            if name not in cfg["layout"]:
                logging.warning("Unknown panel %s", name)
                cfg["layout"][name] = config.panel(name)
            p = cfg["layout"][name]
            if not p["visible"]:
                names.remove(name)
                continue
            width = cfg["hud_pixels"]
            content = data["version"] if name == "hud" else next(x for x in data["panels"] if x["id"] == name)
            key = (content, width, p["font"], p["bg"], p["brightness"])
            # A cropped texture fills its quad. Scale the physical quad too or
            # increasing the font would only increase texture resolution.
            style = p if name == "hud" else dict(p, width=p["width"] * p["font"])
            self.show(name, style, key, lambda: render(data, name, p, width))
        return names


class Runtime:
    def __init__(self, cfg, url, demo=False, factory=Backend):
        self.cfg, self.url, self.demo, self.factory = cfg, url, demo, factory
        self.worker = ThreadPoolExecutor(max_workers=1)
        self.scene = self.data = self.future = self.tablet = self.actions = self.grab = None
        self.retry = self.poll = self.last = self.frame = self.active = self.input_retry = 0
        self.edit = self.key_down = self.tracked = False
        self.fine = False
        self.selected = self.axis_drag = None
        self.offline_only = demo
        self.manual_port = False
        self.connection_warning = ""
        self.message = self.input_error = self.network = ""
        self.tablet_frames = 0
        self.changed = lambda: None

    def reconnect(self, url, manual):
        self.stop_pointing()
        if self.future:
            self.future.cancel()
        if self.tablet:
            self.tablet.close()
        self.data = self.future = self.tablet = None
        self.poll = self.last = self.frame = self.input_retry = 0
        self.url, self.manual_port = url, manual
        self.connection_warning = ""
        self.network = "Connecting / 连接中"
        self.demo = self.offline_only
        if self.scene:
            self.scene.retain(set())

    def update_data(self, now):
        if self.demo:
            if not self.data or self.data["language"] != self.cfg["language"]:
                self.data = adapter.sample(self.cfg["language"])
            self.network = "Demo / 测试"
            return
        if not self.url:
            return
        if self.future and self.future.done():
            task, self.future = self.future, None
            try:
                result = task.result()
                if result is not None:
                    self.data = result
                self.last = now
                self.network = "OK" if self.data["enabled"] else "Overlay off / 覆盖层已关闭"
                self.connection_warning = ""
            except Exception as exc:
                self.network = "Offline / 离线 " + str(exc)
        if now - self.last >= 2.9:
            self.data = None
        if not self.future and now >= self.poll:
            self.future = self.worker.submit(adapter.fetch, self.url, self.data and self.data["version"])
            self.poll = now + self.cfg["poll"]

    def disconnect(self):
        if self.tablet:
            self.tablet.close()
        if self.scene:
            self.scene.backend.close()
        self.scene = self.actions = self.tablet = self.grab = None
        self.selected = self.axis_drag = None
        self.tracked = False

    def close(self):
        self.worker.shutdown(wait=False, cancel_futures=True)
        self.disconnect()

    def recenter(self):
        if self.scene and self.scene.backend.recenter():
            self.scene.styles.clear()

    def tick(self):
        now = monotonic()
        try:
            self.update_data(now)
            if not self.scene:
                if now < self.retry:
                    return
                self.scene = Scene(self.factory())
                self.message = ""
            backend = self.scene.backend
            for event in backend.events():
                if event == "reset":
                    self.scene.styles.clear()
            head = backend.head()
            self.tracked = head is not None
            if not self.tracked:
                self.scene.retain(set())
                if self.tablet:
                    self.tablet.close()
                    self.tablet = None
                self.stop_pointing()
                return
            names = self.scene.panels(self.data, self.cfg)
            try:
                self.web(now, names)
            except Exception as exc:
                logging.exception("Tablet")
                self.input_error = str(exc)
                self.input_retry = now + 3
                self.frame = now + 4
            self.scene.retain(names)
            if now >= self.input_retry:
                try:
                    if self.edit or self.tablet:
                        self.interact(now, head)
                    self.input_error = ""
                except Exception as exc:
                    logging.exception("Tablet/input")
                    self.input_error = str(exc)
                    self.actions = None
                    self.input_retry = now + 3
                    self.stop_pointing()
        except Exception as exc:
            self.message = str(exc) or type(exc).__name__
            logging.exception("VR connection")
            self.disconnect()
            self.retry = now + 4

    def web(self, now, names):
        p = self.cfg["layout"]["tablet"]
        if not self.cfg["tablet"] or not p["visible"] or self.demo or not self.data:
            if self.tablet:
                self.tablet.close()
                self.tablet = None
            return
        size = self.cfg["pixels"], p["font"]
        if self.tablet and self.tablet.size != size:
            self.tablet.close()
            self.tablet = None
        if not self.tablet:
            if now < self.frame:
                return
            from .web_process import Browser
            self.tablet = Browser(self.url, config.HOME, *size)
            self.tablet_frames = 0
            self.frame = 0
        try:
            if now >= self.frame or "tablet" not in self.scene.keys:
                image = self.tablet.image()
                if image is not None:
                    self.scene.show("tablet", p, now, lambda: image)
                    self.tablet_frames += 1
                    self.frame = now + 1/self.cfg["active_fps" if now < self.active else "fps"]
            if "tablet" in self.scene.keys:
                names.add("tablet")
        except Exception:
            self.tablet.close()
            self.tablet = None
            raise

    def interact(self, now, head):
        backend = self.scene.backend
        if not self.actions:
            self.actions = Actions(backend.vr)
        if self.tablet and "tablet" in self.scene.keys:
            for value in backend.typed():
                self.tablet.text(value)
        state = self.actions.read()
        if not state:
            self.stop_pointing()
            if self.tablet:
                self.tablet.pointer(None)
            return
        start, direction, click, grip, wheel, keyboard = state
        wheel = wheel if abs(wheel) > .2 else 0.
        target = pick(self.scene.styles, self.scene.aspects, backend.origin, head, (start, direction), self.edit)
        if self.edit:
            self.point(head, (start, direction), target, grip, wheel)
        if self.tablet:
            uv = target[1:3] if target and target[3] == "tablet" and not self.edit else None
            if uv and (uv != self.tablet.cursor or wheel or click):
                self.active = now + .6
            self.tablet.pointer(uv, bool(uv and click), wheel if uv else 0)
            if keyboard and not self.key_down and not self.edit and "tablet" in self.scene.keys:
                backend.keyboard()
        self.key_down = keyboard

    def point(self, head, ray, target, grip, wheel):
        backend = self.scene.backend
        layout = self.cfg["layout"]
        def frame(p):
            return head if p["follow"] else backend.origin

        if self.selected and (self.selected not in self.scene.keys or layout[self.selected]["locked"]):
            self.stop_pointing()
        if not grip:
            self.release()
        points = []
        if self.fine and self.selected and not self.grab:
            p = layout[self.selected]
            points = list(guides.handles(p, frame(p)))
        axis = guides.pick_axis(points, ray)
        distance = axis[2] if axis else target[0] if target else 1.8
        active = axis[1] if axis else None
        if grip and not self.grab and not self.axis_drag:
            if axis:
                self.axis_drag = active, distance, guides.along(*ray, distance), p["xyz"[active]]
            elif target:
                self.selected = target[3]
                self.grab = self.selected, distance, None
        if self.axis_drag:
            active, distance, first, initial = self.axis_drag
            p = layout[self.selected]
            guides.fine_move(p, frame(p), active, first, guides.along(*ray, distance), initial)
            guides.face(p, frame(p), head)
            points = list(guides.handles(p, frame(p)))
        elif self.grab:
            name, distance, offset = self.grab
            p = layout[name]
            offset = move(p, frame(p), ray, distance, offset, wheel)
            guides.face(p, frame(p), head)
            self.grab = name, distance, offset
            points = []
        colour = guides.HELD if self.grab or self.axis_drag else guides.HOVER if target or axis else guides.IDLE
        guides.draw(backend, head, ray, distance, colour, points, active)

    def stop_pointing(self):
        self.release()
        self.selected = None
        if self.scene:
            self.scene.backend.hide_guides()

    def release(self):
        if self.grab or self.axis_drag:
            self.grab = self.axis_drag = None
            self.changed()
