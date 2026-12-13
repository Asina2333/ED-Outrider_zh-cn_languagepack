import argparse
import logging
import sys
from . import config, diagnostics, adapter, connection


def main():
    parser = argparse.ArgumentParser(description="ED-Outrider VR")
    parser.add_argument("--url")
    parser.add_argument("--start-server", action="store_true")
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--diagnose", action="store_true")
    args = parser.parse_args()
    if args.diagnose:
        diagnostics.diagnose()
        return 0
    if args.url:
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
    manual = None
    warning = ""
    url = args.url
    if not args.test:
        try:
            if not url:
                manual = connection.override()
                url = connection.resolve(manual)
            if args.start_server:
                connection.ensure_server(url)
        except Exception as exc:
            logging.exception("Outrider connection")
            warning = "Check connection / 请检查连接 " + str(exc)
    rt = Runtime(cfg, url, args.test)
    rt.manual_port = bool(manual or args.url)
    rt.connection_warning = warning
    window = Settings(rt)
    window.show()
    timer = QTimer()
    timer.timeout.connect(rt.tick)
    timer.start(16)
    app.aboutToQuit.connect(rt.close)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
