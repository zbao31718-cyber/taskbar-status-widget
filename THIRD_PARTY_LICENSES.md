# Third-Party Licenses

本项目源码基于 [GNU General Public License v3.0 (GPL-3.0)](LICENSE) 开源。

在 GitHub Releases 发布的便携版压缩包（`状态栏小工具_便携版.zip`）中，包含以下未修改的第三方开源组件，以独立进程方式运行供本工具读取本机 CPU 温度数据：

## LibreHardwareMonitor

- **项目主页**：https://github.com/LibreHardwareMonitor/LibreHardwareMonitor
- **许可证**：Mozilla Public License 2.0 (MPL-2.0)
- **许可证全文**：https://www.mozilla.org/en-US/MPL/2.0/
- **使用方式**：以独立二进制文件放置于便携包的 `tools/LibreHardwareMonitor/` 目录中，本程序仅通过本机 HTTP 接口（`http://127.0.0.1:8085/data.json`）或 WMI 命名空间读取其公开的传感器信息，未对 LibreHardwareMonitor 源码或二进制文件做任何修改。
- **源码获取**：LibreHardwareMonitor 的完整源代码可从上述官方 GitHub 仓库获取。
