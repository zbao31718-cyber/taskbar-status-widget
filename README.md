# 状态栏小工具 (Taskbar Status Widget)

一个轻量级、纯本地运行的 Windows 10/11 任务栏右下角状态小工具，采用**透明背景**贴合任务栏，实时显示：

- CPU 占用率
- CPU 温度
- 内存占用率
- GPU 占用率
- 当前物理网卡上传速度
- 当前物理网卡下载速度

它的目标是：不打开任务管理器、不引入重型框架，也能在任务栏上快速看到电脑当前负载。

![Windows 11 任务栏实拍效果](docs/taskbar-preview.png)

## 下载与快速使用（推荐普通用户）

1. 前往本仓库的 **[GitHub Releases](https://github.com/zbao31718-cyber/taskbar-status-widget/releases)** 页面，下载最新的 `状态栏小工具_便携版.zip`（已内置测温依赖，不需要安装 Python）。
2. 将压缩包解压到固定文件夹（如 `D:\工具\状态栏小工具`）。
3. 双击 `install.vbs`，在弹出的 Windows 权限提示中点一次 **“是”**。
4. 等待 5～10 秒，任务栏右下角即会出现透明状态小工具并自动显示 CPU 温度；以后每次开机均会自动静默启动，不再弹窗。

## 当前界面

当前布局为两行三列：

```text
CPU    温度    上传速度
GPU    内存    下载速度
```

小工具会固定在任务栏右下角托盘区域左侧附近。当前版本采用**透明背景**，根据 Windows 系统任务栏的浅色/深色主题自动切换文字颜色，并根据任务栏高度自动调整小工具尺寸。

## 环境要求

### 普通使用

- Windows 10 / Windows 11
- 不需要安装 Python
- 解压便携包后可直接运行

### CPU 温度显示

CPU 温度依赖独立的第三方开源组件 [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor)（MPL-2.0），放置路径为：

```text
tools\LibreHardwareMonitor\LibreHardwareMonitor.exe
```

- **普通用户**：GitHub Releases 中的 `状态栏小工具_便携版.zip` 已内置该组件，解压后直接运行 `install.vbs` 即可。
- **开发者从源码运行**：请从 [LibreHardwareMonitor Releases](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/releases) 下载并解压到 `tools\LibreHardwareMonitor\` 目录。

如果 LibreHardwareMonitor 没有运行，温度会显示：

```text
--°C
```

其他数据不受影响。

### 开发和打包

建议环境：

- Python 3.11（含标准库 `tkinter`，无第三方运行时依赖）
- PyInstaller 6.x

验证环境示例：

```powershell
py -3.11 --version
py -3.11 -m PyInstaller --version
```

注意：如果本机同时安装了多个 Python 环境，建议统一使用 `py -3.11` 运行与打包，避免调用到不含 PyInstaller 或 Tkinter 的环境。

## 安装步骤

### 方式一：便携版安装

1. 解压 `状态栏小工具_便携版.zip`。
2. 双击 `install.vbs`。
3. 如果 LibreHardwareMonitor 第一次启动时弹出权限提示，请允许。
4. 等待 10-15 秒。
5. 确认任务栏上出现小工具，并且温度不再是 `--°C`。

`install.vbs` 会自动完成：

- 创建小工具开机启动快捷方式（并清理旧版冲突自启项）。
- 通过 Windows 任务计划程序注册“开机登录后以最高权限静默启动 LibreHardwareMonitor”的任务（后续开机不再弹权限框，笔记本电池模式下同样生效）。
- 写入 LibreHardwareMonitor 配置并立即启动温度监控。
- 启动状态栏小工具。

另外，即使直接双击 `状态栏小工具.exe`，若检测到后台温度监控未运行，小工具也会自动尝试拉起内置的 LibreHardwareMonitor。

### 方式二：直接启动

双击：

```text
状态栏小工具.exe
```

或者静默启动：

```text
启动任务栏小工具.vbs
```

如果只启动主程序但没有启动 LibreHardwareMonitor，CPU / 内存 / GPU / 网速仍会显示，只有温度可能显示 `--°C`。

## 启动方式

### 用户启动

```text
状态栏小工具.exe
```

### 静默启动

```text
启动任务栏小工具.vbs
```

### 启动温度监控

```text
启动温度监控.vbs
```

### 诊断模式

```powershell
py -3.11 .\status_widget.py --diagnose
```

诊断模式会在命令行输出当前采样值，例如：

```text
CPU:  12%
温度:  65°C
内存:  68%
GPU:  20%
上传: 3.0 KB/s
下载: 57 KB/s
```

## 配置说明

主要配置在 `status_widget.py` 顶部：

| 配置 | 当前值 | 说明 |
| --- | --- | --- |
| `APP_VERSION` | `0.2.0` | 当前版本号 |
| `TRANSPARENT_BACKGROUND` | `True` | 默认启用透明背景（设为 `False` 可切回实色取色模式） |
| `REFRESH_MS` | `1000` | 主界面每 1 秒刷新一次 |
| `KEEP_VISIBLE_MS` | `80` | 保持窗口贴在任务栏上的检查频率 |
| `SMOOTH_SAMPLE_COUNT` | `3` | CPU / GPU 显示使用最近 3 次采样平滑 |
| `TEMP_REFRESH_SECONDS` | `5` | 温度正常读取间隔 |
| `TEMP_MISSING_RETRY_SECONDS` | `15` | 温度缺失时重试间隔 |
| `LHM_JSON_URL` | `http://127.0.0.1:8085/data.json` | LibreHardwareMonitor 本机接口 |
| `WINDOW_WIDTH` / `WINDOW_HEIGHT` | `320` / `42` | 基准窗口尺寸 |
| `MIN_WINDOW_WIDTH` / `MAX_WINDOW_WIDTH` | `300` / `440` | 自动缩放宽度范围 |
| `MIN_WINDOW_HEIGHT` / `MAX_WINDOW_HEIGHT` | `36` / `58` | 自动缩放高度范围 |

LibreHardwareMonitor 配置由 `启动温度监控.vbs` 自动写入，主要效果是：

- 最小化到托盘。
- 关闭图表。
- 关闭日志。
- 开启本机 Web Server。
- 使用端口 `8085`。
- 不开启认证。

## 打包方式

使用 Python 3.11 环境执行：

```powershell
py -3.11 -m PyInstaller --noconfirm --onefile --windowed --name "状态栏小工具" --distpath "." --workpath "build" --specpath "." "status_widget.py"
```

生成文件：

```text
状态栏小工具.exe
```

便携包需要包含：

```text
状态栏小工具.exe
启动任务栏小工具.vbs
启动温度监控.vbs
install.vbs
换电脑使用说明.txt
README.md
tools\LibreHardwareMonitor\
```

## 常见问题

### 1. 温度显示 `--°C`

常见原因：

- LibreHardwareMonitor 没有运行。
- `127.0.0.1:8085/data.json` 没有开启。
- 安全软件拦截了 LibreHardwareMonitor。
- 当前电脑硬件传感器不开放。

处理方式：

1. 退出 LibreHardwareMonitor。
2. 重新双击 `install.vbs`。
3. 如果弹出权限提示，选择允许。
4. 打开 LibreHardwareMonitor 本体，确认它自己能看到 CPU 温度。

### 2. 网速和测速软件差很多

这是正常的。

小工具显示的是当前真实上传 / 下载数据量，比如网页、下载、微信、网盘正在产生的实际流量。

测速软件显示的是主动压测出来的最大带宽。两者不是同一个指标。

### 3. CPU / GPU 和任务管理器不完全一样

这是统计口径和刷新频率差异导致的。

小工具每秒刷新一次，并对 CPU / GPU 做最近 3 次采样平滑；任务管理器也有自己的统计口径，所以数值接近即可，不要求完全一致。

### 4. 换电脑后背景颜色仍然有轻微差异

Windows 11 任务栏可能有透明、云母、壁纸混合效果。小工具只能从屏幕像素采样，无法直接拿到系统内部材质颜色。

当前版本会优先采样小工具即将覆盖的任务栏区域，通常比固定点取色更接近。

### 5. 换电脑后小工具尺寸不合适

当前版本会按任务栏高度自动缩放，适配范围有限：

- 高度：`36-58`
- 宽度：`300-440`

如果某台电脑任务栏特别高、缩放比例特别特殊，可能还需要手动调整常量，或后续增加配置文件。

### 6. 开机没有自动启动

处理方式：

1. 双击 `install.vbs`。
2. 按 `Win + R`，输入：

```text
shell:startup
```

3. 检查是否存在：

```text
StatusBarWidget.lnk
LibreHardwareMonitorForStatusWidget.lnk
```

## 开发文档

继续开发前建议先读：

1. `PROJECT_CONTEXT.md`
2. `ARCHITECTURE.md`
3. `TODO.md`
4. `DEVELOPMENT_LOG.md`
5. `status_widget.py`

## 开源协议

- 本项目采用 **[GNU General Public License v3.0 (GPL-3.0)](LICENSE)** 协议开源。
- 便携发布包中随附的独立温度监控组件 [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor) 遵循其原有的 **MPL-2.0** 许可证，详见 [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md)。

