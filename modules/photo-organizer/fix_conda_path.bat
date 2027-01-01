@echo off
echo Detecting conda/Miniconda installation on your system...

set "CONDA_BASE="
set "FOUND_CONDA="

REM Check common installation paths
for %%d in (C D E F G H I J K L M N O P Q R S T U V W X Y Z) do (
    if exist "%%d:\Users\%USERNAME%\miniconda3\condabin\conda.bat" (
        set "CONDA_BASE=%%d:\Users\%USERNAME%\miniconda3"
        set "FOUND_CONDA=1"
        goto :found
    )
    if exist "%%d:\Users\%USERNAME%\anaconda3\condabin\conda.bat" (
        set "CONDA_BASE=%%d:\Users\%USERNAME%\anaconda3"
        set "FOUND_CONDA=1"
        goto :found
    )
    if exist "%%d:\ProgramData\Miniconda3\condabin\conda.bat" (
        set "CONDA_BASE=%%d:\ProgramData\Miniconda3"
        set "FOUND_CONDA=1"
        goto :found
    )
    if exist "%%d:\ProgramData\Anaconda3\condabin\conda.bat" (
        set "CONDA_BASE=%%d:\ProgramData\Anaconda3"
        set "FOUND_CONDA=1"
        goto :found
    )
    if exist "%%d:\miniconda3\condabin\conda.bat" (
        set "CONDA_BASE=%%d:\miniconda3"
        set "FOUND_CONDA=1"
        goto :found
    )
    if exist "%%d:\anaconda3\condabin\conda.bat" (
        set "CONDA_BASE=%%d:\anaconda3"
        set "FOUND_CONDA=1"
        goto :found
    )
    for /d %%u in ("%%d:\Users\*") do (
        if exist "%%u\miniconda3\condabin\conda.bat" (
            set "CONDA_BASE=%%u\miniconda3"
            set "FOUND_CONDA=1"
            goto :found
        )
        if exist "%%u\anaconda3\condabin\conda.bat" (
            set "CONDA_BASE=%%u\anaconda3"
            set "FOUND_CONDA=1"
            goto :found
        )
    )
)

REM If not found in common locations, do a more thorough search
if not defined FOUND_CONDA (
    echo Scanning entire system for conda installation (this may take a while)...
    for /f "delims=" %%i in ('dir /s /b /ad "condabin\conda.bat" 2^>nul') do (
        set "FULLPATH=%%i"
        call :extract_base_path
        if defined FOUND_CONDA goto :found
    )
)

if not defined FOUND_CONDA (
    echo.
    echo ERROR: Could not find conda/Miniconda installation on your system.
    echo Please ensure conda is installed, then run this script again.
    echo.
    echo If conda is installed but not detected:
    echo 1. Manually run the Anaconda/Miniconda Prompt as Administrator
    echo 2. Or reinstall conda to a standard location
    pause
    exit /b 1
)

:found
if defined FOUND_CONDA (
    echo Found conda installation at: %CONDA_BASE%
    echo.
    
    REM Add conda paths to system PATH
    echo Updating system PATH...
    set "CONDA_BIN=%CONDA_BASE%\condabin"
    set "CONDA_PYTHON=%CONDA_BASE%"
    set "CONDA_SCRIPTS=%CONDA_BASE%\Scripts"
    set "CONDA_LIB=%CONDA_BASE%\Library\bin"
    
    REM Update PATH for current session
    set "PATH=%CONDA_BIN%;%CONDA_PYTHON%;%CONDA_SCRIPTS%;%CONDA_LIB%;%PATH%"
    
    REM Update system PATH permanently using PowerShell
    powershell -Command "Set-ItemProperty -Path 'Registry::HKEY_CURRENT_USER\Environment' -Name PATH -Value \"$(Get-ItemProperty -Path 'Registry::HKEY_CURRENT_USER\Environment' -Name PATH).Value;%CONDA_BIN%;%CONDA_PYTHON%;%CONDA_SCRIPTS%;%CONDA_LIB%\""
    
    echo.
    echo Successfully added conda to PATH!
    echo.
    echo Paths added:
    echo   %CONDA_BIN%
    echo   %CONDA_PYTHON%
    echo   %CONDA_SCRIPTS%
    echo   %CONDA_LIB%
    echo.
    echo Please restart your command prompt or open a new one to use conda.
    echo.
    echo Testing conda availability...
    conda --version
    if %ERRORLEVEL% EQU 0 (
        echo Success! Conda is now available from the command line.
    ) else (
        echo Warning: Conda may not be available yet. Please restart your command prompt.
    )
)

echo.
pause
exit /b 0

:extract_base_path
REM Extract the base path from the full path to conda.bat
for %%f in ("%FULLPATH%") do set "CONDA_BASE=%%~dpf.."
set "FOUND_CONDA=1"
exit /b 0