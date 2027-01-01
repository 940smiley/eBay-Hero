@echo off
REM Batch script to run the inventory processing pipeline
REM This script will process images from D:\C&D PHOTOS\Inventory-PHOTOS to H:\INVENTORY

echo Starting Recovered Treasures Inventory Pipeline...
echo Source: D:\C&D PHOTOS\Inventory-PHOTOS
echo Destination: H:\INVENTORY

REM Activate conda environment if needed
call D:\C&D PHOTOS\Inventory-PHOTOS\clean-up-inventory-images-directory\fix_conda_path_comprehensive.bat

REM Run the main pipeline
python D:\C&D PHOTOS\Inventory-PHOTOS\clean-up-inventory-images-directory\main_pipeline.py

echo.
echo Pipeline execution completed.
pause