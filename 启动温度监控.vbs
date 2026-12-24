Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
Set wmi = GetObject("winmgmts:\\.\root\cimv2")

scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)
lhmPath = fso.BuildPath(scriptDir, "tools\LibreHardwareMonitor\LibreHardwareMonitor.exe")
lhmDir = fso.GetParentFolderName(lhmPath)
configPath = fso.BuildPath(lhmDir, "LibreHardwareMonitor.config")

silentMode = False
installAutostart = False
targetUser = ""

For Each arg In WScript.Arguments
  lowerArg = LCase(arg)
  If lowerArg = "/silent" Then
    silentMode = True
  ElseIf lowerArg = "/install-autostart" Then
    installAutostart = True
  ElseIf Left(lowerArg, 6) = "/user:" Then
    targetUser = Mid(arg, 7)
  End If
Next

If Not fso.FileExists(lhmPath) Then
  WScript.Quit 1
End If

If installAutostart Then
  Set procEnv = shell.Environment("Process")
  procEnv("LHM_TASK_NAME") = "StatusBarWidget_LibreHardwareMonitor"
  procEnv("LHM_LAUNCHER_SCRIPT") = WScript.ScriptFullName
  procEnv("LHM_WORKDIR") = scriptDir
  procEnv("LHM_TARGET_USER") = targetUser

  psCmd = "$q = [char]34; " & _
          "$taskName = $env:LHM_TASK_NAME; " & _
          "$launcher = $env:LHM_LAUNCHER_SCRIPT; " & _
          "$workDir = $env:LHM_WORKDIR; " & _
          "$userId = $env:LHM_TARGET_USER; " & _
          "if (-not $userId) { $userId = $env:USERDOMAIN + '\' + $env:USERNAME }; " & _
          "$wscript = Join-Path $env:SystemRoot 'System32\wscript.exe'; " & _
          "$action = New-ScheduledTaskAction -Execute $wscript -Argument ($q + $launcher + $q + ' /silent') -WorkingDirectory $workDir; " & _
          "$trigger = New-ScheduledTaskTrigger -AtLogOn -User $userId; " & _
          "$trigger.Delay = 'PT3S'; " & _
          "$principal = New-ScheduledTaskPrincipal -UserId $userId -LogonType Interactive -RunLevel Highest; " & _
          "$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew -StartWhenAvailable; " & _
          "Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Description 'Starts LibreHardwareMonitor silently for StatusBarWidget CPU temperature.' -Force | Out-Null"

  shell.Run "powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -Command """ & psCmd & """", 0, True
End If

Function ServerReady()
  On Error Resume Next
  Set http = CreateObject("MSXML2.XMLHTTP")
  http.Open "GET", "http://127.0.0.1:8085/data.json", False
  http.Send
  ServerReady = (Err.Number = 0 And http.Status = 200)
  Err.Clear
End Function

For Each process In wmi.ExecQuery("Select * From Win32_Process Where Name='LibreHardwareMonitor.exe'")
  If Not ServerReady() And Not silentMode Then
    shell.Popup "LibreHardwareMonitor is already running, but the temperature API is not ready. Exit LibreHardwareMonitor from tray, then run this script again.", 8, "Status Widget", 48
  End If
  WScript.Quit 0
Next

Set config = fso.CreateTextFile(configPath, True, False)
config.WriteLine "<?xml version=""1.0"" encoding=""utf-8""?>"
config.WriteLine "<configuration>"
config.WriteLine "  <appSettings>"
config.WriteLine "    <add key=""startMinMenuItem"" value=""true"" />"
config.WriteLine "    <add key=""minTrayMenuItem"" value=""true"" />"
config.WriteLine "    <add key=""minCloseMenuItem"" value=""true"" />"
config.WriteLine "    <add key=""gadgetMenuItem"" value=""false"" />"
config.WriteLine "    <add key=""plotMenuItem"" value=""false"" />"
config.WriteLine "    <add key=""logSensorsMenuItem"" value=""false"" />"
config.WriteLine "    <add key=""runWebServerMenuItem"" value=""true"" />"
config.WriteLine "    <add key=""listenerIp"" value=""?"" />"
config.WriteLine "    <add key=""listenerPort"" value=""8085"" />"
config.WriteLine "    <add key=""authenticationEnabled"" value=""false"" />"
config.WriteLine "    <add key=""authenticationUserName"" value="""" />"
config.WriteLine "    <add key=""authenticationPassword"" value=""e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"" />"
config.WriteLine "    <add key=""updateIntervalMenuItem"" value=""4"" />"
config.WriteLine "    <add key=""loggingInterval"" value=""2"" />"
config.WriteLine "    <add key=""mainboardMenuItem"" value=""true"" />"
config.WriteLine "    <add key=""cpuMenuItem"" value=""true"" />"
config.WriteLine "    <add key=""ramMenuItem"" value=""false"" />"
config.WriteLine "    <add key=""gpuMenuItem"" value=""false"" />"
config.WriteLine "    <add key=""powerMonitorMenuItem"" value=""false"" />"
config.WriteLine "    <add key=""fanControllerMenuItem"" value=""false"" />"
config.WriteLine "    <add key=""hddMenuItem"" value=""false"" />"
config.WriteLine "    <add key=""nicMenuItem"" value=""false"" />"
config.WriteLine "    <add key=""psuMenuItem"" value=""false"" />"
config.WriteLine "    <add key=""batteryMenuItem"" value=""false"" />"
config.WriteLine "  </appSettings>"
config.WriteLine "</configuration>"
config.Close

shell.CurrentDirectory = lhmDir
On Error Resume Next
shell.Run """" & lhmPath & """", 7, False
launchErr = Err.Number
Err.Clear
On Error GoTo 0

If launchErr <> 0 Then
  Set shellApp = CreateObject("Shell.Application")
  shellApp.ShellExecute lhmPath, "", lhmDir, "runas", 7
End If
