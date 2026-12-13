# Outrider VR 使用与维护指南

这是简体中文 Fork 提供的可选实验功能。Windows 游戏电脑负责渲染，头显通过 SteamVR 接收画面。PICO 4 Ultra 的 Steam Link、PICO Connect WiFi 和 USB 均需分别实测。没有头显时可以运行自动化测试，无法判断头显内是否真的可见。

## 首次启动

1. 使用 64 位 Python 3.11～3.14。建议先按原有流程安装 Outrider，关闭已运行的游戏和服务器后再决定是否使用 VR 专用启动方式。已有服务器可直接用选项 1。
2. 连接头显，启动 SteamVR，确认能进入 SteamVR 空间。双击仓库根目录的 [Start-Outrider-VR.cmd](../../Start-Outrider-VR.cmd)。首次创建独立的 `.venv-vr`，下载依赖需要网络。无原有环境时需要 Windows Python 启动器 `py`。
3. 选 **3** 预览合成面板。不会连接 Outrider。默认显示七块独立面板。在「显示模式」可改用「精简 HUD」，面向正前方点击「按当前视线重新居中」。坐姿原点的调整仅影响本次 Outrider VR 会话。
4. 退出预览。已启动 Outrider 时选 **1**。只想在头显内显示时，先正常关闭现有服务器，再选 **2**。此方式只给新服务器设置环境变量 `OUTRIDER_NO_OVERLAY_WINDOW=1`。关闭 VR 设置窗口会关闭 VR 输出，服务器仍按原方式运行。
5. 在原网页「设置 → 游戏内覆盖层」打开覆盖层及所需面板。测试时可勾选「星系状态栏」。实况面板语言由「游戏内面板语言」决定。无目标、跳跃、游戏加载等情况可能没有面板。VR 模块不要求桌面窗口处于前台。仅 VR 输出时原网页可能提示桌面窗口未运行，请以 VR 设置中心的计数和头显实况为准。
6. 需要平板时，在启动器选 **4** 安装 WebEngine，再选择 **1** 或 **2**，打开「虚拟平板」。平板加载本地 `/tablet`，使用独立浏览器偏好。打开「设置 → 界面语言」切换平板语言。提醒由网页生成，请保持至少一个网页或内置平板打开并开启对应提醒。

### 手动安装与命令

在仓库根目录打开 PowerShell。只需 HUD 时将安装命令中的依赖文件换为 `requirements-vr.txt`。更新版本后重新运行安装步骤。

```powershell
py -3.13 -m venv .venv-vr
.\.venv-vr\Scripts\python.exe -m pip install -r requirements-vr-tablet.txt
.\.venv-vr\Scripts\python.exe -m outrider_vr --diagnose
.\.venv-vr\Scripts\python.exe -m outrider_vr --test
.\.venv-vr\Scripts\python.exe -m outrider_vr
```

命令行支持 `--url http://127.0.0.1:端口` 指定本机已运行的服务。平板具备原网页的实际操作权限，务必只连接自己的 Outrider 服务。操作设置、规划路线等会按网页原有逻辑生效。VR 模块本身不向游戏注入输入。

## 座舱布局

- 「显示模式」允许组合 HUD、独立面板和虚拟平板。HUD 与独立面板同时启用会显示重复信息。通用探索、精简 HUD、地表采样会替换当前布局。应用预设前可另存副本。为不同舰船导出不同 JSON，换船后手动导入。
- 「面板布局」可单独选取 HUD、各面板和平板。坐标单位为米，X 向右、Y 向上、Z 负值在前方。旋转使用角度。关闭「跟随头部」后锚定在 SteamVR 坐姿空间。锁定抓取后仍可从电脑端调整。
- 独立面板以设定宽度为基准，文字缩放会同步改变物理宽度以保持排版。平板文字缩放调整网页缩放比例。HUD 直接在整个画布上缩放面板。
- 开启「头显内编辑」后，用右手指向面板，按住握持键移动，握持时拨动摇杆缩放。退出编辑后再操作平板。未绑定或射线偏差时先使用电脑设置窗口调整。
- 平板上的金色圆点表示指向位置。右扳机点击或拖动，摇杆上下滚动，选中文本框后按 A 呼出 SteamVR 键盘。也可在电脑设置窗口的「平板与性能」输入文字并回车。并非所有输入法和游戏内的控制器映射都已验证。
- 随附右手动作绑定模板。如果 SteamVR 报告的控制器类型不同，使用 SteamVR 控制器绑定界面为 Outrider VR 选择对应的设备，映射 aim 位姿、click 点击、grip 抓取、scroll 二维摇杆和 keyboard 键盘。各串流软件报告的设备类型可能不同。请检查游戏自身的按键冲突。

## 排查和性能

| 现象 | 检查方法 |
|---|---|
| 等待头显 | 用选项 5 检查依赖、SteamVR 和头显。在串流软件中恢复连接，再检查 SteamVR 追踪。 |
| 有连接但看不到面板 | 先运行选项 3，检查模式、显示开关和位置，重新居中。测试正常时再检查原网页的覆盖层总开关、游戏状态和面板内容。 |
| 平板空白 | 确认在实况模式，浏览器可访问同一端口的 /tablet，选项 4 安装成功。关闭再开启平板。 |
| 断线后画面消失 | 约 3 秒没有有效响应时隐藏实况内容。恢复连接后自动请求完整状态。SteamVR 退出后每 4 秒重试。 |
| 帧时间上升 | 先关闭平板测基线，再降低平板宽度和帧率。平板默认 1280 像素、15 FPS，交互上限 30 FPS。静态 HUD 上传计数应保持不变。 |
| 配置错误 | 退出 VR 后检查本机配置目录。损坏配置会重命名为 settings.invalid，读取失败时请检查目录权限。 |

配置位于 `%LOCALAPPDATA%\ED-Outrider-VR\`，含 settings.json、browser、cache 及轮转的 vr.log。导出 JSON 包含本模块的布局、模式、性能与界面偏好，不含浏览器数据。卸载时退出 VR，删除仓库内的 .venv-vr 和上述独立配置目录即可。若要保留个人布局，请先导出。不要删除原程序的 data、.venv 或 ed_outrider.toml。

## 跟进上游

1. 合并上游后核对 `outrider_vr/adapter.py` 对 GET /api/overlay、since、same、enabled、layout、panels 以及绘制函数的假设。VR User-Agent 不应触发桌面窗口心跳。新面板先使用通用位置，复核后添加正式位置、标签与测试。
2. 通过独立环境执行 `python -m unittest discover -s tests/vr -v` 或 Git Bash 的 `PYTHON=./.venv-vr/Scripts/python.exe bash scripts/verify-vr.sh`。测试只使用临时网页、合成面板、模拟 OpenVR 和进程内事件。确认 Ubuntu、Windows 的 VR 工作流和 Ubuntu 的 scripts/verify.sh 末尾分别出现 VR PASS 和 PASS。
3. 用临时数据库、合成日志和备用端口的测试服务器检查真正的 /tablet。核对路线、探索、历史、设置和语言切换。不要让自动化访问玩家服务、真实设备或触发游戏按键。
4. 参考 [Valve OpenVR 接口](https://github.com/ValveSoftware/openvr/blob/master/headers/openvr.h) 对照 pyopenvr 绑定。升级依赖前重测原始 RGBA、矩阵、指针、键盘、浏览器子进程以及 SteamVR 退出重连。

## 实机验收记录

截至 2026-12-13，本机诊断检测到 SteamVR，未检测到头显。以下均待佩戴头显实际验收。每轮记录提交、设备类型、串流方式、刷新率和错误日志，避免以桌面镜像或模拟测试代替。

| 项目 | Steam Link | PICO WiFi | PICO USB |
|---|---|---|---|
| 仪表板关闭后中文 HUD、色彩和透明度 | 待测 | 待测 | 待测 |
| 七块面板、跟随、居中、重启恢复布局 | 待测 | 待测 | 待测 |
| 控制器抓取、移动、缩放、锁定 | 待测 | 待测 | 待测 |
| 平板点击、拖动、滚动、键盘和查询 | 待测 | 待测 | 待测 |
| 地图、跳跃、地表采样、雷达和提醒 | 待测 | 待测 | 待测 |
| 服务器、SteamVR、串流中断重连 | 待测 | 待测 | 待测 |
| 同场景开关 HUD 的帧时间中位数增幅低于 5% | 待测 | 待测 | 待测 |
| 运行两小时无持续内存增长或重复面板 | 待测 | 待测 | 待测 |
