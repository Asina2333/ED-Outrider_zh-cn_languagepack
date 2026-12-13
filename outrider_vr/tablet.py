"""A private Qt WebEngine surface. Events stay inside this view."""
import json
from PyQt6.QtCore import Qt, QUrl, QPoint, QPointF
from PyQt6.QtGui import QMouseEvent, QWheelEvent, QPainter, QColor
from PyQt6.QtWidgets import QApplication
from PyQt6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile
from PyQt6.QtWebEngineWidgets import QWebEngineView


class LocalPage(QWebEnginePage):
    def acceptNavigationRequest(self, url, kind, main):
        return (url.scheme(), url.host(), url.port(80)) == self.origin or url.toString() == "about:blank"


class Tablet:
    def __init__(self, url, folder, pixels):
        self.view = QWebEngineView()
        self.view.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        self.view.resize(pixels, pixels * 5 // 8)
        self.profile = QWebEngineProfile("OutriderVR", self.view)
        self.profile.setPersistentStoragePath(str(folder / "browser"))
        self.profile.setCachePath(str(folder / "cache"))
        page = LocalPage(self.profile, self.profile)
        target = QUrl(url.rstrip("/") + "/tablet")
        page.origin = target.scheme(), target.host(), target.port(80)
        self.view.setPage(page)
        self.view.loadFinished.connect(self.finished)
        self.loaded = None
        self.cursor = None
        self.down = False
        self.view.show()
        self.view.load(target)

    def finished(self, ok):
        self.loaded = ok

    def image(self):
        img = self.view.grab().toImage()
        img.setDevicePixelRatio(1)
        if self.cursor is not None:
            painter = QPainter(img)
            painter.setBrush(QColor("#ffba44"))
            painter.drawEllipse(QPointF(self.cursor[0]*img.width(), self.cursor[1]*img.height()), 6., 6.)
            painter.end()
        return img

    def target(self):
        return self.view.focusProxy() or self.view.childAt(5, 5) or self.view

    def text(self, value):
        self.view.page().runJavaScript(
            "if (document.activeElement.matches('input,textarea,[contenteditable]')) "
            "document.execCommand('insertText', false, " + json.dumps(value) + ")")

    def pointer(self, uv, down=False, wheel=0):
        if uv is None and not self.down:
            self.cursor = None
            return
        x, y = uv or self.cursor
        self.cursor = uv
        pos = QPointF(x*self.view.width(), y*self.view.height())
        global_pos = self.view.mapToGlobal(pos)
        left, none = Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton
        event = QMouseEvent.Type
        kind = (event.MouseMove if down == self.down else
                event.MouseButtonPress if down else event.MouseButtonRelease)
        if down and not self.down:
            self.view.setFocus()
            self.view.page().runJavaScript(
                f"{{const el=document.elementFromPoint(innerWidth*{x},innerHeight*{y});"
                "if(el?.matches('input,textarea,[contenteditable]'))el.focus();}")
        QApplication.sendEvent(self.target(), QMouseEvent(kind, pos, global_pos,
                               left if self.down != down else none, left if down else none,
                               Qt.KeyboardModifier.NoModifier))
        self.down = down
        if wheel:
            QApplication.sendEvent(self.target(), QWheelEvent(
                pos, global_pos, QPoint(), QPoint(0, int(24*wheel)), none,
                Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False))

    def close(self):
        self.view.stop()
        self.view.close()
        self.view.deleteLater()
