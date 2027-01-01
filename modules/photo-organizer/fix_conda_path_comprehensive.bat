@echo off
echo Scanning your system to detect and fix PATH for conda/Miniconda...

set "CONDA_BASE="
set "FOUND_CONDA="

echo Searching for Miniconda/Anaconda installations...

REM Search in common user locations
if exist "C:\Users\%USERNAME%\miniconda3\condabin\conda.bat" (
    set "CONDA_BASE=C:\Users\%USERNAME%\miniconda3"
    set "FOUND_CONDA=1"
    goto :found
)
if exist "C:\Users\%USERNAME%\anaconda3\condabin\conda.bat" (
    set "CONDA_BASE=C:\Users\%USERNAME%\anaconda3"
    set "FOUND_CONDA=1"
    goto :found
)

REM Search in ProgramData
if exist "C:\ProgramData\Miniconda3\condabin\conda.bat" (
    set "CONDA_BASE=C:\ProgramData\Miniconda3"
    set "FOUND_CONDA=1"
    goto :found
)
if exist "C:\ProgramData\Anaconda3\condabin\conda.bat" (
    set "CONDA_BASE=C:\ProgramData\Anaconda3"
    set "FOUND_CONDA=1"
    goto :found
)

REM Search in root directories
if exist "C:\miniconda3\condabin\conda.bat" (
    set "CONDA_BASE=C:\miniconda3"
    set "FOUND_CONDA=1"
    goto :found
)
if exist "C:\anaconda3\condabin\conda.bat" (
    set "CONDA_BASE=C:\anaconda3"
    set "FOUND_CONDA=1"
    goto :found
)

REM Search for other drives
for %%d in (D E F G H I J K L M N O P Q R S T U V W X Y Z) do (
    if exist "%%d:\Users\%USERNAME%\miniconda3\condabin\conda.bat" (
        set "CONDA_BASE=%%d:\Users\%USERNAME%\miniconda3"
        set "FOUND_CONDA=1"
        goto :found
    )
    if exist "%%d:\ProgramData\Miniconda3\condabin\conda.bat" (
        set "CONDA_BASE=%%d:\ProgramData\Miniconda3"
        set "FOUND_CONDA=1"
        goto :found
    )
    if exist "%%d:\miniconda3\condabin\conda.bat" (
        set "CONDA_BASE=%%d:\miniconda3"
        set "FOUND_CONDA=1"
        goto :found
    )
)

REM If specific path not found, use where command to find conda
where conda >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo conda is already in PATH!
    echo.
    conda --version
    echo.
    echo PATH is already configured correctly for conda.
    pause
    exit /b 0
)

if not defined FOUND_CONDA (
    REM Last resort: search through registry for conda installation
    echo Searching Windows registry for conda installation...
    reg query "HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall" /s /f "Miniconda" >nul 2>&1
    if %ERRORLEVEL% EQU 0 (
        echo Found Miniconda in registry. Please reinstall or repair your Miniconda installation.
        echo.
        echo Visit: https://docs.anaconda.com/free/miniconda/miniconda-install/
        echo To reinstall Miniconda with PATH option enabled.
        pause
        exit /b 1
    )
    
    reg query "HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall" /s /f "Anaconda" >nul 2>&1
    if %ERRORLEVEL% EQU 0 (
        echo Found Anaconda in registry. Please reinstall or repair your Anaconda installation.
        echo.
        echo Visit: https://docs.anaconda.com/free/anaconda/install/
        echo To reinstall Anaconda with PATH option enabled.
        pause
        exit /b 1
    )
    
    echo.
    echo ERROR: Could not find conda/Miniconda installation on your system.
    echo.
    echo Please try one of the following:
    echo 1. Run this script from the Anaconda/Miniconda Prompt (if available)
    echo 2. Reinstall Miniconda/Anaconda with the "Add to PATH" option checked
    echo 3. Manually add the condabin folder to your PATH environment variable
    echo    (usually C:\Users\YourUsername\miniconda3\condabin or similar)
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
    
    REM Update PATH for current session
    set "PATH=%CONDA_BIN%;%PATH%"
    
    REM Update system PATH permanently using PowerShell
    echo Adding conda to your system PATH...
    powershell -Command "[Environment]::SetEnvironmentVariable('PATH', [Environment]::GetEnvironmentVariable('PATH', 'User') + ';%CONDA_BIN%', 'User')"
    
    echo.
    echo Successfully added conda to PATH!
    echo.
    echo Path added:
    echo   %CONDA_BIN%
    echo.
    echo Please restart your command prompt or open a new one to use conda.
    echo.
    REM Briefly test if conda is accessible (though it might not work in current session)
    echo Testing if conda command is available...
    call "%CONDA_BIN%\conda.bat" --version >nul 2>&1
    if %ERRORLEVEL% EQU 0 (
        echo Success! Conda is now available in this session.
        echo.
        echo To activate conda for future command prompts, please restart your terminal.
    ) else (
        echo Conda is added to PATH but will be available after restarting your command prompt.
        echo Please open a new command prompt window to use conda.
    )
)

echo.
pause