# 架构说明

更新时间：2026-08-25

## 系统架构

这是一个本地 Windows 桌面小工具，不是 Web 项目，也没有服务端。

整体架构：

```text
Windows 系统能力
  ├─ Kernel32：CPU 时间
  ├─ GlobalMemoryStatusEx：内存
  ├─ IP Helper API：网卡流量
  ├─ PDH：GPU Engine
  ├─ User32/GDI32：任务栏位置、窗口控制、屏幕取色
  └─ 注册表 / 启动文件夹：开机启动

LibreHardwareMonitor
  └─ 本机 HTTP/WMI：CPU 温度

status_widget.py
  ├─ 系统指标读取
  ├─ 数据格式化
  ├─ 任务栏定位和取色
  ├─ Tkinter UI
  └─ 右键菜单 / 自启 / 退出

PyInstaller
  └─ 打包成 状态栏小工具.exe
```

## 模块关系

```text
main()
  ├─ --diagnose → diagnose()
  └─ 正常启动
      ├─ enable_dpi_awareness()
      ├─ ensure_single_instance()
      └─ StatusWidget()
          ├─ SystemStats()
          │   ├─ CpuReader
          │   ├─ TemperatureReader
          │   ├─ MemoryReader
          │   ├─ NetworkReader
          │   └─ GpuReader
          ├─ _build_ui()
          ├─ _build_popup_menu()
          ├─ reposition()
          │   ├─ get_taskbar_rect()
          │   ├─ calculate_widget_metrics()
          │   ├─ calculate_taskbar_position()
          │   └─ apply_taskbar_theme()
          └─ update_values()
```

## 数据流向

### 指标采样流

```text
REFRESH_MS = 1000 毫秒
        ↓
StatusWidget.update_values()
        ↓
SystemStats.sample()
        ↓
各 Reader 读取系统数据
        ↓
CPU / GPU 做 3 次移动平均
        ↓
格式化成百分比、温度、速度
        ↓
Tkinter Label 更新文字
```

### CPU 占用率

```text
kernel32.GetSystemTimes()
        ↓
读取 idle / kernel / user 时间
        ↓
与上一次采样做差
        ↓
(总时间 - 空闲时间) / 总时间
        ↓
显示 CPU 百分比
```

特点：

- 第一次采样没有上一次数据，因此返回 `None`。
- 后续每秒更新。
- 显示前会做 3 次平滑，减少跳动。

### 内存占用率

```text
kernel32.GlobalMemoryStatusEx()
        ↓
dwMemoryLoad
        ↓
显示内存百分比
```

### GPU 占用率

```text
PDH 查询 \GPU Engine(*)\Utilization Percentage
        ↓
按物理 GPU / Engine 聚合
        ↓
取最高 Engine 占用率
        ↓
显示 GPU 百分比
```

说明：

- 这个口径和任务管理器可能有差异。
- 某些系统没有暴露 GPU Engine 计数器时显示 `--%`。

### 网速

```text
iphlpapi.GetIfTable()
        ↓
遍历网络接口
        ↓
只保留物理以太网和 Wi-Fi
        ↓
排除 VPN / 虚拟网卡 / 过滤驱动
        ↓
读取 InOctets / OutOctets
        ↓
与上次采样做差 / 时间差
        ↓
显示上传 / 下载速度
```

说明：

- 这是当前真实上下行流量，不是测速带宽。
- 单位显示仍是 `B/s`、`KB/s`、`MB/s`、`GB/s`。

### CPU 温度

```text
启动温度监控.vbs
        ↓
LibreHardwareMonitor.exe
        ↓
127.0.0.1:8085/data.json
        ↓
TemperatureReader._read_libre_hardware_monitor_json()
        ↓
筛选 CPU 温度传感器
        ↓
显示温度
```

如果 HTTP 失败：

```text
TemperatureReader._read_libre_hardware_monitor_wmi()
        ↓
PowerShell Get-CimInstance root/LibreHardwareMonitor Sensor
        ↓
筛选 CPU 温度传感器
```

## 前后端关系

本项目没有传统前端 / 后端。

可以理解为：

- “前端”：Tkinter 窗口和右键菜单。
- “后端”：同一个 Python 进程里的系统指标读取逻辑。
- “外部本地服务”：LibreHardwareMonitor 的本机 HTTP/WMI 数据源。

所有逻辑都在用户电脑本地运行，不上传数据。

## 核心业务流程

### 正常启动流程

```text
用户双击 exe 或 VBS
        ↓
main()
        ↓
设置 DPI 感知
        ↓
创建互斥锁，防止重复启动
        ↓
创建 StatusWidget
        ↓
隐藏窗口
        ↓
计算任务栏位置和窗口尺寸
        ↓
采样任务栏背景色
        ↓
显示窗口
        ↓
每秒刷新数据
```

### 新电脑安装流程

```text
用户解压便携包
        ↓
双击 install.vbs
        ↓
创建小工具启动快捷方式
        ↓
创建 LibreHardwareMonitor 启动快捷方式
        ↓
启动 LibreHardwareMonitor
        ↓
启动状态栏小工具
        ↓
下次登录自动启动
```

### 右键菜单流程

```text
用户右键小工具
        ↓
show_menu()
        ↓
显示菜单
        ├─ 勾选/取消“开机自启” → 写入/删除 HKCU Run
        └─ 点击“退出” → 隐藏窗口、重绘任务栏、销毁 Tkinter
```

### 退出流程

```text
request_close()
        ↓
hide_popup(move_offscreen=True)
        ↓
close()
        ↓
把窗口移到屏幕外
        ↓
隐藏窗口
        ↓
多次 redraw_taskbar()
        ↓
关闭 GPU PDH 查询
        ↓
销毁 Tkinter
```

这个流程是为了解决退出后任务栏原位置短暂留白的问题。

## 配置和依赖关系

### 主程序硬编码配置

位于 `status_widget.py` 顶部：

| 配置 | 当前值 | 影响 |
| --- | --- | --- |
| `REFRESH_MS` | `1000` | UI 指标刷新间隔 |
| `KEEP_VISIBLE_MS` | `80` | 任务栏可见性保持频率 |
| `SMOOTH_SAMPLE_COUNT` | `3` | CPU/GPU 平滑样本数 |
| `TEMP_REFRESH_SECONDS` | `5` | 温度正常读取间隔 |
| `TEMP_MISSING_RETRY_SECONDS` | `15` | 温度缺失时重试间隔 |
| `TEMP_STALE_SECONDS` | `30` | 温度数据过期时间 |
| `LHM_JSON_URL` | `http://127.0.0.1:8085/data.json` | LHM 温度 HTTP 接口 |
| `WINDOW_WIDTH` | `320` | 基准窗口宽度 |
| `WINDOW_HEIGHT` | `42` | 基准窗口高度 |
| `MIN_WINDOW_WIDTH` | `300` | 自动缩放最小宽度 |
| `MAX_WINDOW_WIDTH` | `440` | 自动缩放最大宽度 |
| `MIN_WINDOW_HEIGHT` | `36` | 自动缩放最小高度 |
| `MAX_WINDOW_HEIGHT` | `58` | 自动缩放最大高度 |

### LibreHardwareMonitor 配置

`启动温度监控.vbs` 会重写：

```text
tools\LibreHardwareMonitor\LibreHardwareMonitor.config
```

关键配置：

- `startMinMenuItem=true`
- `minTrayMenuItem=true`
- `minCloseMenuItem=true`
- `gadgetMenuItem=false`
- `plotMenuItem=false`
- `logSensorsMenuItem=false`
- `runWebServerMenuItem=true`
- `listenerPort=8085`
- `authenticationEnabled=false`
- `cpuMenuItem=true`
- `mainboardMenuItem=true`
- 其他非必要硬件项大多关闭

## 数据库结构

没有数据库。

没有 SQLite、MySQL、PostgreSQL，也没有数据库迁移脚本。

## API 接口

没有远程 API。

唯一接口是本机接口：

```text
GET http://127.0.0.1:8085/data.json
```

来源：LibreHardwareMonitor。

用途：读取 CPU 温度。

认证：当前配置关闭认证，仅本机使用。

## 安全和权限

- 小工具读取的是本机系统状态，不上传数据。
- 开机自启写入当前用户启动项，不需要管理员权限。
- LibreHardwareMonitor 首次读取部分硬件传感器时，系统或安全软件可能提示权限或驱动相关确认。
- 便携包包含第三方 exe 和 DLL，迁移时可能被杀毒软件拦截，需要用户手动放行。

## 当前架构限制

- 单文件主程序，继续扩展会增加维护成本。
- 主要适配底部主任务栏；侧边任务栏、副任务栏、多显示器未完整验证。
- 透明任务栏取色只能接近视觉颜色，不能等同 Windows 内部材质渲染。
- 温度依赖第三方工具，无法保证所有硬件都能读到。
- 没有自动测试，回归主要靠人工验证。

