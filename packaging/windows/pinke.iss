#ifndef AppVersion
#define AppVersion "0.0.0"
#endif
#define AppName "pinke"
#define AppPublisher "Bernd Kalbfuss"

[Setup]
AppId={{d1d51698-f8e4-547b-b7c6-e672692bb0c2}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={localappdata}\Programs\pinke
DefaultGroupName=pinke
PrivilegesRequired=peruser
OutputDir=..\..\dist\installer
OutputBaseFilename=PinkeSetup-{#AppVersion}-x64
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
LicenseFile=..\..\LICENSE
UninstallDisplayName=pinke
UninstallDisplayIcon={app}\pinke.exe
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "german"; MessagesFile: "compiler:Languages\German.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "..\..\dist\pinke\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\pinke\pinke"; Filename: "{app}\pinke.exe"
Name: "{autoprograms}\pinke\Uninstall pinke"; Filename: "{uninstallexe}"
Name: "{autodesktop}\pinke"; Filename: "{app}\pinke.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\pinke.exe"; Description: "Launch pinke"; Flags: nowait postinstall skipifsilent
