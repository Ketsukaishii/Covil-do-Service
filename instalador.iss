; Inno Setup. Gere com gerar_instalador.bat
#ifndef Versao
  #define Versao "1.0.0"
#endif
[Setup]
AppId={{6B1F3C52-9E0A-4D7B-8C21-5A4E7D0C1F93}
AppName=Covil do Service
AppVersion={#Versao}
DefaultDirName={autopf}\Covil do Service
DefaultGroupName=Covil do Service
PrivilegesRequired=admin
CloseApplications=yes
DisableProgramGroupPage=yes
OutputDir=saida
OutputBaseFilename=CovilDoService-Setup
Compression=lzma2
SolidCompression=yes
UninstallDisplayName=Covil do Service
SetupIconFile=assets\icone.ico
UninstallDisplayIcon={app}\Covil do Service.exe
[Files]
Source: "dist\Covil do Service.exe"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{group}\Covil do Service"; Filename: "{app}\Covil do Service.exe"
Name: "{autodesktop}\Covil do Service"; Filename: "{app}\Covil do Service.exe"
[Run]
Filename: "{app}\Covil do Service.exe"; Description: "Abrir o Covil do Service"; Flags: nowait postinstall skipifsilent shellexec
Filename: "{app}\Covil do Service.exe"; Flags: nowait; Check: WizardSilent
