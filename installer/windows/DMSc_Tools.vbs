' Starts DMSc Tools inside its WSL distribution without showing a console window.
' File dialogs open in the Windows user folder (C:\Users\<you>).
Set shell = CreateObject("WScript.Shell")
wsl = shell.ExpandEnvironmentStrings("%SystemRoot%") & "\System32\wsl.exe"
home = shell.ExpandEnvironmentStrings("%USERPROFILE%")
cmd = """" & wsl & """ -d DMScTools --cd """ & home & """ -e /opt/dmsc/bin/dmsc-tools"
rc = shell.Run(cmd, 0, True)
If rc <> 0 Then
  MsgBox "DMSc Tools could not start (code " & rc & ")." & vbCrLf & vbCrLf & _
    "1. Make sure WSL is enabled: open PowerShell as administrator, run" & vbCrLf & _
    "       wsl --install --no-distribution" & vbCrLf & _
    "   then restart the computer." & vbCrLf & _
    "2. Run ""DMSc Tools - Repair"" from the Start menu." & vbCrLf & vbCrLf & _
    "Details: run   wsl -d DMScTools cat /root/dmsc-tools.log", vbExclamation, "DMSc Tools"
End If
