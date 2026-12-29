<p align="center">
  <img src="docs/images/banner.png" alt="ED Outrider" width="800">
</p>

# ED Outrider 简体中文版

ED Outrider 是《Elite Dangerous》的第三方开源探索工具。它在本机实时读取游戏日志，在浏览器中显示附近有哪些星系、当前星系里有什么、未出售数据值多少钱，以及跳走前还有什么值得做。

ED Outrider 的原作者是 **weslocke**。**Asina2333** 与 **Codex（OpenAI）** 仅参与本 Fork 的简体中文本地化。 [原版项目](https://github.com/weslocke/ED-Outrider)

工具从 [Spansh](https://spansh.co.uk) 查询社区数据，必要时回退到 [EDSM](https://www.edsm.net)，再叠加你的扫描记录。可选的 EDDN、EDSM 和 Inara 上传默认关闭。除了桌面浏览器，也可以通过 `/tablet` 在平板上使用触控网页，或在家用服务器上以 Docker 运行。 [上传说明](docs/guide/uploads.md)

本仓库维护桌面与平板网页的简体中文界面。首次打开默认显示英文，可在桌面 **设置 → 显示 → 界面语言** 或平板 **设置 → 界面语言** 选择 **简体中文**。选择会保存在当前浏览器，切换时自动刷新，缺译的界面文字会显示英文。

<a id="-getting-started"></a>

## 下载与安装

从 [简体中文版最新 Release](https://github.com/Asina2333/ED-Outrider_zh-cn_languagepack/releases/latest) 的 **Assets** 下载源码包。版本号和更新内容以发布页为准。

| 平台 | 获取方式 |
|---|---|
| Windows | 下载 **Source code (zip)**，解压到独立目录，再双击 `launch_outrider.bat`。 |
| Linux | 下载 **Source code (tar.gz)** 并解压，或克隆本仓库，运行 `./launch_outrider.sh`。 |
| Docker | 从本仓库源码使用 `docker compose up -d --build` 构建并启动。 [Docker 安装说明](docs/guide/install.md#-running-as-a-server-docker) |

安装需要 Python 3.11 或更高版本。Windows 使用 Piper 自然语音时，请用 64 位 Python 3.11 至 3.14。首次启动会准备 Python 环境。默认地址为 <http://127.0.0.1:8025/>，如果改过端口，请使用启动窗口显示的地址。游玩期间保持启动窗口运行，可以最小化。 [下载 Python](https://www.python.org/downloads/) · [首次启动排错](docs/guide/install.md#if-the-first-start-fails)

```bash
git clone https://github.com/Asina2333/ED-Outrider_zh-cn_languagepack.git
cd ED-Outrider_zh-cn_languagepack
./launch_outrider.sh
```

从 Git 克隆的用户可以停止 Outrider 后运行 `git pull` 更新。下载源码包的用户可从本仓库的发布页获取新版本。更新前可备份 `data/` 和 `ed_outrider.toml`。 [简体中文版发布页](https://github.com/Asina2333/ED-Outrider_zh-cn_languagepack/releases/latest) · [更新说明](docs/guide/install.md#updating)

> [!WARNING]
> 请在家庭网络内使用 Outrider。如需从外网访问，请通过 VPN 接入家庭网络。

## 当前汉化进度

简体中文版 `v2026.12.26.1` 基于上游 `v2026.12.26`，新增银河航迹、深核采矿、航母跃迁阶段、EDDB2 和 OBS 等功能的中文界面。[本版更新说明](docs/guide/whats-new.md#zh-cn-v2026-12-26-1)

| 区域 | 当前覆盖 |
|---|---|
| 总览、附近与当前星系 | 导航、状态卡、未出售数据详情、附近星系筛选与表格、天体详情、图例、复制名称 |
| 启动、登录与探索工具 | 启动和登录页、搜索、书签、地图、路线规划及实时页的主要操作和提示。九种 Spansh 路线类型显示中英文 |
| 采样、图鉴、历史与装备 | 采样和出售状态、图鉴统计、历史及日志摘要。词表收录的材料、商品、模块和工程蓝图显示中英文 |
| 设置 | 桌面和平板的告警与设置说明，涵盖语音、探索、采矿、自动锁定、截图、显示及共享。自动锁定宏速查表随网页语言切换 |
| 游戏内覆盖层 | 在桌面「设置 → 游戏内覆盖层 → 游戏内面板语言」选择简体中文，可切换游戏内面板、测试面板和布局调整提示 |

星系、物种、舰船、站点、定居点、银河区域、阵营和势力等游戏专名保留来源名称。复制游戏名称时使用原名。部分高级设置说明、动态状态及图鉴、历史和工程页面提示仍显示英文。语音台词、识别口令和 Android 原生界面沿用现有语言。原始日志、诊断日志和 CSV／JSON 导出沿用既有格式。

<p align="center">
  <img src="docs/images/overview.png" alt="总览示意：左侧为附近星系，右侧为当前星系" width="900">
</p>

<details>
<summary>27 英寸显示器上的总览（2560×1440）</summary>
<p align="center">
  <img src="docs/images/overview-27in.png" alt="2560×1440 分辨率下的总览完整列" width="900">
  <br><sub>原项目总览示意，点击图片查看原尺寸。</sub>
</p>
</details>

<a id="-at-a-glance"></a>

## 主要功能

| 功能 | 用途 |
|---|---|
| 附近星系 | 查看 25 ly 内社区已报告的星系。锁定目标时用不同音效提示未知、已知但未扫完及已探索状态。 |
| 当前星系 | 查看天体价值、重力、大气、行星环、热点、轨道距离及可能出现的生物。3D 星系地图显示天体轨道、建议绘图与采样顺序和已到访地点，可复制 Markdown 摘要。 |
| 稀有发现与探索待办 | 标记稀有恒星、星际现象、Guardian 或 Thargoid 地点、可能的绿色气体巨行星和图鉴新条目。离开时可提醒仍值得绘图或采样的天体。 |
| 未出售数据 | 估算星图数据与异星生物样本收益，计入奖励并提示可出售位置。还可查看首次发现、赏金凭证、战斗债券和可交付的地点。 |
| 地表探索 | 查看采样进度、距下一采样点的距离、地表轨迹、图鉴地点和地表标记。可记录 Rhino 采矿设备及每个天体的采集结果。 |
| 燃料 | 查看满载航程、每跳耗油、预计剩余跳数、采集进度和下一段航程的补给提示。 |
| 地图、路线与书签 | 查找附近待办、跟踪游戏内路线、设定书签和下一站，按星系分组（Boxel）探索，并通过 Spansh 规划 Neutron Highway、Road to Riches、Expressway to Exomastery 和贸易路线。 |
| 航母、货物与市场 | 根据日志跟踪货舱与舰队航母的库存及氚，查找可停靠和提供所需服务的站点或舰队航母，比较市场价格。 |
| 指挥官、日志与历史 | 查看日志事件、采样去向、舰船和仓储模块、任务和社区目标、工程蓝图、势力进度、交易收入、航行记录和生涯统计。 |
| 行星环采矿 | 提示值得开采的行星环、无人机和货舱状态、达到阈值的矿物、本轮最富矿石、采矿小结及热点记录。 |
| 语音、实时页与平板 | 可用 Piper 或浏览器语音播报，支持多种风格及分工。触控布局提供主题、舰船状态和控制栏。语音查询可选接入 AI。 |
| 截图 | 将 F10 和 Alt+F10 的 BMP 转为 PNG、JPG 或 WebP。支持按地点命名、缩放与裁剪、复制到剪贴板，以及将识别到的植物或地质截图保存至图鉴目录。 |
| 游戏电脑自动化 | 可在跃迁抵达时自动初始扫描，在 FSD 超充后锁定下一站。Linux 支持 HOTAS 副驾驶按钮。Windows 的按键自动化为实验功能。 |

<a id="-the-guide"></a>

## 使用指南

下列详细指南主要沿用上游英文文档。

| 文档 | 内容 |
|---|---|
| [更新历史](docs/guide/whats-new.md) | 简体中文版更新说明及上游版本历史。 |
| <a id="-running-as-a-server-docker"></a><a id="-other-devices-on-your-network"></a><a id="-backups"></a>[安装与运行](docs/guide/install.md) | Windows、Linux、Docker、其他设备和备份。 |
| <a id="-the-views"></a>[网页界面](docs/guide/views.md) | 状态卡、路线栏、各标签页与桌面主题。 |
| <a id="-the-surface-map"></a>[实时页](docs/guide/now.md) | 副屏和平板界面、3D 星系图、地表地图和 Rhino 采矿。 |
| [探索与异星生物](docs/guide/exploration.md) | 采样、图鉴、出现条件、绿色气体巨行星和 Boxel 探索。 |
| <a id="-the-neutron-highway"></a>[路线规划](docs/guide/plot-route.md) | Neutron Highway、勘测和贸易路线、目标定位和停靠服务。 |
| <a id="-cargo-and-your-carrier"></a><a id="-trading"></a>[货物与贸易](docs/guide/cargo-and-trading.md) | 货舱、舰队航母、氚、市场价格与贸易路线。 |
| <a id="-alerts"></a><a id="-the-voice"></a><a id="-ask-outrider-by-voice"></a><a id="-ask-an-ai-about-your-game"></a>[语音与告警](docs/guide/voice-and-alerts.md) | 播报、风格、台词管理、语音指令和 AI。 |
| <a id="-auto-honk"></a><a id="-the-co-pilot-button"></a>[自动化](docs/guide/automation.md) | 自动初始扫描、副驾驶按钮和截图。 |
| <a id="-on-a-tablet"></a>[平板](docs/guide/tablet.md) | `/tablet` 触控布局、舰船页和 Android 应用。 [独立 Android 项目](https://github.com/weslocke/ED-Outrider-Android) |
| [游戏内覆盖层](docs/guide/overlay.md) | 游戏画面上的面板及其布局设置。 |
| [上传](docs/guide/uploads.md) | EDDN、EDSM 和 Inara 的上传内容、队列和密钥。 |
| <a id="-settings"></a><a id="-good-to-know"></a>[设置](docs/guide/settings.md) | 设置搜索、服务器、备份、配置项和命令行。 |
| <a id="-for-the-curious"></a>[贡献与开发](docs/guide/for-developers.md) | 代码结构与状态 API。 [贡献者指南](docs/AGENT_GUIDE.md) |

<a id="credits-and-licence"></a>

## 来源、致谢与许可

**原作者及上游维护者：weslocke。简体中文本地化：Asina2333、Codex（OpenAI）。** ED Outrider 按 [GNU GPL v3 或更高版本](LICENSE) 发布。各项数据和素材适用其各自的许可。 [上游项目](https://github.com/weslocke/ED-Outrider) · [更新日志](docs/CHANGELOG.md)

| 数据或素材 | 来源与使用方式 |
|---|---|
| 星系、天体、站点与路线 | 运行时查询 [Spansh](https://spansh.co.uk) 和 [EDSM](https://www.edsm.net)，适用各自服务条款。 |
| 编目景点 | CMDR Orvidius 的 [EDAstro Galactic Encyclopedia Catalog](https://edastro.com/gec/)，[CC BY-NC-SA 3.0](https://creativecommons.org/licenses/by-nc-sa/3.0/)，运行时获取。 |
| 生物出现条件、星云、颜色与间距 | Canonn Research Group 汇集的规则由 [EDMC-BioScan](https://github.com/Silarn/EDMC-BioScan) 维护，GPL v2 或更高版本。颜色规则来自 [EDMC-ExploData](https://github.com/Silarn/EDMC-ExploData)，GPL v2。采样间距来自游戏。 |
| 银河区域、地表采矿、行星环 | [EliteDangerousRegionMap](https://github.com/klightspeed/EliteDangerousRegionMap)（MIT），CMDR Grumlop 的 [地表采矿调查](https://edfieldmanual.com/index.php?title=Module:Data/SurfaceMiningProspecting)（CC BY-SA 4.0），以及 [Elite Dangerous Wiki](https://elite-dangerous.fandom.com/wiki/Miner) 上的行星环资料（CC BY-SA，重录数据）。 |
| 图鉴、地质现象与地点 | [Canonn](https://canonn.science) 的图鉴、截图和地点报告，图片外链并注明原作者，适用 Canonn 的条款。 |
| 工程蓝图、停靠台布局 | EDCD 的 [coriolis-data](https://github.com/EDCD/coriolis-data)（游戏数据适用 Frontier 条款），Bernd Gollesch 的 [LandingPad](https://github.com/bgol/LandingPad)（GPL v2 或更高版本）。 |
| 上传规则 | 参考 [EDMarketConnector](https://github.com/EDCD/EDMarketConnector)，GPL v2 或更高版本，附 EDCD 声明。 |
| 舰船插图和星图标记 | Frontier 的设计，由 [Elite Dangerous Almanac](https://github.com/Elite-Dangerous-Almanac/Almanac-Core) 绘制，适用 Frontier 非商业媒体使用条款，Almanac 自有部分采用 MIT。 [舰船素材声明](static/ships/CREDITS.txt) · [星图图标声明](static/icons/elite/CREDITS.txt) |
| 社区语音与线条图标 | Hugging Face 上的 warmf、Mira、LibriVox Australian 和 ManyVoice 语音由用户选择后下载，来源与许可证列在 [语音清单](resources/community_voices.json)。线条图标来自 [Lucide](https://lucide.dev)（ISC）。 |
| 估算模型与覆盖层 | 探索收益和合成配方参考 [EDDiscovery](https://github.com/EDDiscovery/EliteDangerousCore)（[Apache 2.0](outrider/LICENSE-apache-2.0.txt)）。覆盖层部分代码改编自 [EDMC Modern Overlay](https://github.com/SweetJonnySauce/EDMCModernOverlay)（GPL v3）。 |

感谢 [Pioneer](https://github.com/Silarn/EDMC-Pioneer)、[SrvSurvey](https://github.com/njthomson/SrvSurvey) 和 [EDEngineer](https://github.com/msarilar/EDEngineer) 提供的思路和交叉参考。平板主题徽记的来源和许可见 [素材声明](static/emblems/CREDITS.txt)。

<p align="center"><sub>
ED Outrider 获 Frontier Developments plc 许可，将 Elite Dangerous 的图像和素材用于非商业用途。Frontier Developments 未参与制作，也未为本项目背书。
</sub></p>
