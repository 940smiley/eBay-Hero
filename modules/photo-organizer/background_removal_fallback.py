"""
Background removal module for the Inventory Image Cleaner
Fallback version that gracefully handles missing onnxruntime
"""

def remove_background(input_path: str, output_path: str = None):
    # Placeholder function that does nothing
    print(f"Background removal skipped for {input_path} (onnxruntime not available)")
    return input_path  # Return original path

def batch_remove_background(image_paths: list, progress_callback=None) -> list:
    # Placeholder function that returns original paths
    processed_paths = []
    for i, path in enumerate(image_paths):
        processed_paths.append(path)  # Return original path
        if progress_callback:
            progress_callback(i + 1, len(image_paths))
    print("Background removal skipped (onnxruntime not available)")
    return processed_paths