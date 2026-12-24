Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
Set wmi = GetObject("winmgmts:\\.\root\cimv2")

scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)
exePath = ""
For Each file In fso.GetFolder(scriptDir).Files
  If LCase(fso.GetExtensionName(file.Name)) = "exe" Then
    exePath = file.Path
    Exit For
  End If
Next

pythonw = shell.ExpandEnvironmentStrings("%LocalAppData%") & "\Programs\Python\Python311\pythonw.exe"

If Not fso.FileExists(pythonw) Then
  pythonw = "pythonw.exe"
End If

For Each process In wmi.ExecQuery("Select * From Win32_Process Where Name='pythonw.exe' Or Name='python.exe'")
  If Not IsNull(process.CommandLine) Then
    If InStr(1, process.CommandLine, "status_widget.py", vbTextCompare) > 0 Then
      process.Terminate()
    End If
  End If
Next

If exePath <> "" Then
  For Each process In wmi.ExecQuery("Select * From Win32_Process")
    If Not IsNull(process.ExecutablePath) Then
      If StrComp(process.ExecutablePath, exePath, vbTextCompare) = 0 Then
        process.Terminate()
      End If
    End If
  Next
End If

WScript.Sleep 300

If exePath <> "" Then
  shell.Run """" & exePath & """", 0, False
Else
  shell.Run """" & pythonw & """ """ & scriptDir & "\status_widget.py" & """", 0, False
End If
