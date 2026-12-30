[Setup]
AppName=HeadTracker
AppVersion=1.0
DefaultDirName={localappdata}\Programs\HeadTracker
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
OutputDir=release
OutputBaseFilename=Installer
SetupIconFile=icon.ico
[Files]
Source: "dist\HeadTracker\*"; DestDir: "{app}"; Flags: recursesubdirs
[Icons]
Name: "{autoprograms}\HeadTracker"; Filename: "{app}\HeadTracker.exe"
Name: "{autodesktop}\HeadTracker"; Filename: "{app}\HeadTracker.exe"
