@echo off
echo Detecting Python installation on your system...

set "PYTHON_FOUND="
set "PYTHON_PATH="

REM Check common Python installation paths
for %%d in (C D E F G H I J K L M N O P Q R S T U V W X Y Z) do (
    if exist "%%d:\Users\%USERNAME%\AppData\Local\Programs\Python\Python314\python.exe" (
        set "PYTHON_PATH=%%d:\Users\%USERNAME%\AppData\Local\Programs\Python\Python314"
        set "PYTHON_FOUND=1"
        goto :found_python
    )
    if exist "%%d:\Users\%USERNAME%\AppData\Local\Programs\Python\Python314-32\python.exe" (
        set "PYTHON_PATH=%%d:\Users\%USERNAME%\AppData\Local\Programs\Python\Python314-32"
        set "PYTHON_FOUND=1"
        goto :found_python
    )
    if exist "%%d:\Python314\python.exe" (
        set "PYTHON_PATH=%%d:\Python314"
        set "PYTHON_FOUND=1"
        goto :found_python  
    )
    if exist "%%d:\Python314-32\python.exe" (
        set "PYTHON_PATH=%%d:\Python314-32"
        set "PYTHON_FOUND=1"
        goto :found_python
    )
    for /d %%u in ("%%d:\Users\*") do (
        if exist "%%u\AppData\Local\Programs\Python\Python314\python.exe" (
            set "PYTHON_PATH=%%u\AppData\Local\Programs\Python\Python314"
            set "PYTHON_FOUND=1"
            goto :found_python
        )
    )
)

REM If not found in common locations, do a more thorough search
if not defined PYTHON_FOUND (
    echo Scanning for Python 3.14 installation (this may take a while)...
    for /f "delims=" %%i in ('dir /s /b /ad "python.exe" 2^>nul') do (
        set "FULLPATH=%%i"
        call :check_python_version
        if defined PYTHON_FOUND goto :found_python
    )
)

if not defined PYTHON_FOUND (
    echo.
    echo ERROR: Could not find Python 3.14 installation on your system.
    echo Please ensure Python 3.14 is installed, then run this script again.
    pause
    exit /b 1
)

:found_python
if defined PYTHON_FOUND (
    echo Found Python installation at: %PYTHON_PATH%
    echo.
    
    REM Add Python paths to system PATH
    echo Updating system PATH...
    set "PYTHON_SCRIPTS=%PYTHON_PATH%\Scripts"
    
    REM Update PATH for current session
    set "PATH=%PYTHON_PATH%;%PYTHON_SCRIPTS%;%PATH%"
    
    REM Update system PATH permanently using PowerShell
    powershell -Command "Set-ItemProperty -Path 'Registry::HKEY_CURRENT_USER\Environment' -Name PATH -Value \"$(Get-ItemProperty -Path 'Registry::HKEY_CURRENT_USER\Environment' -Name PATH).Value;%PYTHON_PATH%;%PYTHON_SCRIPTS%\""
    
    echo.
    echo Successfully added Python to PATH!
    echo.
    echo Paths added:
    echo   %PYTHON_PATH%
    echo   %PYTHON_SCRIPTS%
    echo.
    echo Please restart your command prompt or open a new one to use Python.
    echo.
    echo Testing Python availability...
    python --version
    if %ERRORLEVEL% EQU 0 (
        echo Success! Python is now available from the command line.
    ) else (
        echo Warning: Python may not be available yet. Please restart your command prompt.
    )
)

echo.
pause
exit /b 0

:check_python_version
REM Check if this Python executable is version 3.14
for /f "usebackq tokens=*" %%v in (`"%%f" --version 2^>nul`) do (
    set "VER_OUTPUT=%%v"
    if "x!VER_OUTPUT:Python 3.14=!" neq "x!VER_OUTPUT!" (
        set "PYTHON_PATH=%%~dpf.."
        set "PYTHON_FOUND=1"
    )
)
exit /b 0