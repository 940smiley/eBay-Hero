@echo off
echo Creating a version of the auto-tagging module that works without heavy dependencies...

REM Backup the original file
echo Backing up original auto_tagging.py...
if exist "auto_tagging.py" (
    copy "auto_tagging.py" "auto_tagging_original.py" >nul
    echo Original auto_tagging.py backed up to auto_tagging_original.py
) else (
    echo No original auto_tagging.py found to backup
)

REM Copy the fallback version
echo Replacing auto_tagging.py with fallback version...
copy "auto_tagging_fallback.py" "auto_tagging.py" >nul

if %ERRORLEVEL% EQU 0 (
    echo.
    echo Successfully replaced auto_tagging.py with fallback version.
    echo The application will now run without heavy AI dependencies.
    echo Auto-tagging will be skipped but other features will work normally.
    echo.
    echo You can now run the application with: python main.py
) else (
    echo.
    echo Error occurred while replacing the file.
)

echo.
pause