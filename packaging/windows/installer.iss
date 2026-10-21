#ifndef BuildVersion
  #error BuildVersion must be supplied by build.ps1
#endif
#ifndef BundleDir
  #error BundleDir must be supplied by build.ps1
#endif
#ifndef DeliverablesDir
  #error DeliverablesDir must be supplied by build.ps1
#endif
[Setup]
AppId={{6C6114C7-518C-4875-A33D-86C4A31B3690}
AppName=GeoPy.lePRO Demonstration
AppVersion={#BuildVersion}
AppVerName=GeoPy.lePRO {#BuildVersion} EXPERIMENTAL demonstration
AppPublisher=GeoPy.lePRO
DefaultDirName={localappdata}\Programs\GeoPy.lePRO Demo
DefaultGroupName=GeoPy.lePRO Demo
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.22000
OutputDir=..\..\output\release
OutputBaseFilename=GeoPy.lePRO-{#BuildVersion}-demo-Setup
SetupIconFile=..\..\src\geopy_lepro\resources\app.ico
UninstallDisplayIcon={app}\GeoPy.lePRO.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes
CloseApplications=yes
InfoBeforeFile=..\..\docs\release\Release_Notes.md

[Files]
Source: "{#BundleDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#DeliverablesDir}\*"; DestDir: "{app}\Deliverables"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\GeoPy.lePRO Demo"; Filename: "{app}\GeoPy.lePRO.exe"; WorkingDir: "{userdocs}"
Name: "{group}\Uninstall GeoPy.lePRO Demo"; Filename: "{uninstallexe}"

; No project file association or wildcard UninstallDelete: user-created files survive.
