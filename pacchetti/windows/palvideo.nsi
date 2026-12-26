Unicode true
!include MUI2.nsh
Name "PalVideo"
OutFile "${OUT}"
InstallDir "$LOCALAPPDATA\Programs\PalVideo"
RequestExecutionLevel user
SetCompressor /SOLID lzma
!define MUI_ICON "${ICONA}"
!define MUI_UNICON "${ICONA}"
!define CHIAVE "Software\Microsoft\Windows\CurrentVersion\Uninstall\PalVideo"
!define MUI_FINISHPAGE_RUN "$INSTDIR\PalVideo.exe"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"
!insertmacro MUI_LANGUAGE "Italian"
LangString Aperto ${LANG_ENGLISH} "PalVideo is open. Close it and try again."
LangString Aperto ${LANG_ITALIAN} "PalVideo è aperto. Chiudilo e riprova."

; Windows non lascia scrivere su un programma in esecuzione: si controlla prima di toccare i file.
!macro Controlla
  IfFileExists "$INSTDIR\python\pythonw.exe" 0 +7
  ClearErrors
  FileOpen $1 "$INSTDIR\python\pythonw.exe" a
  IfErrors 0 +3
  MessageBox MB_ICONSTOP "$(Aperto)" /SD IDOK
  Abort
  FileClose $1
!macroend
; Solo le cartelle e i file messi dall'installatore.
!macro Togli
  RMDir /r "$INSTDIR\python"
  RMDir /r "$INSTDIR\librerie"
  RMDir /r "$INSTDIR\bin"
  RMDir /r "$INSTDIR\__pycache__"
  Delete "$INSTDIR\PalVideo.exe"
  Delete "$INSTDIR\launcher"
  Delete "$INSTDIR\palvideo.py"
  Delete "$INSTDIR\account.py"
  Delete "$INSTDIR\accessi.py"
  Delete "$INSTDIR\accesso.py"
  Delete "$INSTDIR\motore.py"
  Delete "$INSTDIR\impostazioni.py"
  Delete "$INSTDIR\spunta.svg"
  Delete "$INSTDIR\lingue.py"
  Delete "$INSTDIR\commenti.py"
  Delete "$INSTDIR\leggi_yt.py"
  Delete "$INSTDIR\README.txt"
  Delete "$INSTDIR\comandi.lua"
  Delete "$INSTDIR\tasti.conf"
  Delete "$INSTDIR\icona.svg"
  Delete "$INSTDIR\freccia.svg"
  Delete "$INSTDIR\LEGGIMI.txt"
  Delete "$INSTDIR\LICENZE.txt"
!macroend

Section
  !insertmacro Controlla
  !insertmacro Togli
  SetOutPath "$INSTDIR"
  File /r "${SRC}/*"
  WriteUninstaller "$INSTDIR\disinstalla.exe"
  CreateShortcut "$SMPROGRAMS\PalVideo.lnk" "$INSTDIR\PalVideo.exe"
  WriteRegStr HKCU "${CHIAVE}" "DisplayName" "PalVideo"
  WriteRegStr HKCU "${CHIAVE}" "DisplayVersion" "${VERSIONE}"
  WriteRegStr HKCU "${CHIAVE}" "DisplayIcon" "$INSTDIR\PalVideo.exe"
  WriteRegStr HKCU "${CHIAVE}" "UninstallString" '"$INSTDIR\disinstalla.exe"'
  WriteRegDWORD HKCU "${CHIAVE}" "NoModify" 1
  WriteRegDWORD HKCU "${CHIAVE}" "NoRepair" 1
SectionEnd

Section "Uninstall"
  !insertmacro Controlla
  !insertmacro Togli
  Delete "$INSTDIR\disinstalla.exe"
  RMDir "$INSTDIR"
  Delete "$SMPROGRAMS\PalVideo.lnk"
  DeleteRegKey HKCU "${CHIAVE}"
SectionEnd
