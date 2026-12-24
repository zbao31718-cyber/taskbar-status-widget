# 项目上下文交接

更新时间：2026-08-25

## 项目名称

状态栏小工具

## 项目目标

做一个轻量 Windows 任务栏右下角常驻小工具，实时显示常用硬件和网络状态，尽量与任务栏背景融为一体，方便用户不打开任务管理器也能看到当前电脑负载。

这个项目优先追求：

- 本地运行，不依赖云服务。
- 双击即可用，适合非技术用户。
- 便携复制到另一台 Windows 电脑后还能继续使用。
- 性能占用低，不为了视觉效果引入重依赖。

## 产品功能介绍

当前界面为两行三列布局：

| 第一行 | CPU | 温度 | 上传速度 |
| --- | --- | --- | --- |
| 第二行 | GPU | 内存 | 下载速度 |

当前功能：

- 显示 CPU 占用率。
- 显示 CPU 温度。
- 显示内存占用率。
- 显示 GPU 占用率。
- 显示当前真实物理网卡上传 / 下载速度。
- 固定显示在任务栏右下角托盘左侧附近。
- 背景色启动时读取任务栏颜色，减少与任务栏的割裂感。
- 根据底部任务栏高度自动调整小工具高度和宽度。
- 右键菜单提供“开机自启”和“退出”。
- 提供便携版压缩包，方便复制到其他电脑。

## 当前实现状态

整体状态：可用版本，已打包 exe 和便携包。

已完成：

- 主程序 `状态栏小工具.exe` 已生成。
- 便携包 `状态栏小工具_便携版.zip` 已生成。
- CPU / 内存 / GPU / 网速读取已接入。
- CPU 温度通过 LibreHardwareMonitor 读取。
- 开机自启开关已实现。
- 安装脚本 `install.vbs` 已实现，会创建小工具和温度监控的启动快捷方式。
- 任务栏颜色启动采样已实现。
- 启动时先隐藏窗口再取色，避免取到小工具自己的背景色。
- 按任务栏高度自动缩放尺寸已实现。

待跨设备复测：

- 不同 DPI、不同任务栏高度下的视觉比例。
- Windows 11 透明任务栏、云母效果、浅色 / 深色主题下的取色准确度。
- 另一台电脑上 LibreHardwareMonitor 的温度传感器兼容性。

## 技术栈

| 类型 | 使用内容 | 作用 |
| --- | --- | --- |
| 主语言 | Python 3.11 | 主程序开发 |
| 桌面 UI | Tkinter | 绘制小工具窗口和右键菜单 |
| Windows API | `ctypes` 调用 Win32 API | 读取 CPU、内存、任务栏位置、窗口置顶、屏幕取色 |
| 网络读取 | Windows `iphlpapi.GetIfTable` | 统计物理网卡收发字节数 |
| GPU 读取 | Windows PDH 性能计数器 | 读取 `GPU Engine` 使用率 |
| 温度读取 | LibreHardwareMonitor | 读取 CPU 温度传感器 |
| 打包工具 | PyInstaller 6.21.0 | 生成单文件 exe |
| 脚本 | VBS / BAT | 静默启动、安装自启、启动温度监控、诊断 |

## 项目目录说明

```text
状态栏小工具/
├─ status_widget.py                 # 主程序，包含数据读取、窗口显示、任务栏定位、右键菜单
├─ 状态栏小工具.exe                 # PyInstaller 打包后的主程序
├─ 状态栏小工具_便携版.zip          # 便携交付包
├─ 状态栏小工具.spec                # PyInstaller 配置
├─ README.md                        # 用户使用说明
├─ PROJECT_CONTEXT.md               # 项目上下文交接
├─ DEVELOPMENT_LOG.md               # 开发记录
├─ TODO.md                          # 后续任务和已知问题
├─ ARCHITECTURE.md                  # 架构说明
├─ install.vbs                      # 换电脑安装脚本，创建自启并启动两部分程序
├─ 启动任务栏小工具.vbs             # 静默启动主程序，优先启动 exe
├─ 启动任务栏小工具.bat             # 命令行启动主程序，适合调试
├─ 启动温度监控.vbs                 # 写入 LHM 配置并启动温度服务
├─ 诊断.bat                         # 运行主程序诊断模式
├─ 换电脑使用说明.txt               # 给非技术用户看的换机说明
├─ tools/
│  └─ LibreHardwareMonitor/         # 温度监控依赖及其 DLL
├─ build/                           # PyInstaller 构建中间产物，可重新生成
└─ __pycache__/                     # Python 缓存，可忽略
```

说明：

- `build/` 和 `__pycache__/` 不属于必须迁移内容。
- `.git` 目录当前不可用，`git status` 显示不是有效 Git 仓库。迁移时不要依赖它保存历史。
- `tools/LibreHardwareMonitor/` 是温度功能的必要依赖，不能只复制 exe。

## 核心模块说明

核心代码都在 `status_widget.py`。

| 模块 | 位置 | 作用 |
| --- | --- | --- |
| 常量配置 | 文件顶部 | 刷新间隔、窗口尺寸、LibreHardwareMonitor 地址、Win32 常量 |
| 启动控制 | `ensure_single_instance`、`get_startup_command`、注册表函数 | 防止重复启动，控制开机自启 |
| CPU 读取 | `CpuReader` | 通过 `GetSystemTimes` 计算 CPU 忙碌比例 |
| 内存读取 | `MemoryReader` | 通过 `GlobalMemoryStatusEx` 读取内存占用率 |
| 温度读取 | `TemperatureReader` | 优先读 `http://127.0.0.1:8085/data.json`，失败后尝试 WMI |
| 网络读取 | `NetworkReader` | 通过 `GetIfTable` 读取物理以太网 / Wi-Fi 网卡流量 |
| GPU 读取 | `GpuReader` | 通过 PDH 查询 `\GPU Engine(*)\Utilization Percentage` |
| 数据聚合 | `SystemStats` | 统一采样 CPU、温度、内存、GPU、上下行 |
| 格式化 | `format_percent`、`format_temperature`、`format_speed` | 转成界面显示文字 |
| 任务栏定位 | `get_taskbar_rect`、`calculate_taskbar_position` | 获取任务栏区域并计算小工具位置 |
| 自适应尺寸 | `calculate_widget_metrics`、`apply_layout_metrics` | 根据任务栏高度调整窗口和字体 |
| 任务栏取色 | `sample_rect_color`、`sample_taskbar_color` | 从屏幕像素取任务栏背景色 |
| UI | `StatusWidget` | Tkinter 窗口、两行布局、右键菜单、定时刷新 |
| 诊断入口 | `diagnose` | 控制台打印当前采样值 |
| 主入口 | `main` | 处理 `--diagnose`、DPI、单实例、启动 UI |

## 重要代码文件说明

### `status_widget.py`

项目主程序，单文件架构。它同时负责：

- 采集系统状态。
- 绘制窗口。
- 贴合任务栏。
- 右键菜单。
- 开机自启。
- 诊断模式。

这个文件体积较大，后续维护时建议精准修改，不建议一次性重构。

### `启动任务栏小工具.vbs`

静默启动入口。逻辑：

1. 查找当前目录下第一个 exe。
2. 结束已存在的同名 exe 或 `status_widget.py` 进程。
3. 优先启动 exe。
4. 没有 exe 时尝试用 `pythonw.exe` 启动源码。

实际影响：用户双击不会弹命令行窗口。

### `启动温度监控.vbs`

温度监控启动入口。逻辑：

1. 定位 `tools\LibreHardwareMonitor\LibreHardwareMonitor.exe`。
2. 检查 LHM 是否已经运行。
3. 写入 `LibreHardwareMonitor.config`。
4. 开启 Web Server，监听 `127.0.0.1:8085/data.json`。
5. 最小化启动 LHM。

实际影响：CPU 温度依赖这个脚本先启动或随开机启动。

### `install.vbs`

换电脑安装入口。逻辑：

1. 扫描当前目录找到小工具启动脚本和温度监控脚本。
2. 在用户启动文件夹创建两个快捷方式：
   - `StatusBarWidget.lnk`
   - `LibreHardwareMonitorForStatusWidget.lnk`
3. 立即启动温度监控。
4. 再启动小工具。

实际影响：新电脑上双击 `install.vbs` 后，登录 Windows 会自动启动两部分。

### `状态栏小工具.spec`

PyInstaller 打包配置。当前为单文件、无控制台窗口模式：

```text
console=False
name='状态栏小工具'
```

### `tools/LibreHardwareMonitor/*`

第三方温度读取工具及 DLL。它不是 Python 包，而是单独运行的 Windows 程序。小工具只读取它暴露出来的本机 HTTP / WMI 数据。

## 数据流程说明

### 主数据流

```text
Windows 系统 API / 性能计数器 / LibreHardwareMonitor
        ↓
CpuReader / MemoryReader / NetworkReader / GpuReader / TemperatureReader
        ↓
SystemStats.sample()
        ↓
format_percent / format_temperature / format_speed
        ↓
StatusWidget.update_values()
        ↓
Tkinter 标签显示到任务栏区域
```

### 温度数据流

```text
启动温度监控.vbs
        ↓
写入 LibreHardwareMonitor.config
        ↓
启动 LibreHardwareMonitor.exe
        ↓
LibreHardwareMonitor 开启本机 Web Server
        ↓
http://127.0.0.1:8085/data.json
        ↓
TemperatureReader 解析 CPU Package / Tctl / Tdie / Core 温度
        ↓
界面显示温度
```

### 任务栏视觉数据流

```text
get_taskbar_rect()
        ↓
calculate_widget_metrics() 根据任务栏高度算窗口尺寸
        ↓
calculate_taskbar_position() 算托盘左侧位置
        ↓
sample_rect_color() 在即将覆盖的任务栏区域取色
        ↓
apply_taskbar_theme() 设置窗口和文字颜色
```

## 当前运行方式

### 普通用户运行

双击：

```text
状态栏小工具.exe
```

或者：

```text
启动任务栏小工具.vbs
```

### 新电脑安装

1. 解压 `状态栏小工具_便携版.zip`。
2. 双击 `install.vbs`。
3. 如果 LibreHardwareMonitor 第一次启动时有权限提示，允许。
4. 等待 10-15 秒，确认温度从 `--°C` 变成实际数值。

### 开发运行

建议使用 Python 3.11：

```powershell
py -3.11 .\status_widget.py
```

诊断模式：

```powershell
py -3.11 .\status_widget.py --diagnose
```

打包：

```powershell
py -3.11 -m PyInstaller --noconfirm --onefile --windowed --name "状态栏小工具" --distpath "." --workpath "build" --specpath "." "status_widget.py"
```

注意：当前机器上 `python` 命令优先指向 Codex/Hermes 的虚拟环境，里面没有 PyInstaller。继续开发时建议使用 `py -3.11` 或 Python 3.11 的完整路径。

## 开发注意事项

- 不要只复制 `状态栏小工具.exe`，否则 CPU 温度功能缺少 LibreHardwareMonitor。
- 温度显示 `--°C` 不代表小工具坏了，通常是 LibreHardwareMonitor 未运行、接口未开启，或该电脑传感器不开放。
- 当前只针对 Windows 桌面任务栏场景，没有 macOS / Linux 支持。
- 任务栏定位主要使用主任务栏 `Shell_TrayWnd`，多显示器副任务栏未做完整适配验证。
- 取色来自屏幕像素。透明任务栏、壁纸、系统主题会影响颜色，无法保证 100% 与系统内部渲染一致。
- GPU 依赖 Windows `GPU Engine` 性能计数器。个别显卡、驱动或系统策略可能无法读取。
- 网络速度统计的是物理以太网 / Wi-Fi 当前实际流量，不是测速软件的带宽测试结果。
- `build/` 可删除后重新生成；`tools/LibreHardwareMonitor/` 不要随意删。
- 当前无数据库、无环境变量、无云端 API Key。

## 迁移风险检查

| 检查项 | 当前结论 | 对迁移的影响 |
| --- | --- | --- |
| 环境变量说明 | 当前没有必需环境变量 | 新电脑不需要配置 `.env` 或系统环境变量 |
| Python 依赖说明 | 开发依赖 Python 3.11 和 PyInstaller；运行 exe 不需要 Python | 新电脑如果只使用便携版，不需要装 Python；继续开发和打包才需要 |
| 硬编码配置 | 存在刷新间隔、窗口尺寸范围、LHM 地址 `127.0.0.1:8085` 等常量 | 后续如需给用户调参，建议增加 `config.json` |
| 本地路径依赖 | VBS 基本使用脚本所在目录 `scriptDir`；BAT 里优先写了 `%LocalAppData%\Programs\Python\Python311\pythonw.exe`，并有 `pythonw.exe` 兜底 | 便携使用正常；开发模式在不同电脑上建议用 `py -3.11` |
| 数据库迁移 | 没有数据库 | 不存在数据库迁移问题 |
| 第三方 API 配置 | 没有云端第三方 API；只有 LibreHardwareMonitor 本机接口 | 不需要 API Key；但必须保留 `tools\LibreHardwareMonitor\` |
| 版本管理 | 当前 `.git` 不可用，`git status` 报不是仓库 | 新电脑继续开发前建议重新初始化 Git |
