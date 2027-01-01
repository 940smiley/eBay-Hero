"""
Background removal module for the Inventory Image Cleaner
Uses multiple methods for background removal with fallbacks
"""

import os
from typing import Optional, List
from PIL import Image
import numpy as np
import cv2


class BackgroundRemovalModule:
    def __init__(self, config_manager):
        self.config = config_manager
        self.bg_removal_enabled = config_manager.get('background_removal.enabled', True)
        self.method = config_manager.get('background_removal.method', 'rembg')
        # Limit max workers for i7-4770 to avoid overloading
        self.max_workers = min(4, config_manager.get('background_removal.max_workers', 4))

        # Try to initialize the selected method
        self._initialize_method()

    def _initialize_method(self):
        """Initialize the background removal method based on config"""
        if self.method == 'rembg':
            try:
                from rembg import remove
                self.remove_func = remove
                self.rembg_available = True
            except ImportError:
                print("rembg not available, falling back to OpenCV method")
                self.method = 'opencv'
                self.rembg_available = False
        else:
            self.rembg_available = False

        if self.method == 'opencv':
            # OpenCV method is always available if cv2 is imported
            self.rembg_available = False
    
    def _remove_background_rembg(self, input_path: str, output_path: str) -> bool:
        """Remove background using rembg library"""
        if not self.rembg_available:
            return False
        
        try:
            from rembg import remove
            with open(input_path, 'rb') as input_file:
                input_bytes = input_file.read()
            
            output_bytes = remove(input_bytes)
            
            with open(output_path, 'wb') as output_file:
                output_file.write(output_bytes)
            
            return True
        except Exception as e:
            print(f"Error removing background with rembg: {e}")
            return False
    
    def _remove_background_cv2(self, input_path: str, output_path: str) -> bool:
        """Remove background using OpenCV methods"""
        try:
            # Read the image
            img = cv2.imread(input_path)
            if img is None:
                raise ValueError(f"Could not load image {input_path}")
            
            # Create a mask using GrabCut algorithm
            height, width = img.shape[:2]
            mask = np.zeros((height, width), np.uint8)
            
            # Define a rectangle that includes the foreground object
            # For now, we'll use the entire image minus a margin as the foreground
            margin = min(width, height) // 10
            rect = (margin, margin, width - 2*margin, height - 2*margin)
            
            # Initialize background and foreground models
            bgdModel = np.zeros((1, 65), np.float64)
            fgdModel = np.zeros((1, 65), np.float64)
            
            # Apply GrabCut
            cv2.grabCut(img, mask, rect, bgdModel, fgdModel, 5, cv2.GC_INIT_WITH_RECT)
            
            # Create mask where sure and probable foreground are set to 1, else 0
            mask2 = np.where((mask == 2) | (mask == 0), 0, 1).astype('uint8')
            
            # Apply mask to image
            img[:, :, 0] = img[:, :, 0] * mask2  # B channel
            img[:, :, 1] = img[:, :, 1] * mask2  # G channel
            img[:, :, 2] = img[:, :, 2] * mask2  # R channel
            
            # Create alpha channel based on mask
            alpha = mask2 * 255
            img_bgra = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)
            img_bgra[:, :, 3] = alpha
            
            # Save the result
            cv2.imwrite(output_path, img_bgra)
            return True
        except Exception as e:
            print(f"Error removing background with OpenCV: {e}")
            return False
    
    def process_single(self, input_path: str, output_path: str) -> str:
        """
        Remove background from a single image

        Args:
            input_path: Path to input image
            output_path: Path for output image

        Returns:
            Path to image with background removed
        """
        if not self.bg_removal_enabled:
            # If background removal is disabled, just copy the original
            import shutil
            shutil.copy2(input_path, output_path)
            return output_path

        success = False
        
        if self.method == 'rembg' and self.rembg_available:
            success = self._remove_background_rembg(input_path, output_path)
        
        if not success and self.method in ['opencv', 'rembg']:
            # Fallback to OpenCV if rembg fails or isn't available
            success = self._remove_background_cv2(input_path, output_path)
        
        if not success:
            # If all methods fail, copy the original image
            import shutil
            shutil.copy2(input_path, output_path)

        return output_path

    def process_with_brush_selection(self, parent, image_path: str, callback):
        """
        Open interactive brush tool for background removal

        Args:
            parent: Parent window for the tool
            image_path: Path to the image to process
            callback: Callback function when processing completes
        """
        try:
            from interactive_bg_removal import BrushBasedBackgroundRemoval
            removal_tool = BrushBasedBackgroundRemoval(self.config)
            removal_tool.open_interactive_tool(parent, image_path, callback)
        except ImportError as e:
            # Handle the case where interactive tool is not available
            callback(False, f"Interactive background removal tool not available: {str(e)}")

    def process_batch(self, image_paths: List[str], output_path_dir: Optional[str] = None) -> List[str]:
        """
        Remove background from multiple images with optimized processing for i7-4770

        Args:
            image_paths: List of image paths to process
            output_path_dir: Directory to save processed images (if None, overwrite originals)

        Returns:
            List of paths to processed images
        """
        import concurrent.futures
        from typing import Tuple

        processed_paths = []

        # Prepare tasks
        tasks = []
        for path in image_paths:
            if output_path_dir:
                # Generate output path in the specified directory
                filename = os.path.basename(path)
                name, ext = os.path.splitext(filename)
                output_path = os.path.join(output_path_dir, f"{name}_bg_removed{ext}")
            else:
                # Process in place
                output_path = path
            tasks.append((path, output_path))

        # Process in parallel with limited workers to optimize for i7-4770
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all tasks
            future_to_original = {
                executor.submit(self.process_single, task[0], task[1]): task[0]
                for task in tasks
            }

            # Collect results in order of input to maintain sequence
            results_map = {}
            for future in concurrent.futures.as_completed(future_to_original):
                original_path = future_to_original[future]
                try:
                    result_path = future.result(timeout=120)  # 2-minute timeout per image
                    results_map[original_path] = result_path
                except concurrent.futures.TimeoutError:
                    print(f"Background removal timed out for {original_path}")
                    # Use original path if timeout occurs
                    results_map[original_path] = original_path
                except Exception as e:
                    print(f"Error in background removal for {original_path}: {e}")
                    # Use original path if error occurs
                    results_map[original_path] = original_path

            # Return results in the same order as input
            for original_path, _ in tasks:
                processed_paths.append(results_map[original_path])

        return processed_paths


class OpenCVBackgroundRemovalModule:
    """Fallback class that only uses OpenCV for background removal"""
    
    def __init__(self, config_manager):
        self.config = config_manager
        self.bg_removal_enabled = config_manager.get('background_removal.enabled', True)
    
    def process_single(self, input_path: str, output_path: str) -> str:
        """
        Remove background using OpenCV methods
        """
        if not self.bg_removal_enabled:
            # If background removal is disabled, just copy the original
            import shutil
            shutil.copy2(input_path, output_path)
            return output_path

        try:
            # Read the image
            img = cv2.imread(input_path)
            if img is None:
                raise ValueError(f"Could not load image {input_path}")
            
            # Create a mask using GrabCut algorithm
            height, width = img.shape[:2]
            mask = np.zeros((height, width), np.uint8)
            
            # Define a rectangle that includes the foreground object
            # For now, we'll use the entire image minus a margin as the foreground
            margin = min(width, height) // 10
            rect = (margin, margin, width - 2*margin, height - 2*margin)
            
            # Initialize background and foreground models
            bgdModel = np.zeros((1, 65), np.float64)
            fgdModel = np.zeros((1, 65), np.float64)
            
            # Apply GrabCut
            cv2.grabCut(img, mask, rect, bgdModel, fgdModel, 5, cv2.GC_INIT_WITH_RECT)
            
            # Create mask where sure and probable foreground are set to 1, else 0
            mask2 = np.where((mask == 2) | (mask == 0), 0, 1).astype('uint8')
            
            # Apply mask to image
            img[:, :, 0] = img[:, :, 0] * mask2  # B channel
            img[:, :, 1] = img[:, :, 1] * mask2  # G channel
            img[:, :, 2] = img[:, :, 2] * mask2  # R channel
            
            # Create alpha channel based on mask
            alpha = mask2 * 255
            img_bgra = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)
            img_bgra[:, :, 3] = alpha
            
            # Save the result
            cv2.imwrite(output_path, img_bgra)
            return output_path
        except Exception as e:
            print(f"Error removing background with OpenCV: {e}")
            # If processing fails, copy the original image
            import shutil
            shutil.copy2(input_path, output_path)
            return output_path

    def process_batch(self, image_paths: List[str], output_path_dir: Optional[str] = None) -> List[str]:
        """
        Remove background from multiple images using OpenCV
        """
        processed_paths = []
        
        for i, path in enumerate(image_paths):
            if output_path_dir:
                # Generate output path in the specified directory
                filename = os.path.basename(path)
                name, ext = os.path.splitext(filename)
                output_path = os.path.join(output_path_dir, f"{name}_bg_removed{ext}")
            else:
                # Process in place
                output_path = path
            
            result_path = self.process_single(path, output_path)
            processed_paths.append(result_path)
        
        return processed_paths