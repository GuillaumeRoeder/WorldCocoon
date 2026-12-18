; Script Inno Setup pour l'installateur Windows de Cocoon.
; Build : iscc installer/cocoon.iss  (depuis la racine du dépôt, après le build PyInstaller dans dist\)
; Produit : dist\Cocoon-windows-x64-setup.exe

#define MyAppName "Cocoon"
#define MyAppVersion "2.2.0"
#define MyAppPublisher "WorldCoccon"
#define MyAppURL "https://github.com/GuillaumeRoeder/WorldCoccon"
#define MyAppExeName "Cocoon.exe"

[Setup]
AppId={{8F3A2B1C-7D4E-4A9F-B2C1-5E6D7F8A9B0C}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}/releases
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=dist
OutputBaseFilename=Cocoon-windows-x64-setup
SetupIconFile=cocoon\resources\logos\logo.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "dist\Cocoon.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "cocoon\resources\logos\logo.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\logo.ico"
Name: "{group}\Désinstaller {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\logo.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[Registry]
; Enregistre l'URL de mise à jour pour l'updater in-app (lecture optionnelle)
Root: HKCU; Subkey: "Software\WorldCoccon\Cocoon"; ValueType: string; ValueName: "UpdateUrl"; ValueData: "{#MyAppURL}/releases"; Flags: uninsdeletevalue
