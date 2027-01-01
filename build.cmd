@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "PY=upstream\tools\python\python.exe"
if exist "%PY%" goto run
for /f "delims=" %%P in ('where.exe python.exe 2^>nul ^| findstr.exe /i /v "\\WindowsApps\\"') do (
  "%%P" -B -c "import sys; sys.exit(sys.version_info < (3,11))" 2>nul
  if not errorlevel 1 (
    set "PY=%%P"
    goto run
  )
)
echo Python 3.11+ is required. No compatible Python was found.
if /i "%~1"=="--check" goto check_failed
choice /M "Download portable Python 3.13.12 x64 from www.python.org into upstream\tools"
if errorlevel 2 goto failed
powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'; $dir='upstream\tools\python'; $zip='upstream\tools\python-3.13.12.zip'; New-Item -ItemType Directory -Force 'upstream\tools' | Out-Null; if (Test-Path $dir) {throw 'Please check existing local python folder'}; Invoke-WebRequest -UseBasicParsing 'https://www.python.org/ftp/python/3.13.12/python-3.13.12-embed-amd64.zip' -OutFile $zip; if ((Get-FileHash $zip -Algorithm SHA256).Hash -ne '76f238f606250c87c6beac75dccd35ee99070a13490555936abb6cb64ecce3d0') {throw 'Python checksum mismatch'}; Expand-Archive -LiteralPath $zip -DestinationPath $dir; Add-Content -Encoding Ascii -LiteralPath ($dir+'\python313._pth') -Value ([Environment]::NewLine+'..\..\..')"
if errorlevel 1 goto failed
:run
if /i "%~1"=="--check" goto check
"%PY%" -B -X utf8 build.py --wizard
if errorlevel 1 goto failed
popd
pause
exit /b 0
:failed
popd
pause
exit /b 1
:check
"%PY%" -B -X utf8 build.py --check
if errorlevel 1 goto check_failed
popd
exit /b 0
:check_failed
popd
exit /b 1
