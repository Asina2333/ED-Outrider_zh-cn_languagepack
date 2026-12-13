"""WebEngine runs outside the compositor. One frame in flight, no queued images."""
import multiprocessing
from importlib.util import find_spec
from time import monotonic
from PyQt6.QtGui import QImage


def run(pipe, pixels, url, folder, width, zoom):
    from PyQt6.QtCore import Qt, QTimer
    from PyQt6.QtWidgets import QApplication
    from .tablet import Tablet
    QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
    app = QApplication(["OutriderVR"])
    tablet = Tablet(url, folder, width)
    tablet.view.setZoomFactor(zoom)

    def reply():
        # Don't publish an empty startup frame while Chromium is navigating.
        if tablet.loaded is None:
            QTimer.singleShot(25, reply)
            return
        try:
            if not tablet.loaded:
                pipe.send("error")
                return
            image = tablet.image().scaled(width, width*5//8).convertToFormat(QImage.Format.Format_RGBA8888)
            pixels[:] = image.constBits().asstring(image.sizeInBytes())
            pipe.send("ready")
        except (EOFError, OSError):
            app.quit()

    def handle():
        try:
            while pipe.poll():
                op, args = pipe.recv()
                if op == "close":
                    tablet.close()
                    app.quit()
                    return
                if op == "frame":
                    for kind, values in args:
                        if kind == "pointer":
                            tablet.pointer(*values)
                        elif kind == "text":
                            tablet.text(*values)
                    reply()
        except (EOFError, OSError):
            app.quit()

    timer = QTimer()
    timer.timeout.connect(handle)
    timer.start(8)
    app.exec()


class Browser:
    def __init__(self, url, folder, width, zoom):
        if find_spec("PyQt6.QtWebEngineWidgets") is None:
            raise ImportError("Install tablet support / 请用启动器选项 4 安装平板")
        self.size = width, zoom
        self.cursor = None
        self.pending = None
        self.last_event = None
        self.inputs = []
        ctx = multiprocessing.get_context("spawn")
        self.pixels = ctx.RawArray("c", width*(width*5//8)*4)
        self.pipe, child = ctx.Pipe()
        self.proc = ctx.Process(target=run, args=(child, self.pixels, url, folder, width, zoom), daemon=True)
        self.proc.start()
        child.close()

    def image(self):
        if not self.proc.is_alive():
            raise ConnectionError(f"WebEngine exited / 平板已退出 {self.proc.exitcode}")
        if self.pending is None:
            self.pipe.send(("frame", self.inputs))
            self.inputs = []
            self.pending = monotonic()
        if self.pipe.poll():
            self.pending = None
            if self.pipe.recv() != "ready":
                raise ConnectionError("Tablet load failed / 平板加载失败")
            w = self.size[0]
            return QImage(self.pixels.raw, w, w*5//8, QImage.Format.Format_RGBA8888).copy()
        if monotonic() - self.pending > 10:
            raise TimeoutError("WebEngine timeout / 平板无响应")

    def pointer(self, uv, down=False, wheel=0):
        self.cursor = uv
        if wheel or (uv, down) != self.last_event:
            # Keep press/release edges. Merge motion while a frame is pending,
            # so a stalled renderer cannot fill a pipe on the GUI thread.
            if self.inputs and self.inputs[-1][0] == "pointer" and self.inputs[-1][1][1] == down:
                wheel += self.inputs.pop()[1][2]
            self.inputs.append(("pointer", (uv, down, wheel)))
            self.inputs = self.inputs[-64:]
            self.last_event = uv, down

    def text(self, value):
        self.inputs.append(("text", (value,)))

    def close(self):
        if self.proc.is_alive():
            try:
                self.pipe.send(("close", ()))
            except OSError:
                pass
            self.proc.join(.4)
            if self.proc.is_alive():
                self.proc.terminate()
                self.proc.join(.2)
        self.pipe.close()
