@echo off
REM Installation script for Inventory Image Cleaner

echo Installing required Python packages...
pip install -r requirements.txt

echo.
echo Installation complete! You may see some warnings during installation, which is normal.
echo If you encounter errors, please read the README.md file for troubleshooting tips.
echo.
echo To run the application:
echo   python main.py
echo.
pause