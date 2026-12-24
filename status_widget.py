# -*- coding: utf-8 -*-
"""Small Windows taskbar-edge system monitor widget."""

from __future__ import annotations

import ctypes
import json
import math
import os
import re
import subprocess
import sys
import threading
import time
import tkinter as tk
import winreg
from collections import deque
from ctypes import wintypes
from urllib import request as urlrequest


APP_TITLE = "状态栏小工具"
APP_VERSION = "0.2.0"
STARTUP_ENTRY_NAME = "StatusBarWidget"
TRANSPARENT_BACKGROUND = True
LIGHT_TRANSPARENT_KEY = "#f2f3f5"
DARK_TRANSPARENT_KEY = "#1f2328"
REFRESH_MS = 1000
KEEP_VISIBLE_MS = 80
THEME_REFRESH_TICKS = 3
SMOOTH_SAMPLE_COUNT = 3
TEMP_REFRESH_SECONDS = 5
TEMP_STARTUP_RETRY_SECONDS = 3
TEMP_STARTUP_GRACE_SECONDS = 25
TEMP_MISSING_RETRY_SECONDS = 15
TEMP_STALE_SECONDS = 30
LHM_JSON_URL = "http://127.0.0.1:8085/data.json"
LHM_PROCESS_NAME = "LibreHardwareMonitor.exe"
LHM_AUTOSTART_DELAY_MS = 2500
WINDOW_WIDTH = 320
WINDOW_HEIGHT = 42
MIN_WINDOW_WIDTH = 300
MAX_WINDOW_WIDTH = 440
MIN_WINDOW_HEIGHT = 36
MAX_WINDOW_HEIGHT = 58
WINDOW_MARGIN_X = 10
WINDOW_MARGIN_Y = 3
TRAY_GAP = 8

GWL_STYLE = -16
GWL_EXSTYLE = -20
WS_CHILD = 0x40000000
WS_POPUP = 0x80000000
WS_VISIBLE = 0x10000000
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_APPWINDOW = 0x00040000
HWND_TOP = 0
HWND_TOPMOST = -1
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010
SWP_SHOWWINDOW = 0x0040
SW_HIDE = 0
SW_SHOWNOACTIVATE = 4
SW_SHOWMINNOACTIVE = 7
SW_RESTORE = 9
RDW_INVALIDATE = 0x0001
RDW_ERASE = 0x0004
RDW_ALLCHILDREN = 0x0080
RDW_UPDATENOW = 0x0100
RDW_FRAME = 0x0400
VK_LBUTTON = 0x01
VK_RBUTTON = 0x02
VK_MBUTTON = 0x04
TH32CS_SNAPPROCESS = 0x00000002
DESKTOP_READOBJECTS = 0x0001
UOI_NAME = 2
INVALID_HANDLE_VALUE = wintypes.HANDLE(-1).value


kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
user32 = ctypes.WinDLL("user32", use_last_error=True)
iphlpapi = ctypes.WinDLL("iphlpapi", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
shell32 = ctypes.WinDLL("shell32", use_last_error=True)
NO_PROXY_OPENER = urlrequest.build_opener(urlrequest.ProxyHandler({}))


class POINT(ctypes.Structure):
    _fields_ = [
        ("x", wintypes.LONG),
        ("y", wintypes.LONG),
    ]


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.c_void_p),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", wintypes.LONG),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * 260),
    ]


kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
kernel32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.Process32FirstW.restype = wintypes.BOOL
kernel32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.Process32NextW.restype = wintypes.BOOL
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.CloseHandle.restype = wintypes.BOOL

shell32.ShellExecuteW.argtypes = [
    wintypes.HWND,
    wintypes.LPCWSTR,
    wintypes.LPCWSTR,
    wintypes.LPCWSTR,
    wintypes.LPCWSTR,
    ctypes.c_int,
]
shell32.ShellExecuteW.restype = ctypes.c_void_p

user32.OpenInputDesktop.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
user32.OpenInputDesktop.restype = wintypes.HANDLE
user32.CloseDesktop.argtypes = [wintypes.HANDLE]
user32.CloseDesktop.restype = wintypes.BOOL
user32.GetUserObjectInformationW.argtypes = [
    wintypes.HANDLE,
    ctypes.c_int,
    wintypes.LPVOID,
    wintypes.DWORD,
    ctypes.POINTER(wintypes.DWORD),
]
user32.GetUserObjectInformationW.restype = wintypes.BOOL


user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
user32.FindWindowW.restype = wintypes.HWND
user32.FindWindowExW.argtypes = [
    wintypes.HWND,
    wintypes.HWND,
    wintypes.LPCWSTR,
    wintypes.LPCWSTR,
]
user32.FindWindowExW.restype = wintypes.HWND
user32.SetParent.argtypes = [wintypes.HWND, wintypes.HWND]
user32.SetParent.restype = wintypes.HWND
user32.SetWindowPos.argtypes = [
    wintypes.HWND,
    wintypes.HWND,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_uint,
]
user32.SetWindowPos.restype = wintypes.BOOL
user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.IsWindowVisible.restype = wintypes.BOOL
user32.IsIconic.argtypes = [wintypes.HWND]
user32.IsIconic.restype = wintypes.BOOL
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.ShowWindow.restype = wintypes.BOOL
user32.GetCursorPos.argtypes = [ctypes.POINTER(POINT)]
user32.GetCursorPos.restype = wintypes.BOOL
user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
user32.GetAsyncKeyState.restype = ctypes.c_short


def enable_dpi_awareness() -> None:
    try:
        shcore = ctypes.WinDLL("shcore", use_last_error=True)
        shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            user32.SetProcessDPIAware()
        except Exception:
            pass


_mutex_handle = None


def ensure_single_instance() -> bool:
    global _mutex_handle
    name = "Local\\StatusBarWidgetByCodex"
    _mutex_handle = kernel32.CreateMutexW(None, False, name)
    return ctypes.get_last_error() != 183


def get_app_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def get_startup_shortcut_path() -> str:
    appdata = os.environ.get("APPDATA", "")
    if not appdata:
        return ""
    return os.path.join(
        appdata,
        "Microsoft",
        "Windows",
        "Start Menu",
        "Programs",
        "Startup",
        f"{STARTUP_ENTRY_NAME}.lnk",
    )


def get_startup_command() -> str:
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'

    script_dir = get_app_dir()
    launcher = os.path.join(script_dir, "启动任务栏小工具.vbs")
    if os.path.exists(launcher):
        return f'wscript.exe "{launcher}"'
    return f'"{sys.executable}" "{os.path.abspath(__file__)}"'


def open_run_key(access: int):
    return winreg.OpenKey(
        winreg.HKEY_CURRENT_USER,
        r"Software\Microsoft\Windows\CurrentVersion\Run",
        0,
        access,
    )


def is_startup_enabled() -> bool:
    shortcut_path = get_startup_shortcut_path()
    if shortcut_path and os.path.exists(shortcut_path):
        return True
    try:
        with open_run_key(winreg.KEY_READ) as key:
            winreg.QueryValueEx(key, STARTUP_ENTRY_NAME)
        return True
    except FileNotFoundError:
        return False
    except OSError:
        return False


def set_startup_enabled(enabled: bool) -> bool:
    shortcut_path = get_startup_shortcut_path()
    try:
        with open_run_key(winreg.KEY_SET_VALUE) as key:
            if enabled:
                winreg.SetValueEx(
                    key,
                    STARTUP_ENTRY_NAME,
                    0,
                    winreg.REG_SZ,
                    get_startup_command(),
                )
            else:
                try:
                    winreg.DeleteValue(key, STARTUP_ENTRY_NAME)
                except FileNotFoundError:
                    pass
        if shortcut_path and os.path.exists(shortcut_path):
            try:
                os.remove(shortcut_path)
            except OSError:
                pass
        return True
    except OSError:
        return False


def is_system_taskbar_light() -> bool | None:
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
            0,
            winreg.KEY_READ,
        ) as key:
            value, _ = winreg.QueryValueEx(key, "SystemUsesLightTheme")
        return bool(value)
    except OSError:
        return None


def is_workstation_locked() -> bool:
    desktop = user32.OpenInputDesktop(0, False, DESKTOP_READOBJECTS)
    if not desktop:
        return True
    try:
        buffer = ctypes.create_unicode_buffer(256)
        needed = wintypes.DWORD(0)
        ok = user32.GetUserObjectInformationW(
            desktop,
            UOI_NAME,
            buffer,
            ctypes.sizeof(buffer),
            ctypes.byref(needed),
        )
        if not ok:
            return False
        return buffer.value.strip().lower() != "default"
    finally:
        user32.CloseDesktop(desktop)


def is_process_running(process_name: str) -> bool:
    target = process_name.lower()
    snapshot = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if not snapshot or snapshot == INVALID_HANDLE_VALUE:
        return False
    try:
        entry = PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        if not kernel32.Process32FirstW(snapshot, ctypes.byref(entry)):
            return False
        while True:
            if entry.szExeFile.lower() == target:
                return True
            if not kernel32.Process32NextW(snapshot, ctypes.byref(entry)):
                return False
    finally:
        kernel32.CloseHandle(snapshot)


def is_lhm_http_ready(timeout: float = 0.6) -> bool:
    try:
        with NO_PROXY_OPENER.open(LHM_JSON_URL, timeout=timeout) as response:
            return getattr(response, "status", 200) == 200
    except Exception:
        return False


def write_lhm_config(lhm_dir: str) -> None:
    config_path = os.path.join(lhm_dir, "LibreHardwareMonitor.config")
    content = """<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <appSettings>
    <add key="startMinMenuItem" value="true" />
    <add key="minTrayMenuItem" value="true" />
    <add key="minCloseMenuItem" value="true" />
    <add key="gadgetMenuItem" value="false" />
    <add key="plotMenuItem" value="false" />
    <add key="logSensorsMenuItem" value="false" />
    <add key="runWebServerMenuItem" value="true" />
    <add key="listenerIp" value="?" />
    <add key="listenerPort" value="8085" />
    <add key="authenticationEnabled" value="false" />
    <add key="authenticationUserName" value="" />
    <add key="authenticationPassword" value="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855" />
    <add key="updateIntervalMenuItem" value="4" />
    <add key="loggingInterval" value="2" />
    <add key="mainboardMenuItem" value="true" />
    <add key="cpuMenuItem" value="true" />
    <add key="ramMenuItem" value="false" />
    <add key="gpuMenuItem" value="false" />
    <add key="powerMonitorMenuItem" value="false" />
    <add key="fanControllerMenuItem" value="false" />
    <add key="hddMenuItem" value="false" />
    <add key="nicMenuItem" value="false" />
    <add key="psuMenuItem" value="false" />
    <add key="batteryMenuItem" value="false" />
  </appSettings>
</configuration>
"""
    try:
        with open(config_path, "w", encoding="utf-8") as handle:
            handle.write(content)
    except OSError:
        pass


def ensure_temperature_monitor_running() -> bool:
    if is_lhm_http_ready(timeout=0.6):
        return False
    if is_process_running(LHM_PROCESS_NAME):
        return False

    lhm_dir = os.path.join(get_app_dir(), "tools", "LibreHardwareMonitor")
    lhm_path = os.path.join(lhm_dir, LHM_PROCESS_NAME)
    if not os.path.isfile(lhm_path):
        return False

    write_lhm_config(lhm_dir)
    try:
        result = shell32.ShellExecuteW(
            None,
            "runas",
            lhm_path,
            None,
            lhm_dir,
            SW_SHOWMINNOACTIVE,
        )
        return int(result or 0) > 32
    except Exception:
        return False


class FILETIME(ctypes.Structure):
    _fields_ = [
        ("dwLowDateTime", wintypes.DWORD),
        ("dwHighDateTime", wintypes.DWORD),
    ]


def filetime_to_int(value: FILETIME) -> int:
    return (value.dwHighDateTime << 32) | value.dwLowDateTime


class CpuReader:
    def __init__(self) -> None:
        self.last_idle: int | None = None
        self.last_kernel: int | None = None
        self.last_user: int | None = None
        self.sample()

    def sample(self) -> float | None:
        idle = FILETIME()
        kernel = FILETIME()
        user = FILETIME()
        if not kernel32.GetSystemTimes(
            ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)
        ):
            return None

        idle_ticks = filetime_to_int(idle)
        kernel_ticks = filetime_to_int(kernel)
        user_ticks = filetime_to_int(user)

        if self.last_idle is None:
            self.last_idle = idle_ticks
            self.last_kernel = kernel_ticks
            self.last_user = user_ticks
            return None

        idle_delta = idle_ticks - self.last_idle
        kernel_delta = kernel_ticks - (self.last_kernel or 0)
        user_delta = user_ticks - (self.last_user or 0)
        total_delta = kernel_delta + user_delta

        self.last_idle = idle_ticks
        self.last_kernel = kernel_ticks
        self.last_user = user_ticks

        if total_delta <= 0:
            return None

        busy = max(0, total_delta - idle_delta)
        return clamp_percent((busy / total_delta) * 100.0)


class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", wintypes.DWORD),
        ("dwMemoryLoad", wintypes.DWORD),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


class MemoryReader:
    def sample(self) -> float | None:
        memory = MEMORYSTATUSEX()
        memory.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        if not kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)):
            return None
        return clamp_percent(float(memory.dwMemoryLoad))


class TemperatureReader:
    def __init__(self) -> None:
        self.last_value: float | None = None
        self.last_success = 0.0
        self.last_query = -TEMP_MISSING_RETRY_SECONDS
        self.fast_retry_until = time.monotonic() + TEMP_STARTUP_GRACE_SECONDS

    def trigger_fast_retry(self, duration: float = TEMP_STARTUP_GRACE_SECONDS) -> None:
        now = time.monotonic()
        self.fast_retry_until = max(self.fast_retry_until, now + duration)
        self.last_query = -TEMP_MISSING_RETRY_SECONDS

    def sample(self) -> float | None:
        now = time.monotonic()
        if self.last_value is not None and now - self.last_success <= TEMP_STALE_SECONDS:
            retry_seconds = TEMP_REFRESH_SECONDS
        elif now < self.fast_retry_until:
            retry_seconds = TEMP_STARTUP_RETRY_SECONDS
        else:
            retry_seconds = TEMP_MISSING_RETRY_SECONDS

        if now - self.last_query >= retry_seconds:
            self.last_query = now
            value = self._read_libre_hardware_monitor()
            if value is not None:
                self.last_value = value
                self.last_success = now

        if self.last_value is None:
            return None
        if now - self.last_success > TEMP_STALE_SECONDS:
            return None
        return self.last_value

    def _read_libre_hardware_monitor(self) -> float | None:
        value = self._read_libre_hardware_monitor_json()
        if value is not None:
            return value
        if not is_process_running(LHM_PROCESS_NAME):
            return None
        return self._read_libre_hardware_monitor_wmi()

    def _read_libre_hardware_monitor_json(self) -> float | None:
        try:
            with NO_PROXY_OPENER.open(LHM_JSON_URL, timeout=1.2) as response:
                payload = json.loads(response.read().decode("utf-8", errors="replace"))
        except Exception:
            return None

        candidates: list[tuple[int, float]] = []
        for node in self._walk_lhm_nodes(payload):
            sensor_type = str(node.get("Type") or node.get("SensorType") or "")
            if sensor_type.lower() != "temperature":
                continue

            text = str(node.get("Text") or node.get("Name") or "")
            sensor_id = str(node.get("SensorId") or node.get("Identifier") or "")
            haystack = f"{sensor_id} {text}".lower()
            if not (
                "cpu" in haystack
                or "package" in haystack
                or "tctl" in haystack
                or "tdie" in haystack
                or "core" in haystack
            ):
                continue
            if any(word in haystack for word in ("gpu", "ssd", "hdd", "nvme", "drive")):
                continue

            value = self._parse_lhm_temperature(node.get("Value") or node.get("value"))
            if value is None:
                continue

            score = 0
            if any(word in haystack for word in ("package", "tctl", "tdie")):
                score += 40
            if "cpu" in haystack:
                score += 20
            if "core" in haystack:
                score += 10
            candidates.append((score, value))

        if not candidates:
            return None
        candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
        return candidates[0][1]

    def _walk_lhm_nodes(self, node: object):
        if isinstance(node, dict):
            yield node
            children = node.get("Children")
            if isinstance(children, list):
                for child in children:
                    yield from self._walk_lhm_nodes(child)
        elif isinstance(node, list):
            for child in node:
                yield from self._walk_lhm_nodes(child)

    def _parse_lhm_temperature(self, value: object) -> float | None:
        if isinstance(value, (int, float)):
            temperature = float(value)
        else:
            match = re.search(r"-?\d+(?:[.,]\d+)?", str(value or ""))
            if not match:
                return None
            temperature = float(match.group(0).replace(",", "."))
        if not math.isfinite(temperature) or temperature <= 0 or temperature > 130:
            return None
        return temperature

    def _read_libre_hardware_monitor_wmi(self) -> float | None:
        command = r"""
$ErrorActionPreference = 'SilentlyContinue'
$sensors = Get-CimInstance -Namespace root/LibreHardwareMonitor -ClassName Sensor
if (-not $sensors) { exit 0 }
$cpuTemps = $sensors | Where-Object {
  $_.SensorType -eq 'Temperature' -and
  (
    $_.Identifier -match '/(amd|intel)cpu/' -or
    $_.Name -match 'CPU|Core|Package|Tctl|Tdie'
  )
}
if (-not $cpuTemps) { exit 0 }
$preferred = $cpuTemps | Where-Object { $_.Name -match 'Package|Tctl|Tdie|CPU' } | Sort-Object Value -Descending | Select-Object -First 1
if (-not $preferred) {
  $preferred = $cpuTemps | Sort-Object Value -Descending | Select-Object -First 1
}
if ($preferred -and $preferred.Value -ne $null) {
  [Console]::Out.Write([Math]::Round([double]$preferred.Value, 1))
}
"""
        try:
            result = subprocess.run(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-Command",
                    command,
                ],
                capture_output=True,
                text=True,
                timeout=2,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except Exception:
            return None

        text = (result.stdout or "").strip()
        if not text:
            return None
        try:
            value = float(text.replace(",", "."))
        except ValueError:
            return None
        if not math.isfinite(value) or value <= 0 or value > 130:
            return None
        return value


MAX_INTERFACE_NAME_LEN = 256
MAXLEN_PHYSADDR = 8
MAXLEN_IFDESCR = 256
IF_TYPE_ETHERNET_CSMACD = 6
IF_TYPE_IEEE80211 = 71
IF_TYPE_SOFTWARE_LOOPBACK = 24
MIB_IF_OPER_STATUS_OPERATIONAL = 5
ERROR_INSUFFICIENT_BUFFER = 122

PHYSICAL_IF_TYPES = {IF_TYPE_ETHERNET_CSMACD, IF_TYPE_IEEE80211}
VIRTUAL_INTERFACE_KEYWORDS = (
    "virtual",
    "vpn",
    "tap",
    "tun",
    "tunnel",
    "teredo",
    "6to4",
    "ip-https",
    "wan miniport",
    "bluetooth",
    "loopback",
    "hyper-v",
    "vmware",
    "virtualbox",
    "wintun",
    "wireguard",
    "tailscale",
    "zerotier",
    "xray",
)
FILTER_INTERFACE_KEYWORDS = (
    "wfp",
    "qos packet scheduler",
    "lightweight filter",
    "native wifi filter",
    "virtual wifi filter",
    "mac layer",
    "filter driver",
)


class MIB_IFROW(ctypes.Structure):
    _fields_ = [
        ("wszName", wintypes.WCHAR * MAX_INTERFACE_NAME_LEN),
        ("dwIndex", wintypes.DWORD),
        ("dwType", wintypes.DWORD),
        ("dwMtu", wintypes.DWORD),
        ("dwSpeed", wintypes.DWORD),
        ("dwPhysAddrLen", wintypes.DWORD),
        ("bPhysAddr", ctypes.c_ubyte * MAXLEN_PHYSADDR),
        ("dwAdminStatus", wintypes.DWORD),
        ("dwOperStatus", wintypes.DWORD),
        ("dwLastChange", wintypes.DWORD),
        ("dwInOctets", wintypes.DWORD),
        ("dwInUcastPkts", wintypes.DWORD),
        ("dwInNUcastPkts", wintypes.DWORD),
        ("dwInDiscards", wintypes.DWORD),
        ("dwInErrors", wintypes.DWORD),
        ("dwInUnknownProtos", wintypes.DWORD),
        ("dwOutOctets", wintypes.DWORD),
        ("dwOutUcastPkts", wintypes.DWORD),
        ("dwOutNUcastPkts", wintypes.DWORD),
        ("dwOutDiscards", wintypes.DWORD),
        ("dwOutErrors", wintypes.DWORD),
        ("dwOutQLen", wintypes.DWORD),
        ("dwDescrLen", wintypes.DWORD),
        ("bDescr", ctypes.c_ubyte * MAXLEN_IFDESCR),
    ]


iphlpapi.GetIfTable.argtypes = [wintypes.LPVOID, ctypes.POINTER(wintypes.ULONG), wintypes.BOOL]
iphlpapi.GetIfTable.restype = wintypes.DWORD


def interface_description(row: MIB_IFROW) -> str:
    raw = bytes(row.bDescr[: row.dwDescrLen])
    return raw.rstrip(b"\x00").decode("mbcs", errors="replace")


def is_counted_physical_interface(row: MIB_IFROW) -> bool:
    if row.dwOperStatus != MIB_IF_OPER_STATUS_OPERATIONAL:
        return False
    if row.dwType not in PHYSICAL_IF_TYPES:
        return False
    if row.dwSpeed <= 0:
        return False
    if row.dwPhysAddrLen < 6:
        return False

    desc = interface_description(row).lower()
    if any(keyword in desc for keyword in VIRTUAL_INTERFACE_KEYWORDS):
        return False
    if any(keyword in desc for keyword in FILTER_INTERFACE_KEYWORDS):
        return False
    return True


class NetworkReader:
    def __init__(self) -> None:
        self.last_rx: int | None = None
        self.last_tx: int | None = None
        self.last_time: float | None = None
        self._prime()

    def _prime(self) -> None:
        totals = self._read_totals()
        if totals is None:
            return
        self.last_rx, self.last_tx = totals
        self.last_time = time.perf_counter()

    def sample(self) -> tuple[float | None, float | None]:
        totals = self._read_totals()
        now = time.perf_counter()
        if totals is None:
            return None, None

        rx, tx = totals
        if self.last_rx is None or self.last_tx is None or self.last_time is None:
            self.last_rx = rx
            self.last_tx = tx
            self.last_time = now
            return None, None

        elapsed = max(0.001, now - self.last_time)
        down = counter_delta_32(rx, self.last_rx) / elapsed
        up = counter_delta_32(tx, self.last_tx) / elapsed

        self.last_rx = rx
        self.last_tx = tx
        self.last_time = now

        if down > 100 * 1024 * 1024 * 1024:
            down = 0.0
        if up > 100 * 1024 * 1024 * 1024:
            up = 0.0
        return down, up

    def _read_totals(self) -> tuple[int, int] | None:
        size = wintypes.ULONG(0)
        status = iphlpapi.GetIfTable(None, ctypes.byref(size), False)
        if status != ERROR_INSUFFICIENT_BUFFER or size.value == 0:
            return None

        buffer = ctypes.create_string_buffer(size.value)
        status = iphlpapi.GetIfTable(buffer, ctypes.byref(size), False)
        if status != 0:
            return None

        count = ctypes.cast(buffer, ctypes.POINTER(wintypes.DWORD)).contents.value
        offset = ctypes.sizeof(wintypes.DWORD)
        row_size = ctypes.sizeof(MIB_IFROW)
        rx_total = 0
        tx_total = 0

        for index in range(count):
            row = MIB_IFROW.from_buffer_copy(buffer, offset + index * row_size)
            if not is_counted_physical_interface(row):
                continue
            rx_total = (rx_total + int(row.dwInOctets)) & 0xFFFFFFFF
            tx_total = (tx_total + int(row.dwOutOctets)) & 0xFFFFFFFF

        return rx_total, tx_total


PDH_FMT_DOUBLE = 0x00000200
PDH_MORE_DATA = 0x800007D2
PDH_INVALID_DATA = 0xC0000BC6
GPU_COUNTER_PATH = r"\GPU Engine(*)\Utilization Percentage"
ENGINE_RE = re.compile(r"phys_(\d+)_eng_(\d+)_engtype_([^\\)]+)", re.IGNORECASE)


def pdh_status(value: int) -> int:
    return value & 0xFFFFFFFF


class PDH_FMT_COUNTERVALUE_UNION(ctypes.Union):
    _fields_ = [
        ("longValue", wintypes.LONG),
        ("doubleValue", ctypes.c_double),
        ("largeValue", ctypes.c_longlong),
        ("AnsiStringValue", wintypes.LPSTR),
        ("WideStringValue", wintypes.LPWSTR),
    ]


class PDH_FMT_COUNTERVALUE(ctypes.Structure):
    _fields_ = [
        ("CStatus", wintypes.DWORD),
        ("value", PDH_FMT_COUNTERVALUE_UNION),
    ]


class PDH_FMT_COUNTERVALUE_ITEM_W(ctypes.Structure):
    _fields_ = [
        ("szName", wintypes.LPWSTR),
        ("FmtValue", PDH_FMT_COUNTERVALUE),
    ]


class GpuReader:
    def __init__(self) -> None:
        self.available = False
        self.query = wintypes.HANDLE()
        self.counter = wintypes.HANDLE()
        try:
            self.pdh = ctypes.WinDLL("pdh.dll", use_last_error=True)
            self._configure_functions()
            self._open()
        except Exception:
            self.available = False

    def _configure_functions(self) -> None:
        self.pdh.PdhOpenQueryW.argtypes = [
            wintypes.LPCWSTR,
            ctypes.c_void_p,
            ctypes.POINTER(wintypes.HANDLE),
        ]
        self.pdh.PdhOpenQueryW.restype = wintypes.LONG
        self.pdh.PdhCollectQueryData.argtypes = [wintypes.HANDLE]
        self.pdh.PdhCollectQueryData.restype = wintypes.LONG
        self.pdh.PdhCloseQuery.argtypes = [wintypes.HANDLE]
        self.pdh.PdhCloseQuery.restype = wintypes.LONG
        self.pdh.PdhGetFormattedCounterArrayW.argtypes = [
            wintypes.HANDLE,
            wintypes.DWORD,
            ctypes.POINTER(wintypes.DWORD),
            ctypes.POINTER(wintypes.DWORD),
            wintypes.LPVOID,
        ]
        self.pdh.PdhGetFormattedCounterArrayW.restype = wintypes.LONG

        add_counter = getattr(self.pdh, "PdhAddEnglishCounterW", None)
        if add_counter is None:
            add_counter = self.pdh.PdhAddCounterW
        add_counter.argtypes = [
            wintypes.HANDLE,
            wintypes.LPCWSTR,
            ctypes.c_void_p,
            ctypes.POINTER(wintypes.HANDLE),
        ]
        add_counter.restype = wintypes.LONG
        self.add_counter = add_counter

    def _open(self) -> None:
        if self.pdh.PdhOpenQueryW(None, None, ctypes.byref(self.query)) != 0:
            return
        if self.add_counter(self.query, GPU_COUNTER_PATH, None, ctypes.byref(self.counter)) != 0:
            self.close()
            return
        self.pdh.PdhCollectQueryData(self.query)
        self.available = True

    def sample(self) -> float | None:
        if not self.available:
            return None
        status = self.pdh.PdhCollectQueryData(self.query)
        if pdh_status(status) not in (0, PDH_INVALID_DATA):
            return None

        buffer_size = wintypes.DWORD(0)
        item_count = wintypes.DWORD(0)
        status = self.pdh.PdhGetFormattedCounterArrayW(
            self.counter,
            PDH_FMT_DOUBLE,
            ctypes.byref(buffer_size),
            ctypes.byref(item_count),
            None,
        )
        if pdh_status(status) != PDH_MORE_DATA or buffer_size.value == 0 or item_count.value == 0:
            return None

        buffer = ctypes.create_string_buffer(buffer_size.value)
        status = self.pdh.PdhGetFormattedCounterArrayW(
            self.counter,
            PDH_FMT_DOUBLE,
            ctypes.byref(buffer_size),
            ctypes.byref(item_count),
            ctypes.cast(buffer, wintypes.LPVOID),
        )
        if pdh_status(status) != 0:
            return None

        items = ctypes.cast(buffer, ctypes.POINTER(PDH_FMT_COUNTERVALUE_ITEM_W))
        engine_totals: dict[tuple[str, str, str], float] = {}
        fallback_total = 0.0

        for index in range(item_count.value):
            item = items[index]
            if item.FmtValue.CStatus != 0:
                continue
            value = item.FmtValue.value.doubleValue
            if not math.isfinite(value) or value < 0:
                continue

            name = item.szName or ""
            match = ENGINE_RE.search(name)
            if match:
                key = (
                    match.group(1),
                    match.group(2),
                    match.group(3).strip().lower(),
                )
                engine_totals[key] = engine_totals.get(key, 0.0) + value
            else:
                fallback_total += value

        if engine_totals:
            return clamp_percent(max(engine_totals.values()))
        return clamp_percent(fallback_total) if fallback_total > 0 else 0.0

    def close(self) -> None:
        if self.query:
            try:
                self.pdh.PdhCloseQuery(self.query)
            except Exception:
                pass
        self.available = False


class SystemStats:
    def __init__(self) -> None:
        self.cpu = CpuReader()
        self.temperature = TemperatureReader()
        self.memory = MemoryReader()
        self.network = NetworkReader()
        self.gpu = GpuReader()

    def sample(self) -> dict[str, float | None]:
        down, up = self.network.sample()
        return {
            "cpu": self.cpu.sample(),
            "temperature": self.temperature.sample(),
            "memory": self.memory.sample(),
            "gpu": self.gpu.sample(),
            "down": down,
            "up": up,
        }

    def close(self) -> None:
        self.gpu.close()


def counter_delta_32(current: int, previous: int) -> int:
    if current >= previous:
        return current - previous
    return current + (1 << 32) - previous


def clamp_percent(value: float) -> float:
    return max(0.0, min(100.0, value))


def format_percent(value: float | None) -> str:
    if value is None:
        return "--%"
    return f"{round(value):3.0f}%"


def format_temperature(value: float | None) -> str:
    if value is None:
        return "--°C"
    return f"{round(value):3.0f}°C"


def moving_average(samples: deque[float], value: float | None) -> float | None:
    if value is not None:
        samples.append(value)
    if not samples:
        return None
    return sum(samples) / len(samples)


def format_speed(bytes_per_second: float | None) -> str:
    if bytes_per_second is None:
        return "--/s"
    units = ["B/s", "KB/s", "MB/s", "GB/s"]
    value = max(0.0, bytes_per_second)
    unit_index = 0
    while value >= 1024 and unit_index < len(units) - 1:
        value /= 1024.0
        unit_index += 1
    if unit_index == 0:
        return f"{value:.0f} {units[unit_index]}"
    if value < 10:
        return f"{value:.1f} {units[unit_index]}"
    return f"{value:.0f} {units[unit_index]}"


class RECT(ctypes.Structure):
    _fields_ = [
        ("left", wintypes.LONG),
        ("top", wintypes.LONG),
        ("right", wintypes.LONG),
        ("bottom", wintypes.LONG),
    ]


user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(RECT)]
user32.GetWindowRect.restype = wintypes.BOOL
user32.GetDC.argtypes = [wintypes.HWND]
user32.GetDC.restype = wintypes.HDC
user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
user32.ReleaseDC.restype = ctypes.c_int
user32.InvalidateRect.argtypes = [wintypes.HWND, ctypes.POINTER(RECT), wintypes.BOOL]
user32.InvalidateRect.restype = wintypes.BOOL
user32.RedrawWindow.argtypes = [wintypes.HWND, ctypes.POINTER(RECT), wintypes.HANDLE, ctypes.c_uint]
user32.RedrawWindow.restype = wintypes.BOOL
gdi32.GetPixel.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
gdi32.GetPixel.restype = wintypes.DWORD


def rect_width(rect: RECT) -> int:
    return int(rect.right - rect.left)


def rect_height(rect: RECT) -> int:
    return int(rect.bottom - rect.top)


def get_window_rect(hwnd: int) -> RECT | None:
    if not hwnd:
        return None
    rect = RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
        return None
    if rect.right <= rect.left or rect.bottom <= rect.top:
        return None
    return rect


def get_taskbar_rect() -> RECT | None:
    return get_window_rect(user32.FindWindowW("Shell_TrayWnd", None))


def get_taskbar_host_window() -> int:
    taskbar = user32.FindWindowW("Shell_TrayWnd", None)
    if not taskbar:
        return 0

    host = user32.FindWindowExW(
        taskbar,
        None,
        "Windows.UI.Composition.DesktopWindowContentBridge",
        None,
    )
    taskbar_rect = get_window_rect(taskbar)
    host_rect = get_window_rect(host)

    if (
        host
        and user32.IsWindowVisible(host)
        and taskbar_rect is not None
        and host_rect is not None
        and rect_width(host_rect) >= rect_width(taskbar_rect) // 2
        and rect_height(host_rect) >= rect_height(taskbar_rect) // 2
    ):
        return host

    return taskbar


def get_tray_rect() -> RECT | None:
    taskbar = user32.FindWindowW("Shell_TrayWnd", None)
    tray = user32.FindWindowExW(taskbar, None, "TrayNotifyWnd", None)
    return get_window_rect(tray)


def get_work_area() -> RECT:
    rect = RECT()
    if not user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0):
        rect.left = 0
        rect.top = 0
        rect.right = user32.GetSystemMetrics(0)
        rect.bottom = user32.GetSystemMetrics(1)
    return rect


def clamp_position(value: int, minimum: int, maximum: int) -> int:
    if maximum < minimum:
        return minimum
    return max(minimum, min(maximum, value))


def calculate_widget_metrics(taskbar: RECT | None) -> tuple[int, int, float]:
    if taskbar is None:
        return WINDOW_WIDTH, WINDOW_HEIGHT, 1.0

    taskbar_width = rect_width(taskbar)
    taskbar_height = rect_height(taskbar)
    if taskbar_width <= 0 or taskbar_height <= 0:
        return WINDOW_WIDTH, WINDOW_HEIGHT, 1.0

    if taskbar_width < taskbar_height:
        return WINDOW_WIDTH, WINDOW_HEIGHT, 1.0

    target_height = clamp_position(
        taskbar_height - WINDOW_MARGIN_Y * 2,
        MIN_WINDOW_HEIGHT,
        MAX_WINDOW_HEIGHT,
    )
    scale = target_height / WINDOW_HEIGHT
    target_width = clamp_position(
        int(round(WINDOW_WIDTH * scale)),
        MIN_WINDOW_WIDTH,
        MAX_WINDOW_WIDTH,
    )
    return target_width, target_height, scale


def calculate_taskbar_position(
    window_width: int = WINDOW_WIDTH,
    window_height: int = WINDOW_HEIGHT,
    taskbar: RECT | None = None,
) -> tuple[int, int, RECT | None]:
    taskbar = taskbar or get_taskbar_rect()
    tray = get_tray_rect()

    if taskbar is None:
        work_area = get_work_area()
        x = work_area.right - window_width - WINDOW_MARGIN_X
        y = work_area.bottom - window_height - WINDOW_MARGIN_Y
        return max(work_area.left, x), max(work_area.top, y), None

    width = rect_width(taskbar)
    height = rect_height(taskbar)

    if width >= height:
        y = taskbar.top + max(WINDOW_MARGIN_Y, (height - window_height) // 2)

        if tray is not None and taskbar.left <= tray.left <= taskbar.right:
            x = tray.left - window_width - TRAY_GAP
        else:
            x = taskbar.right - window_width - WINDOW_MARGIN_X

        x = clamp_position(
            x,
            taskbar.left + WINDOW_MARGIN_X,
            taskbar.right - window_width - WINDOW_MARGIN_X,
        )
        return x, y, taskbar

    x = taskbar.left + max(0, (width - window_width) // 2)
    y = taskbar.bottom - window_height - WINDOW_MARGIN_Y
    y = clamp_position(
        y,
        taskbar.top + WINDOW_MARGIN_Y,
        taskbar.bottom - window_height - WINDOW_MARGIN_Y,
    )
    return x, y, taskbar


def sample_screen_color(x: int, y: int) -> tuple[int, int, int] | None:
    hdc = user32.GetDC(None)
    if not hdc:
        return None
    try:
        color = gdi32.GetPixel(hdc, int(x), int(y))
    finally:
        user32.ReleaseDC(None, hdc)

    if color == 0xFFFFFFFF:
        return None
    return color & 0xFF, (color >> 8) & 0xFF, (color >> 16) & 0xFF


def sample_rect_color(
    left: int,
    top: int,
    width: int,
    height: int,
    limit_rect: RECT | None = None,
) -> tuple[int, int, int] | None:
    if width <= 0 or height <= 0:
        return None

    pad_x = max(4, min(24, width // 8))
    pad_y = max(2, min(12, height // 4))
    xs = (
        left + pad_x,
        left + width // 2,
        left + width - pad_x,
    )
    ys = (
        top + pad_y,
        top + height // 2,
        top + height - pad_y,
    )

    colors: list[tuple[int, int, int]] = []
    for x in xs:
        for y in ys:
            if limit_rect is not None and not is_point_inside_rect(x, y, limit_rect):
                continue
            color = sample_screen_color(x, y)
            if color is not None:
                colors.append(color)
    return median_color(colors)


def get_cursor_position() -> tuple[int, int] | None:
    point = POINT()
    if not user32.GetCursorPos(ctypes.byref(point)):
        return None
    return int(point.x), int(point.y)


def is_mouse_button_down() -> bool:
    return any(
        user32.GetAsyncKeyState(button) & 0x8000
        for button in (VK_LBUTTON, VK_RBUTTON, VK_MBUTTON)
    )


def median_color(colors: list[tuple[int, int, int]]) -> tuple[int, int, int] | None:
    if not colors:
        return None
    middle = len(colors) // 2
    return tuple(sorted(color[index] for color in colors)[middle] for index in range(3))


def is_point_inside_rect(x: int, y: int, rect: RECT | None, padding: int = 0) -> bool:
    if rect is None:
        return False
    return (
        rect.left - padding <= x <= rect.right + padding
        and rect.top - padding <= y <= rect.bottom + padding
    )


def sample_taskbar_color(
    taskbar: RECT | None = None,
    avoid_rect: RECT | None = None,
) -> tuple[int, int, int] | None:
    taskbar = taskbar or get_taskbar_rect()
    if taskbar is None:
        return None

    width = rect_width(taskbar)
    height = rect_height(taskbar)
    if width <= 0 or height <= 0:
        return None

    colors: list[tuple[int, int, int]] = []
    if width >= height:
        y = taskbar.top + height // 2
        x_offsets = (
            max(12, width // 24),
            width // 8,
            width // 4,
            width // 2,
            (width * 5) // 8,
            (width * 3) // 4,
            (width * 7) // 8,
        )
        for offset in x_offsets:
            x = taskbar.left + offset
            if is_point_inside_rect(x, y, avoid_rect, padding=18):
                continue
            color = sample_screen_color(x, y)
            if color is not None:
                colors.append(color)
    else:
        x = taskbar.left + width // 2
        y_offsets = (
            max(12, height // 24),
            height // 8,
            height // 4,
            height // 2,
            (height * 5) // 8,
            (height * 3) // 4,
            (height * 7) // 8,
        )
        for offset in y_offsets:
            y = taskbar.top + offset
            if is_point_inside_rect(x, y, avoid_rect, padding=18):
                continue
            color = sample_screen_color(x, y)
            if color is not None:
                colors.append(color)

    return median_color(colors)


def rgb_to_hex(color: tuple[int, int, int]) -> str:
    return "#{:02x}{:02x}{:02x}".format(*color)


def hex_to_rgb(color: str) -> tuple[int, int, int]:
    value = color.lstrip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def luminance(color: tuple[int, int, int]) -> float:
    channels = []
    for value in color:
        normalized = value / 255.0
        if normalized <= 0.03928:
            channels.append(normalized / 12.92)
        else:
            channels.append(((normalized + 0.055) / 1.055) ** 2.4)
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def get_window_long_functions():
    get_window_long = getattr(user32, "GetWindowLongPtrW", user32.GetWindowLongW)
    set_window_long = getattr(user32, "SetWindowLongPtrW", user32.SetWindowLongW)
    get_window_long.argtypes = [wintypes.HWND, ctypes.c_int]
    get_window_long.restype = ctypes.c_ssize_t
    set_window_long.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
    set_window_long.restype = ctypes.c_ssize_t
    return get_window_long, set_window_long


def set_taskbar_child_window(hwnd: int) -> bool:
    parent = get_taskbar_host_window()
    if not parent:
        return False

    user32.SetParent(hwnd, parent)
    get_window_long, set_window_long = get_window_long_functions()

    style = get_window_long(hwnd, GWL_STYLE)
    style = (style | WS_CHILD | WS_VISIBLE) & ~WS_POPUP
    set_window_long(hwnd, GWL_STYLE, style)

    exstyle = get_window_long(hwnd, GWL_EXSTYLE)
    exstyle = (exstyle | WS_EX_TOOLWINDOW) & ~WS_EX_APPWINDOW
    set_window_long(hwnd, GWL_EXSTYLE, exstyle)
    return True


def set_floating_window(hwnd: int) -> None:
    user32.SetParent(hwnd, None)
    get_window_long, set_window_long = get_window_long_functions()

    style = get_window_long(hwnd, GWL_STYLE)
    style = (style | WS_POPUP | WS_VISIBLE) & ~WS_CHILD
    set_window_long(hwnd, GWL_STYLE, style)


def position_taskbar_child(
    hwnd: int,
    x: int,
    y: int,
    taskbar: RECT,
    width: int,
    height: int,
) -> None:
    child_x = int(x - taskbar.left)
    child_y = int(y - taskbar.top)
    user32.SetWindowPos(
        hwnd,
        HWND_TOP,
        child_x,
        child_y,
        width,
        height,
        SWP_NOACTIVATE | SWP_SHOWWINDOW,
    )


def position_topmost_window(hwnd: int, x: int, y: int, width: int, height: int) -> None:
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, SW_RESTORE)
    else:
        user32.ShowWindow(hwnd, SW_SHOWNOACTIVATE)
    user32.SetWindowPos(
        hwnd,
        HWND_TOPMOST,
        int(x),
        int(y),
        width,
        height,
        SWP_NOACTIVATE | SWP_SHOWWINDOW,
    )


def redraw_taskbar() -> None:
    handles = [
        user32.FindWindowW("Shell_TrayWnd", None),
        get_taskbar_host_window(),
        user32.FindWindowExW(user32.FindWindowW("Shell_TrayWnd", None), None, "TrayNotifyWnd", None),
    ]
    seen: set[int] = set()
    flags = RDW_INVALIDATE | RDW_ERASE | RDW_ALLCHILDREN | RDW_UPDATENOW | RDW_FRAME
    for hwnd in handles:
        if not hwnd or hwnd in seen:
            continue
        seen.add(hwnd)
        user32.InvalidateRect(hwnd, None, True)
        user32.RedrawWindow(hwnd, None, None, flags)
    user32.InvalidateRect(None, None, True)
    user32.RedrawWindow(None, None, None, flags)


def move_window_offscreen(
    hwnd: int,
    width: int = WINDOW_WIDTH,
    height: int = WINDOW_HEIGHT,
) -> None:
    user32.SetWindowPos(
        hwnd,
        HWND_TOPMOST,
        -32000,
        -32000,
        width,
        height,
        SWP_NOACTIVATE | SWP_SHOWWINDOW,
    )


def raise_window(hwnd: int) -> None:
    user32.SetWindowPos(
        hwnd,
        HWND_TOP,
        0,
        0,
        0,
        0,
        SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW,
    )


def set_tool_window(hwnd: int) -> None:
    get_window_long, set_window_long = get_window_long_functions()

    style = get_window_long(hwnd, GWL_EXSTYLE)
    style = (style | WS_EX_TOOLWINDOW) & ~WS_EX_APPWINDOW
    set_window_long(hwnd, GWL_EXSTYLE, style)


class StatusWidget:
    def __init__(self) -> None:
        self.stats = SystemStats()
        self.root = tk.Tk()
        self.is_closing = False
        self.transparent_mode = TRANSPARENT_BACKGROUND
        self.theme_is_light: bool | None = None
        self.theme_tick = 0
        self.was_locked = is_workstation_locked()
        self.lhm_launch_attempted = False

        initial_light = is_system_taskbar_light()
        initial_bg = (
            (LIGHT_TRANSPARENT_KEY if initial_light else DARK_TRANSPARENT_KEY)
            if self.transparent_mode
            else "#101418"
        )

        self.root.title(APP_TITLE)
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", 1.0)
        self.root.configure(bg=initial_bg)
        if self.transparent_mode:
            try:
                self.root.attributes("-transparentcolor", initial_bg)
            except tk.TclError:
                self.transparent_mode = False
        self.root.resizable(False, False)
        self.root.withdraw()

        self.docked_to_taskbar = True
        self.current_taskbar_rect: RECT | None = None
        self.last_geometry = ""
        self.window_width = WINDOW_WIDTH
        self.window_height = WINDOW_HEIGHT
        self.layout_scale = 1.0
        self.bg_color = initial_bg
        self.bg_widgets: list[tk.Widget] = [self.root]
        self.event_widgets: list[tk.Widget] = [self.root]
        self.name_labels: list[tk.Label] = []
        self.value_labels: list[tk.Label] = []
        self.secondary_labels: list[tk.Label] = []
        self.startup_enabled = tk.BooleanVar(value=is_startup_enabled())
        self.menu_open = False
        self.popup_ignore_until = 0.0
        self.popup_widgets: list[tk.Widget] = []
        self.cpu_samples: deque[float] = deque(maxlen=SMOOTH_SAMPLE_COUNT)
        self.gpu_samples: deque[float] = deque(maxlen=SMOOTH_SAMPLE_COUNT)
        self.taskbar_theme_initialized = False

        self._build_ui()
        self._build_popup_menu()
        self._bind_events()
        self.root.update_idletasks()
        set_tool_window(self.hwnd())
        self.attached_to_taskbar = False
        self.reposition()
        self.update_values()
        self.keep_visible_loop()
        self.root.after(LHM_AUTOSTART_DELAY_MS, self.schedule_lhm_autostart)

    def _build_ui(self) -> None:
        self.outer = tk.Frame(
            self.root,
            bg=self.bg_color,
            width=self.window_width,
            height=self.window_height,
        )
        self.outer.pack(fill="both", expand=True)
        self.outer.pack_propagate(False)
        self._track(self.outer, themed=True)

        self.panel = tk.Frame(
            self.outer,
            bg=self.bg_color,
            width=self.window_width,
            height=self.window_height,
        )
        self.panel.pack(fill="both", expand=True)
        self.panel.pack_propagate(False)
        self._track(self.panel, themed=True)

        self.top_row = tk.Frame(self.panel, bg=self.bg_color)
        self.top_row.pack(fill="x", padx=9, pady=(3, 0))
        self._track(self.top_row, themed=True)

        self.bottom_row = tk.Frame(self.panel, bg=self.bg_color)
        self.bottom_row.pack(fill="x", padx=9, pady=(0, 0))
        self._track(self.bottom_row, themed=True)

        self.cpu_value = self._metric(self.top_row, "CPU", "#008c4b")
        self.temp_value = self._metric(self.top_row, "温度", "#b35a00")
        self.up_value = self._metric(self.top_row, "上传速度", "#4b535c", value_width=9)
        self.gpu_value = self._metric(self.bottom_row, "GPU", "#006bb8")
        self.mem_value = self._metric(self.bottom_row, "内存", "#ad6a00")
        self.down_value = self._metric(self.bottom_row, "下载速度", "#4b535c", value_width=9)
        self.up_value.configure(text="--/s")
        self.down_value.configure(text="--/s")
        self.secondary_labels.extend([self.up_value, self.down_value])

    def _metric(
        self,
        parent: tk.Widget,
        name: str,
        color: str,
        value_width: int = 5,
    ) -> tk.Label:
        group = tk.Frame(parent, bg=self.bg_color)
        group.pack(side="left", expand=True, fill="x")
        self._track(group, themed=True)

        name_label = tk.Label(
            group,
            text=name,
            bg=self.bg_color,
            fg="#2f343a",
            font=("Microsoft YaHei UI", 8),
            padx=0,
        )
        name_label.pack(side="left")
        self._track(name_label, themed=True)
        self.name_labels.append(name_label)

        value_label = tk.Label(
            group,
            text="--%",
            width=value_width,
            anchor="w",
            bg=self.bg_color,
            fg=color,
            font=("Consolas", 9, "bold"),
            padx=3,
        )
        value_label.pack(side="left")
        self._track(value_label, themed=True)
        self.value_labels.append(value_label)
        return value_label

    def _scaled(self, value: int, minimum: int = 0) -> int:
        return max(minimum, int(round(value * self.layout_scale)))

    def apply_layout_metrics(self, width: int, height: int, scale: float) -> None:
        if (
            width == self.window_width
            and height == self.window_height
            and abs(scale - self.layout_scale) < 0.01
        ):
            return

        self.window_width = width
        self.window_height = height
        self.layout_scale = scale
        self.outer.configure(width=width, height=height)
        self.panel.configure(width=width, height=height)

        self.top_row.pack_configure(
            padx=self._scaled(9, 7),
            pady=(self._scaled(3, 2), 0),
        )
        self.bottom_row.pack_configure(
            padx=self._scaled(9, 7),
            pady=(0, 0),
        )

        name_size = clamp_position(int(round(8 * scale)), 8, 12)
        value_size = clamp_position(int(round(9 * scale)), 9, 13)
        value_padx = self._scaled(3, 2)

        for label in self.name_labels:
            label.configure(font=("Microsoft YaHei UI", name_size), padx=0)
        for label in self.value_labels:
            label.configure(font=("Consolas", value_size, "bold"), padx=value_padx)

    def _track(self, widget: tk.Widget, themed: bool = False) -> None:
        self.event_widgets.append(widget)
        if themed:
            self.bg_widgets.append(widget)

    def hwnd(self) -> int:
        return self.widget_hwnd(self.root)

    def popup_hwnd(self) -> int:
        return self.widget_hwnd(self.popup)

    def widget_hwnd(self, widget: tk.Tk | tk.Toplevel) -> int:
        try:
            return int(str(widget.frame()), 0)
        except Exception:
            return int(widget.winfo_id())

    def _build_popup_menu(self) -> None:
        self.popup = tk.Toplevel(self.root)
        self.popup.withdraw()
        self.popup.overrideredirect(True)
        self.popup.attributes("-topmost", True)
        self.popup.configure(bg="#f5f5f5")
        self.popup.resizable(False, False)

        body = tk.Frame(self.popup, bg="#f5f5f5", bd=1, relief="solid")
        body.pack(fill="both", expand=True)
        self.popup_widgets.append(body)

        self.startup_check = tk.Checkbutton(
            body,
            text="开机自启",
            variable=self.startup_enabled,
            command=self.toggle_startup,
            anchor="w",
            bg="#f5f5f5",
            fg="#1f2428",
            activebackground="#e8edf2",
            activeforeground="#1f2428",
            selectcolor="#f5f5f5",
            font=("Microsoft YaHei UI", 9),
            relief="flat",
            padx=8,
            pady=4,
        )
        self.startup_check.pack(fill="x")
        self.popup_widgets.append(self.startup_check)

        self.exit_button = tk.Button(
            body,
            text="退出",
            command=self.request_close,
            anchor="w",
            bg="#f5f5f5",
            fg="#1f2428",
            activebackground="#e8edf2",
            activeforeground="#1f2428",
            font=("Microsoft YaHei UI", 9),
            relief="flat",
            bd=0,
            padx=28,
            pady=5,
        )
        self.exit_button.pack(fill="x")
        self.popup_widgets.append(self.exit_button)

        self.popup.bind("<Escape>", lambda _event: self.hide_popup())
        self.popup.protocol("WM_DELETE_WINDOW", self.hide_popup)

    def _bind_events(self) -> None:
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        for widget in self.event_widgets:
            widget.bind("<ButtonPress-1>", self.keep_fixed)
            widget.bind("<Button-3>", self.show_menu)

    def keep_fixed(self, _event: tk.Event | None = None) -> None:
        self.docked_to_taskbar = True
        self.root.after(20, self.ensure_docked_visible)

    def ensure_docked_visible(self) -> None:
        if not self.is_closing and self.docked_to_taskbar:
            self.apply_docked_position(force=True)

    def keep_visible_loop(self) -> None:
        if self.is_closing:
            return
        if self.docked_to_taskbar:
            try:
                self.root.deiconify()
                self.apply_docked_position(force=True)
            except tk.TclError:
                return
        self.root.after(KEEP_VISIBLE_MS, self.keep_visible_loop)

    def show_menu(self, event: tk.Event) -> None:
        self.keep_fixed()
        self.startup_enabled.set(is_startup_enabled())
        self.menu_open = True

        screen_width = self.root.winfo_screenwidth()
        menu_width = 98
        menu_height = 64
        try:
            self.popup.update_idletasks()
            menu_width = max(menu_width, self.popup.winfo_reqwidth())
            menu_height = max(menu_height, self.popup.winfo_reqheight())
        except tk.TclError:
            pass

        x = clamp_position(event.x_root, 0, max(0, screen_width - menu_width - 4))
        y = max(0, self.root.winfo_rooty() - menu_height - 6)
        self.popup.geometry(f"{menu_width}x{menu_height}+{x}+{y}")
        self.popup.deiconify()
        self.popup.lift()
        self.popup.attributes("-topmost", True)
        self.popup.focus_force()
        self.popup_ignore_until = time.perf_counter() + 0.25
        self.root.after(50, self.monitor_popup_outside_click)

    def monitor_popup_outside_click(self) -> None:
        if self.is_closing or not self.menu_open:
            return
        if time.perf_counter() >= self.popup_ignore_until and is_mouse_button_down():
            cursor = get_cursor_position()
            popup_rect = get_window_rect(self.popup_hwnd())
            if cursor is not None and not is_point_inside_rect(
                cursor[0],
                cursor[1],
                popup_rect,
                padding=3,
            ):
                self.hide_popup()
                return
        self.root.after(50, self.monitor_popup_outside_click)

    def hide_popup(self, move_offscreen: bool = False) -> None:
        if move_offscreen:
            try:
                move_window_offscreen(self.popup_hwnd())
                self.popup.update_idletasks()
            except tk.TclError:
                pass
        try:
            self.popup.withdraw()
        except tk.TclError:
            pass
        self.menu_open = False
        self.root.after(80, self.apply_taskbar_theme)

    def request_close(self) -> None:
        self.hide_popup(move_offscreen=True)
        self.root.after(80, self.close)

    def toggle_startup(self) -> None:
        enabled = self.startup_enabled.get()
        if not set_startup_enabled(enabled):
            self.startup_enabled.set(not enabled)

    def reposition(self) -> None:
        self.docked_to_taskbar = True
        self.apply_docked_position(force=True, initialize_theme=True)

    def attach_to_taskbar(self) -> bool:
        hwnd = self.hwnd()
        self.attached_to_taskbar = set_taskbar_child_window(hwnd)
        return self.attached_to_taskbar

    def detach_from_taskbar(self) -> None:
        if not self.attached_to_taskbar:
            return
        hwnd = self.hwnd()
        set_floating_window(hwnd)
        self.attached_to_taskbar = False
        self.root.geometry(self.last_geometry)
        self.root.attributes("-topmost", True)

    def apply_docked_position(
        self,
        force: bool = False,
        initialize_theme: bool = False,
    ) -> None:
        taskbar = get_taskbar_rect()
        width, height, scale = calculate_widget_metrics(taskbar)
        self.apply_layout_metrics(width, height, scale)

        x, y, taskbar = calculate_taskbar_position(width, height, taskbar)
        self.current_taskbar_rect = taskbar
        geometry = f"{width}x{height}+{x}+{y}"

        if initialize_theme and not self.taskbar_theme_initialized:
            self.apply_taskbar_theme(
                force=True,
                sample_area=(x, y, width, height),
            )

        if self.attached_to_taskbar:
            self.detach_from_taskbar()

        if force or geometry != self.last_geometry:
            self.last_geometry = geometry
            self.root.geometry(geometry)
        position_topmost_window(self.hwnd(), x, y, width, height)

    def schedule_lhm_autostart(self) -> None:
        if self.is_closing or self.lhm_launch_attempted:
            return
        self.lhm_launch_attempted = True

        def worker() -> None:
            launched = ensure_temperature_monitor_running()
            if launched and not self.is_closing:
                self.stats.temperature.trigger_fast_retry()

        threading.Thread(target=worker, daemon=True).start()

    def refresh_solid_theme_after_unlock(self) -> None:
        if self.is_closing or self.menu_open or self.transparent_mode or is_workstation_locked():
            return
        taskbar = get_taskbar_rect()
        width, height, _ = calculate_widget_metrics(taskbar)
        x, y, taskbar = calculate_taskbar_position(width, height, taskbar)
        self.current_taskbar_rect = taskbar
        try:
            self.root.withdraw()
            self.root.update_idletasks()
            time.sleep(0.05)
            self.apply_taskbar_theme(force=True, sample_area=(x, y, width, height))
            self.root.deiconify()
            position_topmost_window(self.hwnd(), x, y, width, height)
        except tk.TclError:
            pass

    def apply_taskbar_theme(
        self,
        force: bool = False,
        sample_area: tuple[int, int, int, int] | None = None,
    ) -> None:
        if self.is_closing or self.menu_open:
            return

        if self.transparent_mode:
            detected_light = is_system_taskbar_light()
            is_light = bool(detected_light) if detected_light is not None else False
            if self.taskbar_theme_initialized and not force and self.theme_is_light == is_light:
                return
            background = LIGHT_TRANSPARENT_KEY if is_light else DARK_TRANSPARENT_KEY
            self.theme_is_light = is_light
        else:
            if self.taskbar_theme_initialized and not force:
                return
            if is_workstation_locked():
                return
            color = None
            if sample_area is not None:
                color = sample_rect_color(*sample_area, limit_rect=self.current_taskbar_rect)
            if color is None:
                color = sample_taskbar_color(
                    self.current_taskbar_rect,
                    avoid_rect=get_window_rect(self.hwnd()),
                )
            if color is None:
                color = (16, 20, 24)
            background = rgb_to_hex(color)
            is_light = luminance(color) >= 0.45

        if is_light:
            name_fg = "#1f2328" if self.transparent_mode else "#2f343a"
            secondary_fg = "#32383f" if self.transparent_mode else "#4b535c"
            cpu_fg = "#007a42" if self.transparent_mode else "#008c4b"
            temp_fg = "#b35400" if self.transparent_mode else "#b35a00"
            mem_fg = "#9c5e00" if self.transparent_mode else "#ad6a00"
            gpu_fg = "#005fa3" if self.transparent_mode else "#006bb8"
            menu_bg = "#f5f5f5"
            menu_fg = "#1f2428"
        else:
            name_fg = "#eef3f8" if self.transparent_mode else "#d9e1e8"
            secondary_fg = "#b8c2cc" if self.transparent_mode else "#9aa4ad"
            cpu_fg = "#61d394"
            temp_fg = "#ffb45c"
            mem_fg = "#ffd166"
            gpu_fg = "#64b5ff"
            menu_bg = "#171c21"
            menu_fg = "#eef3f8"

        if background != self.bg_color or (self.transparent_mode and not self.taskbar_theme_initialized):
            self.bg_color = background
            for widget in self.bg_widgets:
                widget.configure(bg=background)
            if self.transparent_mode:
                try:
                    self.root.attributes("-transparentcolor", background)
                except tk.TclError:
                    pass
        self.apply_popup_theme(menu_bg, menu_fg)

        for label in self.name_labels:
            label.configure(fg=name_fg)
        for label in self.secondary_labels:
            label.configure(fg=secondary_fg)
        self.cpu_value.configure(fg=cpu_fg)
        self.temp_value.configure(fg=temp_fg)
        self.mem_value.configure(fg=mem_fg)
        self.gpu_value.configure(fg=gpu_fg)
        self.up_value.configure(fg=secondary_fg)
        self.down_value.configure(fg=secondary_fg)
        self.taskbar_theme_initialized = True

    def apply_popup_theme(self, menu_bg: str, menu_fg: str) -> None:
        active_bg = "#e8edf2" if luminance(hex_to_rgb(menu_bg)) >= 0.45 else "#26313a"
        for widget in self.popup_widgets:
            config: dict[str, str] = {"bg": menu_bg}
            if isinstance(widget, (tk.Button, tk.Checkbutton)):
                config.update(
                    {
                        "fg": menu_fg,
                        "activebackground": active_bg,
                        "activeforeground": menu_fg,
                    }
                )
            widget.configure(**config)
        self.startup_check.configure(selectcolor=menu_bg)

    def update_values(self) -> None:
        if self.is_closing:
            return
        if self.docked_to_taskbar:
            self.apply_docked_position()

        locked = is_workstation_locked()
        if self.was_locked and not locked:
            if self.transparent_mode:
                self.apply_taskbar_theme(force=True)
            else:
                self.root.after(1800, self.refresh_solid_theme_after_unlock)
        self.was_locked = locked

        self.theme_tick += 1
        if not locked and (not self.taskbar_theme_initialized or self.theme_tick >= THEME_REFRESH_TICKS):
            self.theme_tick = 0
            self.apply_taskbar_theme()

        values = self.stats.sample()
        cpu = moving_average(self.cpu_samples, values["cpu"])
        gpu = moving_average(self.gpu_samples, values["gpu"])
        self.cpu_value.configure(text=format_percent(cpu))
        self.temp_value.configure(text=format_temperature(values["temperature"]))
        self.mem_value.configure(text=format_percent(values["memory"]))
        self.gpu_value.configure(text=format_percent(gpu))
        self.up_value.configure(text=format_speed(values["up"]))
        self.down_value.configure(text=format_speed(values["down"]))
        self.root.after(REFRESH_MS, self.update_values)

    def close(self) -> None:
        if self.is_closing:
            return
        self.is_closing = True
        self.menu_open = False
        hwnd = self.hwnd()
        try:
            self.hide_popup(move_offscreen=True)
            move_window_offscreen(hwnd)
            self.root.update_idletasks()
            self.root.update()
            redraw_taskbar()
            time.sleep(0.06)
            user32.ShowWindow(hwnd, SW_HIDE)
            self.root.withdraw()
            self.root.update_idletasks()
        except tk.TclError:
            pass
        for _ in range(3):
            redraw_taskbar()
            time.sleep(0.04)
        self.stats.close()
        self.root.destroy()
        redraw_taskbar()

    def run(self) -> None:
        self.root.mainloop()


def diagnose() -> int:
    stats = SystemStats()
    try:
        time.sleep(1.1)
        values = stats.sample()
        print(f"CPU: {format_percent(values['cpu'])}")
        print(f"温度: {format_temperature(values['temperature'])}")
        print(f"内存: {format_percent(values['memory'])}")
        print(f"GPU: {format_percent(values['gpu'])}")
        print(f"上传: {format_speed(values['up'])}")
        print(f"下载: {format_speed(values['down'])}")
    finally:
        stats.close()
    return 0


def main() -> int:
    if "--diagnose" in sys.argv:
        return diagnose()

    enable_dpi_awareness()
    if not ensure_single_instance():
        return 0

    app = StatusWidget()
    app.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
