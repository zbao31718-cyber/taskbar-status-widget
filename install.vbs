Set shell = CreateObject("WScript.Shell")
Set shellApp = CreateObject("Shell.Application")
Set fso = CreateObject("Scripting.FileSystemObject")
Set net = CreateObject("WScript.Network")

scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)
startupDir = shell.SpecialFolders("Startup")
statusLauncher = ""
temperatureLauncher = ""
statusProbe = "status_" & "widget.py"
temperatureProbe = "LibreHardware" & "Monitor.exe"

For Each file In fso.GetFolder(scriptDir).Files
  If LCase(fso.GetExtensionName(file.Name)) = "vbs" Then
    On Error Resume Next
    Set stream = fso.OpenTextFile(file.Path, 1, False)
    If Err.Number = 0 Then
      text = stream.ReadAll
      stream.Close
      If InStr(1, text, statusProbe, vbTextCompare) > 0 Then
        statusLauncher = file.Path
      End If
      If InStr(1, text, temperatureProbe, vbTextCompare) > 0 Then
        temperatureLauncher = file.Path
      End If
    End If
    Err.Clear
    On Error GoTo 0
  End If
Next

If statusLauncher = "" Then
  shell.Popup "Status widget launcher was not found.", 10, "Status Widget", 16
  WScript.Quit 1
End If

If temperatureLauncher = "" Then
  shell.Popup "Temperature monitor launcher was not found.", 10, "Status Widget", 16
  WScript.Quit 1
End If

wscriptPath = shell.ExpandEnvironmentStrings("%SystemRoot%") & "\System32\wscript.exe"

Set statusShortcut = shell.CreateShortcut(fso.BuildPath(startupDir, "StatusBarWidget.lnk"))
statusShortcut.TargetPath = wscriptPath
statusShortcut.Arguments = """" & statusLauncher & """"
statusShortcut.WorkingDirectory = scriptDir
statusShortcut.WindowStyle = 7
statusShortcut.Description = "Starts the taskbar status widget."
statusShortcut.Save

legacyTempShortcut = fso.BuildPath(startupDir, "LibreHardwareMonitorForStatusWidget.lnk")
If fso.FileExists(legacyTempShortcut) Then
  On Error Resume Next
  fso.DeleteFile legacyTempShortcut, True
  Err.Clear
  On Error GoTo 0
End If

On Error Resume Next
shell.RegDelete "HKCU\Software\Microsoft\Windows\CurrentVersion\Run\StatusBarWidget"
Err.Clear
On Error GoTo 0

targetUser = net.UserName
If net.UserDomain <> "" Then
  targetUser = net.UserDomain & "\" & net.UserName
End If

tempArgs = """" & temperatureLauncher & """ /install-autostart /silent /user:""" & targetUser & """"
shellApp.ShellExecute wscriptPath, tempArgs, scriptDir, "runas", 0

WScript.Sleep 2500
shell.Run """" & statusShortcut.TargetPath & """ " & statusShortcut.Arguments, 0, False

shell.Popup "Installed! Please click Yes on the Windows permission prompt once so CPU temperature can auto-start silently on every boot.", 10, "Status Widget", 64
