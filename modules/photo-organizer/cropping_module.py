"""
Intelligent cropping module for the Inventory Image Cleaner
Automatically crops images to focus on the main subject
"""

import cv2
import numpy as np
from PIL import Image
import os
from typing import Optional, Tuple, List
import math


class CroppingModule:
    def __init__(self, config_manager):
        self.config = config_manager
        self.cropping_enabled = config_manager.get('cropping.enabled', True)
        self.aspect_ratio = config_manager.get('cropping.aspect_ratio', 'free')
        self.padding = config_manager.get('cropping.padding', 10)
        # Limit max workers for i7-4770 to avoid overloading
        self.max_workers = min(4, config_manager.get('cropping.max_workers', 4))
        self.ratio_values = {
            '1:1': (1, 1),
            '4:3': (4, 3),
            '16:9': (16, 9),
            '3:2': (3, 2)
        }

    def calculate_target_dimensions(self, width: int, height: int) -> Tuple[int, int]:
        """
        Calculate target dimensions based on aspect ratio

        Args:
            width: Original image width
            height: Original image height

        Returns:
            Tuple of (target_width, target_height)
        """
        if self.aspect_ratio == 'free':
            return width, height

        if self.aspect_ratio in self.ratio_values:
            target_w, target_h = self.ratio_values[self.aspect_ratio]
            # Maintain the aspect ratio while fitting within original dimensions
            scale_w = width / target_w
            scale_h = height / target_h
            scale = min(scale_w, scale_h)

            new_w = int(target_w * scale)
            new_h = int(target_h * scale)

            return new_w, new_h

        # Default to original dimensions
        return width, height

    def detect_main_subject(self, image_path: str) -> Tuple[int, int, int, int]:
        """
        Detect the main subject in the image and return bounding box

        Args:
            image_path: Path to the image file

        Returns:
            Tuple of (x, y, width, height) for the main subject bounding box
        """
        # Load the image - ensure path is properly formatted
        import os
        img = cv2.imread(os.path.normpath(image_path))
        if img is None:
            # Try to handle potential path encoding issues
            # First, attempt to open with PIL to verify the file exists and is readable
            try:
                with Image.open(image_path) as test_img:
                    # If PIL can open it, there might be an encoding issue for cv2
                    # Convert to a temp path with proper encoding
                    import tempfile
                    with tempfile.NamedTemporaryFile(suffix=os.path.splitext(image_path)[1], delete=False) as tmp:
                        temp_path = tmp.name
                    # Save using PIL to ensure compatibility
                    with Image.open(image_path) as original_img:
                        original_img.save(temp_path)
                    img = cv2.imread(temp_path)
                    os.unlink(temp_path)  # Clean up temp file
                    if img is not None:
                        return self._detect_main_subject_from_cv2(img)
            except Exception:
                pass

            raise ValueError(f"Could not load image {image_path}")

        return self._detect_main_subject_from_cv2(cv2.imread(os.path.normpath(image_path)))

    def _detect_main_subject_from_cv2(self, img) -> Tuple[int, int, int, int]:
        """
        Internal method to detect main subject from a cv2 image object

        Args:
            img: OpenCV image object

        Returns:
            Tuple of (x, y, width, height) for the main subject bounding box
        """
        height, width = img.shape[:2]

        # Convert to grayscale for processing
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # Use a combination of techniques to detect the main subject

        # 1. Try to find contours (for solid objects)
        _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        # Find the largest contour
        if contours:
            largest_contour = max(contours, key=cv2.contourArea)
            x, y, w, h = cv2.boundingRect(largest_contour)

            # Add padding
            x = max(0, x - self.padding)
            y = max(0, y - self.padding)
            w = min(width - x, w + 2 * self.padding)
            h = min(height - y, h + 2 * self.padding)

            return x, y, w, h

        # 2. If no contours found, use edge detection
        edges = cv2.Canny(gray, 50, 150)
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        if contours:
            largest_contour = max(contours, key=cv2.contourArea)
            x, y, w, h = cv2.boundingRect(largest_contour)

            # Add padding
            x = max(0, x - self.padding)
            y = max(0, y - self.padding)
            w = min(width - x, w + 2 * self.padding)
            h = min(height - y, h + 2 * self.padding)

            return x, y, w, h

        # 3. If still no contours found, return the whole image with some margin
        margin = min(width, height) // 10  # 10% margin
        x = margin
        y = margin
        w = width - 2 * margin
        h = height - 2 * margin

        return x, y, w, h

    def apply_aspect_ratio(self, x: int, y: int, w: int, h: int, orig_width: int, orig_height: int) -> Tuple[int, int, int, int]:
        """
        Adjust the crop rectangle to match the target aspect ratio

        Args:
            x, y, w, h: Original crop rectangle
            orig_width, orig_height: Dimensions of the original image

        Returns:
            Adjusted crop rectangle (x, y, w, h)
        """
        if self.aspect_ratio == 'free':
            return x, y, w, h

        if self.aspect_ratio not in self.ratio_values:
            return x, y, w, h

        target_ratio = self.ratio_values[self.aspect_ratio]
        target_w_ratio, target_h_ratio = target_ratio

        # Calculate the target aspect ratio
        target_ratio_val = target_w_ratio / target_h_ratio
        current_ratio = w / h

        if current_ratio > target_ratio_val:
            # Too wide - adjust width
            new_w = int(h * target_ratio_val)
            new_x = x + (w - new_w) // 2
            return new_x, y, new_w, h
        else:
            # Too tall - adjust height
            new_h = int(w / target_ratio_val)
            new_y = y + (h - new_h) // 2
            return x, new_y, w, new_h

    def process_single(self, input_path: str, output_path: Optional[str] = None) -> str:
        """
        Crop an image to focus on the main subject

        Args:
            input_path: Path to input image
            output_path: Path for output image (if None, creates a new file with '_cropped' suffix)

        Returns:
            Path to cropped image
        """
        if not self.cropping_enabled:
            return input_path

        try:
            # Set default output path if not provided
            if output_path is None:
                name, ext = os.path.splitext(input_path)
                output_path = f"{name}_cropped{ext}"

            # Detect main subject
            x, y, w, h = self.detect_main_subject(input_path)

            # Get original image dimensions
            with Image.open(input_path) as img:
                orig_width, orig_height = img.size

            # Apply aspect ratio constraints
            x, y, w, h = self.apply_aspect_ratio(x, y, w, h, orig_width, orig_height)

            # Ensure the crop rectangle is within image bounds
            x = max(0, x)
            y = max(0, y)
            w = min(orig_width - x, w)
            h = min(orig_height - y, h)

            # Perform the crop
            with Image.open(input_path) as img:
                cropped_img = img.crop((x, y, x + w, y + h))

                # Save the cropped image
                cropped_img.save(output_path, optimize=True, quality=95)

            return output_path
        except Exception as e:
            print(f"Error cropping image {input_path}: {e}")
            # Return the original path if processing fails
            return input_path if output_path is None else output_path

    def process_batch(self, image_paths: List[str], progress_callback=None) -> List[str]:
        """
        Crop multiple images with optimized processing for i7-4770

        Args:
            image_paths: List of image paths to crop
            progress_callback: Optional callback function to report progress

        Returns:
            List of paths to cropped images
        """
        import concurrent.futures

        processed_paths = []

        # Process in parallel with limited workers to optimize for i7-4770
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all tasks
            future_to_original = {
                executor.submit(self.process_single, path): path
                for path in image_paths
            }

            # Collect results in order of input to maintain sequence
            results_map = {}
            completed = 0
            for future in concurrent.futures.as_completed(future_to_original):
                original_path = future_to_original[future]
                try:
                    result_path = future.result(timeout=60)  # 1-minute timeout per image
                    results_map[original_path] = result_path
                    completed += 1
                    if progress_callback:
                        progress_callback(completed, len(image_paths), "Cropping")
                except concurrent.futures.TimeoutError:
                    print(f"Cropping timed out for {original_path}")
                    # Use original path if timeout occurs
                    results_map[original_path] = original_path
                    completed += 1
                    if progress_callback:
                        progress_callback(completed, len(image_paths), "Cropping")
                except Exception as e:
                    print(f"Error in cropping for {original_path}: {e}")
                    # Use original path if error occurs
                    results_map[original_path] = original_path
                    completed += 1
                    if progress_callback:
                        progress_callback(completed, len(image_paths), "Cropping")

            # Return results in the same order as input
            for path in image_paths:
                processed_paths.append(results_map[path])

        return processed_paths