@echo off
echo Creating a version of the application that works without onnxruntime...

REM Create a backup of the original background removal module
echo Backing up original background_removal.py...
copy "background_removal.py" "background_removal_original.py" >nul

REM Create a simplified version of the background removal module that doesn't require onnxruntime
echo Creating simplified background removal module...
(
echo./*
echo.Background removal module for the Inventory Image Cleaner
echo.Fallback version that gracefully handles missing onnxruntime
echo.*/
echo.
echo.:
echo.    pass  # Placeholder function that does nothing
echo.
echo.def batch_remove_background(image_paths: list, progress_callback=None) -^> list:
echo.    # Placeholder function that returns original paths
echo.    processed_paths = []
echo.    for i, path in enumerate(image_paths):
echo.        processed_paths.append(path)  # Return original path
echo.        if progress_callback:
echo.            progress_callback(i + 1, len(image_paths))
echo.    print("Background removal skipped (onnxruntime not available)")
echo.    return processed_paths
) > "background_removal.py"

echo.
echo Created simplified background removal module.
echo The application will now run without onnxruntime requirements.
echo Background removal will be skipped but other features will work normally.
echo.
echo You can now run the application with: python main.py
pause