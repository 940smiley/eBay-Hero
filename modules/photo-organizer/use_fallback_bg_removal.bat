@echo off
echo Creating a version of the application that works without onnxruntime...

REM Backup the original file
echo Backing up original background_removal.py...
if exist "background_removal.py" (
    copy "background_removal.py" "background_removal_original.py" >nul
    echo Original background_removal.py backed up to background_removal_original.py
) else (
    echo No original background_removal.py found to backup
)

REM Copy the fallback version
echo Replacing background_removal.py with fallback version...
copy "background_removal_fallback.py" "background_removal.py" >nul

if %ERRORLEVEL% EQU 0 (
    echo.
    echo Successfully replaced background_removal.py with fallback version.
    echo The application will now run without onnxruntime requirements.
    echo Background removal will be skipped but other features will work normally.
    echo.
    echo You can now run the application with: python main.py
) else (
    echo.
    echo Error occurred while replacing the file.
)

echo.
pause