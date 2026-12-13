import argparse
import logging
import sys
from . import config, diagnostics, adapter


def main():
    parser = argparse.ArgumentParser(description="ED-Outrider VR")
    parser.add_argument("--url", default="http://127.0.0.1:8025")
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--diagnose", action="store_true")
    args = parser.parse_args()
    if args.diagnose:
        diagnostics.diagnose()
        return 0
    adapter.endpoint(args.url)
    from PyQt6.QtCore import Qt, QTimer
    from PyQt6.QtWidgets import QApplication
    from .runtime import Runtime
    from .settings import Settings
    QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
    app = QApplication(sys.argv[:1])
    diagnostics.start()
    path = config.HOME / "settings.json"
    try:
        cfg = config.read(path) if path.exists() else config.defaults()
    except (ValueError, OSError):
        logging.exception("Invalid settings")
        path.replace(path.with_suffix(".invalid"))
        cfg = config.defaults()
    rt = Runtime(cfg, args.url, args.test)
    rt.offline_only = args.test
    window = Settings(rt)
    window.show()
    timer = QTimer()
    timer.timeout.connect(rt.tick)
    timer.start(16)
    app.aboutToQuit.connect(rt.close)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
