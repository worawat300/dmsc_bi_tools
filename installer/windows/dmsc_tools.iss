; DMSc Bioinformatics Tools — Windows installer (per-user, no administrator rights needed)
; The program and all tools run in their own WSL distribution ("DMScTools"), imported from dmsc-engine.tar.gz.
; Build: ISCC /DAppVersion=1.1 installer\windows\dmsc_tools.iss
; Expects: installer\windows\engine\dmsc-engine.tar.gz  (from build_engine.sh)

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#define EngineDistro "DMScTools"

[Setup]
AppId={{6B1E2F4A-8C3D-4E59-9A7B-2D5C0F1E3A84}
AppName=DMSc Bioinformatics Tools
AppVersion={#AppVersion}
AppPublisher=Department of Medical Sciences (DMSc), Thailand
DefaultDirName={autopf}\DMScTools
DefaultGroupName=DMSc Tools
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; Windows 10 21H2 or newer (WSLg shows the program window)
MinVersion=10.0.19044
OutputDir=..\..\dist
OutputBaseFilename=DMScTools-{#AppVersion}-Windows-x64-Setup
SetupIconFile=..\icons\dmsc.ico
Compression=lzma2/fast
SolidCompression=no
WizardStyle=modern
UninstallDisplayName=DMSc Bioinformatics Tools
UninstallDisplayIcon={app}\dmsc.ico

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"

[Files]
Source: "engine\dmsc-engine.tar.gz"; DestDir: "{app}\engine"; Flags: nocompression ignoreversion
Source: "DMSc_Tools.vbs";            DestDir: "{app}"; Flags: ignoreversion
Source: "repair.ps1";                DestDir: "{app}"; Flags: ignoreversion
Source: "..\icons\dmsc.ico";         DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\DMSc Tools"; Filename: "{sys}\wscript.exe"; Parameters: """{app}\DMSc_Tools.vbs"""; \
    WorkingDir: "{app}"; IconFilename: "{app}\dmsc.ico"
Name: "{autoprograms}\DMSc Tools - Repair"; Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; \
    Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\repair.ps1"""; WorkingDir: "{app}"; IconFilename: "{app}\dmsc.ico"
Name: "{autodesktop}\DMSc Tools"; Filename: "{sys}\wscript.exe"; Parameters: """{app}\DMSc_Tools.vbs"""; \
    WorkingDir: "{app}"; IconFilename: "{app}\dmsc.ico"; Tasks: desktopicon

[Run]
Filename: "{sys}\wscript.exe"; Parameters: """{app}\DMSc_Tools.vbs"""; Description: "Open DMSc Tools"; \
    Flags: postinstall nowait skipifsilent; Check: EngineReady

[UninstallRun]
Filename: "{sys}\wsl.exe"; Parameters: "--unregister {#EngineDistro}"; Flags: runhidden; RunOnceId: "UnregisterEngine"

[UninstallDelete]
Type: filesandordirs; Name: "{localappdata}\DMScTools\wsl"

[Code]
var
  EngineOk: Boolean;

function EngineReady(): Boolean;
begin
  Result := EngineOk;
end;

function WslReady(): Boolean;
var
  rc: Integer;
begin
  Result := FileExists(ExpandConstant('{sys}\wsl.exe')) and
            Exec(ExpandConstant('{sys}\wsl.exe'), '--status', '', SW_HIDE, ewWaitUntilTerminated, rc) and
            (rc = 0);
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  rc: Integer;
  dest: String;
begin
  if CurStep <> ssPostInstall then
    exit;
  EngineOk := False;
  if not WslReady() then
  begin
    SuppressibleMsgBox('DMSc Tools is installed, but WSL (Windows Subsystem for Linux) is not enabled, ' +
      'so the program engine could not be set up yet.' + #13#10#13#10 +
      'Run this once in an administrator PowerShell and restart the computer:' + #13#10#13#10 +
      '    wsl --install --no-distribution' + #13#10#13#10 +
      'Then run "DMSc Tools - Repair" from the Start menu.',
      mbInformation, MB_OK, IDOK);
    exit;
  end;
  WizardForm.StatusLabel.Caption := 'Setting up the DMSc Tools engine (WSL) — this can take a few minutes...';
  dest := ExpandConstant('{localappdata}\DMScTools\wsl');
  ForceDirectories(dest);
  { replace an older engine; user data lives on the Windows side and is not touched }
  Exec(ExpandConstant('{sys}\wsl.exe'), '--unregister {#EngineDistro}', '', SW_HIDE, ewWaitUntilTerminated, rc);
  if Exec(ExpandConstant('{sys}\wsl.exe'),
          '--import {#EngineDistro} "' + dest + '" "' + ExpandConstant('{app}\engine\dmsc-engine.tar.gz') + '" --version 2',
          '', SW_HIDE, ewWaitUntilTerminated, rc) and (rc = 0) then
    EngineOk := True
  else
    SuppressibleMsgBox('The DMSc Tools engine could not be set up (code ' + IntToStr(rc) + ').' + #13#10#13#10 +
      'Run "wsl --update" in PowerShell, restart, then run "DMSc Tools - Repair" from the Start menu.',
      mbError, MB_OK, IDOK);
end;
