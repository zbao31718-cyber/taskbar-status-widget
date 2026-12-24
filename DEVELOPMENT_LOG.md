# 开发记录

更新时间：2026-12-24

## 当前开发进度

项目处于“可用交付版 + 跨设备适配待复测”状态。

已打包：

- `状态栏小工具.exe`
- `状态栏小工具_便携版.zip`

核心功能已经可用：

- CPU、内存、GPU、上传、下载显示。
- CPU 温度显示。
- 任务栏右下角常驻。
- 右键菜单。
- 开机自启。
- 换电脑安装脚本。

## 已完成开发内容

### 基础显示能力

- 实现两行三列布局：
  - 第一行：CPU、温度、上传速度。
  - 第二行：GPU、内存、下载速度。
- 使用 Tkinter 创建无边框、置顶窗口。
- 固定显示在任务栏右下角托盘左侧附近。
- 设置工具窗口样式，减少任务栏普通窗口图标干扰。

### 系统状态读取

- CPU：通过 Windows `GetSystemTimes` 读取，按两次采样差值计算占用率。
- 内存：通过 `GlobalMemoryStatusEx` 读取系统内存占用率。
- GPU：通过 PDH 性能计数器读取 `GPU Engine`。
- 网速：通过 `iphlpapi.GetIfTable` 读取真实物理网卡流量。
- 网卡过滤：排除 VPN、虚拟机、蓝牙、WAN Miniport、TAP/TUN、过滤驱动等非物理流量。

### 温度读取

- 接入 LibreHardwareMonitor。
- 优先读取 `http://127.0.0.1:8085/data.json`。
- JSON 接口失败时尝试读取 `root/LibreHardwareMonitor` WMI。
- 优先选择 CPU Package / Tctl / Tdie / Core 等传感器。
- 温度刷新间隔为 5 秒。
- 温度缺失时降频到 15 秒重试，避免无意义占用。

### 任务栏视觉适配

- 启动时读取任务栏颜色。
- 最近修改为：启动时先隐藏窗口，取小工具即将覆盖区域的任务栏颜色，再显示。
- 根据任务栏高度计算小工具尺寸：
  - 基准尺寸：`320x42`
  - 高度范围：`36-58`
  - 宽度范围：`300-440`
- 浅色 / 深色背景下分别使用不同文字颜色。

### 右键菜单

- 保留两个必要功能：
  - 开机自启
  - 退出
- 移除了不必要的拖动、贴回任务栏、手动置顶等功能。
- 菜单可通过空白区域点击关闭。

### 开机自启和安装

- 小工具自身的右键菜单可写入当前用户 Run 注册表项。
- `install.vbs` 会创建启动文件夹快捷方式：
  - 小工具启动快捷方式。
  - LibreHardwareMonitor 启动快捷方式。
- `启动温度监控.vbs` 会自动写入 LHM 配置：
  - 最小化到托盘。
  - 不开日志。
  - 不显示复杂图表。
  - 开启 Web Server。
  - 端口 `8085`。

### 打包交付

- 使用 PyInstaller 打包成单文件 exe。
- 生成便携包，包含 exe、脚本、说明文档和 LibreHardwareMonitor。
- 最近一次便携包曾复制到桌面 `跨设备同步` 文件夹。

## 最近修改内容

### 任务栏颜色取色逻辑

修改前：

- 从任务栏多个固定点取中位色。
- 换电脑后可能取到偏黄、偏灰或与小工具所在位置不一致的颜色。

修改后：

- 启动时先隐藏小工具。
- 计算小工具即将显示的位置。
- 直接从该区域采样任务栏颜色。
- 如果失败，再退回原来的任务栏整体采样。

修改原因：

- Windows 11 任务栏可能是透明 / 半透明背景，受壁纸和图标区域影响。
- 固定点取色在不同电脑上不稳定。

### 任务栏高度自适应

修改前：

- 固定窗口尺寸 `320x42`。
- 另一台电脑任务栏更高时，小工具看起来偏小。

修改后：

- 根据任务栏高度动态计算窗口高度和宽度。
- 同步调整字体和内边距。

修改原因：

- 需要支持不同任务栏高度、不同 DPI、不同缩放比例。

### 打包环境确认

当前机器存在多个 Python：

- `python` 当前优先指向 Codex/Hermes 虚拟环境。
- `py -3.11` 指向 Python 3.11.9。
- PyInstaller 6.21.0 安装在 Python 3.11 环境。

实际影响：

- 打包时不要直接用 `python -m PyInstaller`，除非确认当前 `python` 就是 Python 3.11 环境。
- 推荐用 `py -3.11 -m PyInstaller ...`。

## 遇到的问题

| 问题 | 根因 | 当前处理 |
| --- | --- | --- |
| 右键退出后任务栏留白 | 窗口退出时未及时隐藏 / 任务栏未重绘 | 退出流程中先移到屏幕外、隐藏窗口、多次触发任务栏重绘 |
| Win+D 后短暂不显示 | 桌面显示动作会影响置顶窗口可见性 | 增加 `KEEP_VISIBLE_MS` 循环，定期恢复位置和可见性 |
| 右键菜单挡住退出按钮或不消失 | 菜单位置和焦点处理不完善 | 改为监控外部点击关闭，并调整菜单位置 |
| 网速与测速软件差异大 | 小工具显示实际当前流量，测速软件显示主动压测带宽；同时早期可能统计到虚拟网卡或过滤层 | 当前只统计真实物理以太网 / Wi-Fi |
| CPU/GPU 与任务管理器不完全一致 | 采样频率、统计口径、平滑方式不同 | 对 CPU/GPU 做最近 3 次采样平滑 |
| 温度不显示 | 小工具自身不能直接读所有传感器，需要外部硬件监控数据源 | 接入 LibreHardwareMonitor |
| 换电脑后颜色不融入任务栏 | 原取色算法取的是固定点，不一定是小工具位置颜色 | 改为启动时采样小工具覆盖区域 |
| 换电脑后比例不适配 | 固定窗口尺寸 | 改为按任务栏高度自动缩放 |

## 已解决的问题

- 固定在任务栏右下角，不再允许拖动。
- 简化右键菜单，只保留开机自启和退出。
- 打包成 exe。
- 提供便携包。
- 温度读取方案确定为单独运行 LibreHardwareMonitor。
- LibreHardwareMonitor 开机启动、托盘最小化、不启用日志、不显示图表。
- 当前网速改为统计真实物理网卡流量。
- 启动时任务栏取色只执行一次，避免锁屏 / 解锁时取到异常颜色。
- 启动取色改为更贴近小工具所在区域。
- 窗口比例改为按任务栏高度计算。

## 正在开发中的功能

严格说没有“半写完但不能运行”的功能。当前正在验证的是跨设备表现：

- 另一台电脑上的任务栏取色是否足够接近。
- 另一台电脑上的任务栏高度缩放是否符合视觉预期。
- 不同硬件温度传感器是否能被 LibreHardwareMonitor 正确暴露。

## 2026-12-24 接管与开发环境重建

### 背景

在新电脑（Windows 11 Home China 26300，1920x1080 @ 100%，浅色透明任务栏高度 48px）接管项目，完成全量文档与源码审阅及本地环境检查。

### 本次完成内容

- 通过 `winget` 安装 **Python 3.11.9**（`C:\WINDOWS\py.exe` 及 `%LocalAppData%\Programs\Python\Python311\python.exe` / `pythonw.exe`，内置 `Tkinter 8.6`）。
- 在 Python 3.11 环境中安装 **PyInstaller 6.22.3**，恢复源码运行与单文件打包能力。
- 执行 `py -3.11 .\status_widget.py --diagnose` 验证通过：CPU / 内存 / GPU / 上传 / 下载均正常采样，温度因 `LibreHardwareMonitor.exe` 尚未启动显示 `--°C`。
- 确认原工作区 `.git` 为空目录后将其清理，新增 `.gitignore`（忽略 `build/`、`__pycache__/`、生成产物 exe/zip 及运行期 `LibreHardwareMonitor.config`），初始化本地 Git 仓库（`main` 分支）并提交基线 `707b7be`。

### 发现的待跟踪事项

- 本机注册表 `HKCU\...\Run\StatusBarWidget` 指向桌面旧便携版副本，而 `shell:startup` 尚未配置快捷方式。
- 本机开启了系统代理 `127.0.0.1:10808`，后续建议在 `TemperatureReader` 中显式绕过系统代理直连本机 `127.0.0.1:8085`。

## 2026-12-24 透明背景与温度免手动自动启动改造（v0.2.0）

### 解决的问题

1. **锁屏停留后再进桌面背景色突兀**：开机自启早于解锁完成时，旧版仅在启动瞬间截屏取色一次，容易吸到锁屏壁纸或黑屏颜色且进入桌面后不再修正。
2. **温度显示每次需单独打开**：`LibreHardwareMonitor.exe` 的 manifest 要求 `requireAdministrator` 管理员权限，传统 `shell:startup` 快捷方式在开机时无法静默拉起，且主程序本身不会联动启动 LHM。

### 具体修改内容

- `status_widget.py`（升级至 `APP_VERSION = "0.2.0"`）：
  - 新增透明背景模式（`TRANSPARENT_BACKGROUND = True`），通过 `-transparentcolor` 镂空窗口底色，并读取注册表 `SystemUsesLightTheme` 自动匹配浅色/深色任务栏文字配色与过渡底色（`#f2f3f5` / `#1f2328`），每 3 秒检查一次系统主题变化。
  - 完整保留原有实色取色逻辑作为可切换兜底，并补充 `is_workstation_locked()`（`OpenInputDesktop`）锁屏检测与解锁后延迟重取色保护。
  - 新增 `ensure_temperature_monitor_running()`：主程序启动 2.5 秒后在后台线程自动检测 `127.0.0.1:8085` 与 `LibreHardwareMonitor.exe` 进程，若未运行则写入精简配置并通过 `ShellExecuteW(..., "runas", ...)` 自动拉起 LHM，同时触发 25 秒内每 3 秒快速重试温度读取。
  - `TemperatureReader` 改用 `ProxyHandler({})` 强制直连本机 `127.0.0.1:8085`（避免本地系统代理干扰），修复开机 15 秒内首次采样延迟，且仅在 LHM 进程存在时才尝试 WMI 回退。
  - 统一 `is_startup_enabled()` / `set_startup_enabled()`，同时兼容识别和清理 `HKCU\...\Run` 与 `shell:startup\StatusBarWidget.lnk`。
- `启动温度监控.vbs`：
  - 新增 `/install-autostart`、`/silent`、`/user:` 参数支持，通过 PowerShell `Register-ScheduledTask` 注册 `StatusBarWidget_LibreHardwareMonitor` 计划任务（登录触发、延迟 3 秒、`RunLevel = Highest`、允许电池启动且无超时限制）。
  - 手动普通权限启动时若 `shell.Run` 因权限不足报错，自动回退 `ShellExecute(..., "runas", 7)` 申请提权并最小化启动。
- `install.vbs`：
  - 创建小工具启动快捷方式并清理旧版 `LibreHardwareMonitorForStatusWidget.lnk` 及可能指向旧目录的 `HKCU\Run\StatusBarWidget` 残留项。
  - 单次提权调用 `启动温度监控.vbs /install-autostart` 注册开机静默温度任务并立即启动 LHM，再以普通权限拉起状态栏小工具。
- 同步更新 `README.md`、`换电脑使用说明.txt`、`TODO.md`，并重新打包 `状态栏小工具.exe` 与 `状态栏小工具_便携版.zip`。

## 2026-12-24 开源发布准备（GitHub `taskbar-status-widget`）

- 新增 `LICENSE`（GNU GPL-3.0）与 `THIRD_PARTY_LICENSES.md`（LibreHardwareMonitor MPL-2.0 第三方声明）。
- 更新 `.gitignore` 将第三方二进制目录 `tools/LibreHardwareMonitor/*` 排除在源码仓库之外，仅保留 `tools/LibreHardwareMonitor/README.txt` 说明；便携版压缩包通过 GitHub Releases（`v0.2.0`）发布。
- 更新 `README.md` 补充开源下载指引、源码开发说明与协议章节。
- 补充脱敏裁剪后的 Windows 11 任务栏实拍效果图 `docs/taskbar-preview.png` 并嵌入 `README.md`。

## 当前开发结论

项目已经完成 MVP 到可交付版本。下一阶段不建议继续堆新功能，优先做三件事：

1. 在另一台电脑上复测安装、取色、缩放、温度。
2. 把打包流程固化成脚本，减少手动打包出错。
3. 修复或明确多显示器、副任务栏、透明任务栏这类边界场景。

