@echo off
echo Attempting to install onnxruntime for Python 3.14...

REM First try with pip
echo Attempting pip installation of onnxruntime...
pip install onnxruntime

if %ERRORLEVEL% EQU 0 (
    echo.
    echo Success! onnxruntime installed successfully.
) else (
    echo.
    echo Pip installation failed. Let's try alternative approaches...
    echo.
    
    REM Try installing onnxruntime from a specific wheel if available
    echo Trying to download and install onnxruntime wheel manually...
    echo You can try downloading a Python 3.14 compatible wheel from:
    echo https://github.com/microsoft/onnxruntime/releases
    echo.
    echo Or try these alternatives:
    echo 1. Install Python 3.11 or 3.12 which have better package support
    echo 2. Use conda: conda install -c conda-forge onnxruntime
    echo.
    echo The application will still work without onnxruntime, but background removal may not function.
    echo Press any key to continue...
    pause
)

echo.
echo Installation attempt complete.
pause