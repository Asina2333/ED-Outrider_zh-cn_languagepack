import logging
from logging.handlers import RotatingFileHandler
from importlib.util import find_spec
from .config import HOME


def start():
    HOME.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[RotatingFileHandler(HOME / "vr.log", maxBytes=512000,
                                                      backupCount=3, encoding="utf-8")])


def diagnose():
    for package in ("PyQt6", "openvr", "PyQt6.QtWebEngineWidgets"):
        try:
            print(package, bool(find_spec(package)))
        except ImportError:
            print(package, False)
    try:
        import openvr
        print("SteamVR installed / 已安装", openvr.isRuntimeInstalled())
        print("HMD present / 检测到头显", openvr.isHmdPresent())
    except (ImportError, OSError) as exc:
        print(exc)
    print(HOME)
