"""Standalone desktop controls. Configuration changes never POST to Outrider."""
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import (QWidget, QFormLayout, QVBoxLayout, QTabWidget, QLabel, QPushButton,
                             QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QMessageBox, QLineEdit, QSpinBox)
from . import config, connection
from .adapter import endpoint

LABELS = {
    "hud": "整体 HUD", "panels": "独立面板", "tablet": "虚拟平板", "system": "星系探索",
    "strip": "星系状态栏", "body": "当前目标", "now": "当前待办", "alerts": "临时提醒",
    "bio": "生物信号", "radar": "地表雷达", "follow": "跟随头部", "locked": "锁定抓取",
    "visible": "显示", "yaw": "水平旋转 °", "pitch": "俯仰 °", "roll": "滚转 °", "width": "宽度 m",
    "x": "X 左右 m", "y": "Y 高度 m", "z": "Z 前方为负 m", "alpha": "整体不透明度",
    "bg": "背景不透明度", "font": "文字缩放", "brightness": "亮度", "fps": "平板帧率",
    "active_fps": "交互帧率", "pixels": "平板宽度 px", "hud_pixels": "HUD 宽度 px", "poll": "轮询间隔 s",
}
EN = {"body": "Target", "now": "To do", "strip": "System strip", "bio": "Biology",
      "bg": "Background opacity", "poll": "Poll interval (s)", "pixels": "Tablet width (px)",
      "hud_pixels": "HUD width (px)", "follow": "Follow head", "width": "Width (m)",
      "font": "Text scale", "alpha": "Opacity", "hud": "HUD"}


class Settings(QWidget):
    def __init__(self, runtime):
        super().__init__()
        self.rt = runtime
        self.cfg = runtime.cfg
        self.path = config.HOME / "settings.json"
        self.current = "hud"
        self.setWindowTitle("ED-Outrider VR")
        self.resize(510, 720)
        self.outer = QVBoxLayout(self)
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.outer.addWidget(self.status)
        self.tabs = None
        self.build()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(500)
        self.rt.changed = self.moved
        self.refresh()

    def t(self, en, zh):
        return zh if self.cfg["language"] == "zh-CN" else en

    def label(self, key):
        return self.t(EN.get(key, key.replace("_", " ").capitalize()), LABELS[key])

    def refresh(self):
        r = self.rt
        state = self.t("Tracking", "头显定位正常") if r.tracked else self.t("Waiting for HMD", "等待头显")
        stats = f"{len(r.scene.keys)} / {r.scene.uploads}" if r.scene else "—"
        tablet = ""
        if self.cfg["tablet"]:
            if r.demo:
                hint = self.t("Paused in test mode", "测试模式已暂停平板")
            elif not self.cfg["layout"]["tablet"]["visible"]:
                hint = self.t("Hidden in Placement", "已在面板布局中隐藏")
            elif not r.data or not r.tracked:
                hint = self.t("Waiting for server and headset", "等待服务和头显")
            elif r.tablet and r.tablet_frames:
                hint = self.t("Frames submitted", "已提交帧数") + f" {r.tablet_frames}"
            else:
                hint = self.t("Waiting for first frame", "等待首帧")
            tablet = "\n" + self.label("tablet") + " · " + hint
        self.status.setText(f"Outrider · {r.url or ''} {r.network} {r.connection_warning}\nSteamVR · {state} {r.message}\n"
                            + self.t("Visible / uploads", "可见面板数 / 累计上传次数") + f" · {stats}  {r.input_error}" + tablet)

    def tab(self, en, zh):
        page = QWidget()
        self.tabs.addTab(page, self.t(en, zh))
        return QFormLayout(page)

    def button(self, form, en, zh, fn):
        button = QPushButton(self.t(en, zh))
        button.clicked.connect(lambda: fn())
        form.addRow(button)

    def field(self, form, values, key, limits=None):
        if limits:
            widget = QDoubleSpinBox()
            widget.setRange(*limits[key])
            integer = key in ("pixels", "hud_pixels", "fps", "active_fps")
            widget.setDecimals(0 if integer else 2)
            widget.setSingleStep(80 if "pixels" in key else 1 if integer or key in ("yaw","pitch","roll") else .01)
            widget.setValue(values[key])
            widget.valueChanged.connect(lambda v: self.set_value(values, key, int(v) if integer else v))
        else:
            widget = QCheckBox()
            widget.setChecked(values[key])
            widget.toggled.connect(lambda v: self.set_value(values, key, v))
        form.addRow(self.label(key), widget)

    def set_value(self, values, key, value):
        values[key] = value
        self.persist()

    def persist(self):
        try:
            config.save(self.path, self.cfg)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, "Outrider VR", str(exc))

    def moved(self):
        self.persist()
        self.build()

    def build(self):
        index = self.tabs.currentIndex() if self.tabs else 0
        if self.tabs:
            self.outer.removeWidget(self.tabs)
            self.tabs.deleteLater()
        self.tabs = QTabWidget()
        self.outer.addWidget(self.tabs)
        f = self.tab("Display", "显示模式")
        lang = QComboBox()
        lang.addItems(["简体中文", "English"])
        lang.setCurrentIndex(int(self.cfg["language"] == "en"))
        lang.activated.connect(self.language)
        f.addRow("界面语言 / Language", lang)
        for k in ("hud", "panels", "tablet"):
            self.field(f, self.cfg, k)
        edit = QCheckBox(self.t("Edit in VR · grip to move, stick to scale", "头显内编辑 · 握持移动，摇杆缩放"))
        edit.setChecked(self.rt.edit)
        edit.toggled.connect(self.edit)
        f.addRow(edit)
        fine = QCheckBox(self.t("XYZ handles after grabbing · X red, Y green, Z blue",
                                "抓取后显示微调手柄 · 红 X、绿 Y、蓝 Z"))
        fine.setChecked(self.rt.fine)
        fine.toggled.connect(self.fine)
        f.addRow(fine)
        f.addRow(QLabel(self.t("Blue · aiming    Green · ready    Amber · dragging",
                               "蓝色指向，绿色可抓取，橙色拖动并朝向头显")))
        self.button(f, "Recenter", "按当前视线重新居中", self.rt.recenter)
        if not self.rt.offline_only:
            self.button(f, "Show tablet in front of me", "将虚拟平板移到眼前", self.front_tablet)
        presets = QComboBox()
        presets.addItems([self.t("Exploration", "通用探索"), self.t("Compact HUD", "精简 HUD"),
                          self.t("Surface sampling", "地表采样")])
        f.addRow(self.t("Preset", "布局预设"), presets)
        self.button(f, "Apply preset", "应用预设", lambda: self.preset(presets.currentIndex()))
        self.button(f, "Save copy / export…", "另存副本 / 导出…", lambda: self.file(True))
        self.button(f, "Import…", "导入布局…", lambda: self.file(False))
        if not self.rt.offline_only:
            f = self.tab("Connection", "连接")
            auto = QCheckBox(self.t("Read [server] port from ed_outrider.toml", "自动读取 ed_outrider.toml 的 [server] 端口"))
            auto.setChecked(not self.rt.manual_port)
            f.addRow(auto)
            port = QSpinBox()
            port.setRange(1, 65535)
            port.setValue(endpoint(self.rt.url)[1] if self.rt.url else 8025)
            port.setDisabled(auto.isChecked())
            auto.toggled.connect(port.setDisabled)
            f.addRow(self.t("Local port", "本机端口"), port)
            self.button(f, "Apply and reconnect", "应用并重连", lambda: self.connect_port(None if auto.isChecked() else port.value()))
            f.addRow(QLabel(self.t("Applies to HUD and tablet. Does not change the server.",
                                    "同时切换 HUD 和平板，不修改主程序配置。")))
        f = self.tab("Placement", "面板布局")
        select = QComboBox()
        select.addItems([self.label(k) for k in config.POSITIONS])
        select.setCurrentIndex(list(config.POSITIONS).index(self.current))
        select.activated.connect(self.select)
        f.addRow(self.t("Surface", "面板"), select)
        p = self.cfg["layout"][self.current]
        for k in ("visible", "follow", "locked"):
            self.field(f, p, k)
        for k in config.LIMITS:
            if self.current == "tablet" and k == "bg":
                continue
            self.field(f, p, k, config.LIMITS)
        self.button(f, "Reset this surface", "恢复此面板默认位置和样式", self.reset)
        f = self.tab("Tablet & performance", "平板与性能")
        for k in config.RATES:
            self.field(f, self.cfg, k, config.RATES)
        f.addRow(QLabel(self.t("Trigger · click / drag    Stick · scroll    A · keyboard",
                               "扳机点击或拖动，摇杆滚动，A 键打开键盘")))
        text = QLineEdit()
        f.addRow(self.t("Physical keyboard", "实体键盘输入"), text)
        def send():
            if self.rt.tablet and text.text():
                self.rt.tablet.text(text.text())
                text.clear()
        text.returnPressed.connect(send)
        self.button(f, "Send to focused tablet field", "输入到平板当前文本框", send)
        f = self.tab("Diagnostics", "诊断")
        f.addRow(QLabel(self.rt.url or "—"))
        f.addRow(QLabel(self.t("Alerts require an open Outrider page and enabled alerts.",
                               "提醒需要打开 Outrider 网页并启用对应提醒。")))
        f.addRow(QLabel(self.t("Test mode uses synthetic panels only.", "测试模式只使用合成面板，暂停平板。")))
        f.addRow(QLabel(str(config.HOME)))
        if not self.rt.demo:
            self.button(f, "Preview test panels", "预览测试面板", self.preview)
        elif not self.rt.offline_only:
            self.button(f, "Return to live data", "返回实况", self.preview)
        self.tabs.setCurrentIndex(index)

    def front_tablet(self):
        self.rt.stop_pointing()
        self.cfg["tablet"] = True
        self.cfg["layout"]["tablet"].update(visible=True, follow=True, x=0., y=-.08, z=-.90,
                                            yaw=0., pitch=0., roll=0., alpha=1., width=.72)
        self.current = "tablet"
        if self.rt.demo:
            self.preview()
        self.moved()

    def connect_port(self, port):
        try:
            url = connection.resolve(port)
            connection.remember(port)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, "Outrider VR", str(exc))
            return
        self.rt.reconnect(url, port is not None)
        self.build()
        self.refresh()

    def preview(self):
        self.rt.demo = not self.rt.demo
        self.rt.data = self.rt.future = None
        self.build()

    def edit(self, on):
        self.rt.edit = on
        if not on:
            self.rt.stop_pointing()

    def fine(self, on):
        self.rt.fine = on
        if not on:
            self.rt.release()

    def select(self, i):
        self.current = list(config.POSITIONS)[i]
        self.build()

    def language(self, i):
        self.cfg["language"] = ("zh-CN", "en")[i]
        self.moved()

    def reset(self):
        self.cfg["layout"][self.current] = config.panel(self.current)
        self.moved()

    def preset(self, index):
        cfg = config.defaults(index)
        for key in ("hud", "panels", "layout"):
            self.cfg[key] = cfg[key]
        self.moved()

    def file(self, export):
        dialog = QFileDialog.getSaveFileName if export else QFileDialog.getOpenFileName
        name, _ = dialog(self, "Outrider VR", str(config.HOME), "JSON (*.json)")
        if name:
            try:
                if export:
                    config.save(config.Path(name), self.cfg)
                else:
                    self.cfg.update(config.read(config.Path(name)))
                    self.moved()
            except (ValueError, OSError) as exc:
                QMessageBox.warning(self, "Outrider VR", str(exc))
