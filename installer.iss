; ──────────────────────────────────────────────────────────
;  ClipTap v2.0 — Modern Dark Per-User Windows Installer (Inno Setup 6)
;  Forced Dark Mode + Multilingual (Arabic, English & major languages)
;  Installs cleanly to %LOCALAPPDATA%\ClipTap without UAC prompts
; ──────────────────────────────────────────────────────────

#define MyAppName "ClipTap"
#ifndef MyAppVersion
  #define MyAppVersion "2.0.0"
#endif
#define MyAppPublisher "senpaiksa22"
#define MyAppURL "https://github.com/senpaiksa22/ClipTap"
#define MyAppExeName "ClipTap.exe"
#define MyAppIcon "logo80.ico"

[Setup]
AppId={{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
; تثبيت سريع في AppData\Local مثل Kairos و Discord بدون طلب صلاحيات أدمن (UAC)
PrivilegesRequired=lowest
DefaultDirName={localappdata}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableWelcomePage=no
DisableProgramGroupPage=yes
AllowNoIcons=yes
ShowLanguageDialog=yes
OutputDir=installer_output
OutputBaseFilename=ClipTap-Setup-v{#MyAppVersion}
SetupIconFile={#MyAppIcon}
UninstallDisplayIcon={app}\{#MyAppIcon}
Compression=lzma2/ultra64
SolidCompression=yes
; ثيم داكن أصلي بنفس أسلوب Kairos (Inno Setup 6.6+)
WizardStyle=modern dark
MinVersion=10.0

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "arabic"; MessagesFile: "compiler:Languages\Arabic.isl"
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "french"; MessagesFile: "compiler:Languages\French.isl"
Name: "german"; MessagesFile: "compiler:Languages\German.isl"
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "portuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "italian"; MessagesFile: "compiler:Languages\Italian.isl"
Name: "japanese"; MessagesFile: "compiler:Languages\Japanese.isl"
Name: "korean"; MessagesFile: "compiler:Languages\Korean.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
; نسخ ملفات التطبيق المبنية مع استبعاد أي ملفات شخصية (كوكيز أو إعدادات)
Source: "dist\ClipTap\*"; DestDir: "{app}"; Excludes: "cookies.txt,config.json,history.json"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "logo80.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppIcon}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppIcon}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
