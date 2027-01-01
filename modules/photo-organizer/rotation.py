"""
Image rotation module for the Inventory Image Cleaner
Handles automatic image rotation based on EXIF data or AI detection
"""

import cv2
import numpy as np
from PIL import Image, ExifTags
from typing import Tuple, Optional


class ImageRotator:
    def __init__(self, rotation_enabled: bool = True, method: str = "auto"):
        """
        Initialize the image rotator
        
        Args:
            rotation_enabled: Whether automatic rotation is enabled
            method: Rotation method ('auto', 'exif', 'angle_detection')
        """
        self.rotation_enabled = rotation_enabled
        self.method = method
    
    def rotate_image(self, image_path: str, output_path: Optional[str] = None) -> str:
        """
        Rotate an image based on the selected method
        
        Args:
            image_path: Path to input image
            output_path: Path for output image (if None, overwrites input)
            
        Returns:
            Path to rotated image
        """
        if not self.rotation_enabled:
            return image_path
        
        if self.method == "exif":
            return self._rotate_by_exif(image_path, output_path)
        elif self.method == "angle_detection":
            return self._rotate_by_angle_detection(image_path, output_path)
        else:  # auto
            return self._rotate_auto(image_path, output_path)
    
    def _rotate_by_exif(self, image_path: str, output_path: Optional[str] = None) -> str:
        """
        Rotate image based on EXIF orientation data
        
        Args:
            image_path: Path to input image
            output_path: Path for output image (if None, overwrites input)
            
        Returns:
            Path to rotated image
        """
        try:
            # Open image and get EXIF data
            img = Image.open(image_path)
            exif_data = img._getexif()
            
            if exif_data is not None:
                # Map EXIF orientation to rotation angles
                orientation = None
                for tag, value in exif_data.items():
                    if ExifTags.TAGS.get(tag) == 'Orientation':
                        orientation = value
                        break
                
                # Rotate based on EXIF orientation
                if orientation == 3:
                    img = img.rotate(180, expand=True)
                elif orientation == 6:
                    img = img.rotate(270, expand=True)
                elif orientation == 8:
                    img = img.rotate(90, expand=True)
            
            # Save the rotated image
            output = output_path if output_path else image_path
            img.save(output, optimize=True, quality=95)
            return output
            
        except Exception as e:
            print(f"Error rotating image by EXIF: {e}")
            return image_path  # Return original if rotation fails
    
    def _rotate_by_angle_detection(self, image_path: str, output_path: Optional[str] = None) -> str:
        """
        Rotate image by detecting the correct orientation using computer vision
        
        Args:
            image_path: Path to input image
            output_path: Path for output image (if None, overwrites input)
            
        Returns:
            Path to rotated image
        """
        try:
            # Read image with OpenCV
            img = cv2.imread(image_path)
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # Try to detect text lines or common horizontal/vertical features
            # that might indicate the correct orientation
            
            # Detect edges
            edges = cv2.Canny(gray, 50, 150, apertureSize=3)
            
            # Detect lines using Hough transformation
            lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=100, 
                                   minLineLength=100, maxLineGap=10)
            
            angles = []
            if lines is not None:
                for line in lines:
                    x1, y1, x2, y2 = line[0]
                    angle = np.arctan2(y2 - y1, x2 - x1) * 180 / np.pi
                    # Normalize angle to 0-180 range
                    if angle < 0:
                        angle += 180
                    angles.append(angle)
            
            # Calculate the dominant angle
            if angles:
                # Group angles that are approximately the same
                grouped_angles = {}
                for angle in angles:
                    # Group angles in 10-degree bins
                    bin_angle = round(angle / 10) * 10
                    if bin_angle not in grouped_angles:
                        grouped_angles[bin_angle] = 0
                    grouped_angles[bin_angle] += 1
                
                # Find the most common angle group
                dominant_angle = max(grouped_angles, key=grouped_angles.get)
                
                # Determine rotation needed
                rotation_angle = 0
                if 80 <= dominant_angle <= 100:  # Close to 90 degrees
                    rotation_angle = 90
                elif 170 <= dominant_angle or dominant_angle <= 10:  # Close to 0 or 180 degrees
                    rotation_angle = 0  # Already correct or 180, check if 180 needs correction
                
                # Rotate the image
                if rotation_angle != 0:
                    img_pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
                    img_pil = img_pil.rotate(-rotation_angle, expand=True)
                    
                    output = output_path if output_path else image_path
                    img_pil.save(output, optimize=True, quality=95)
                    return output
            
            # If no clear angle detected, return original
            output = output_path if output_path else image_path
            if output != image_path:
                Image.open(image_path).save(output)
            return output
            
        except Exception as e:
            print(f"Error detecting rotation angle: {e}")
            return image_path  # Return original if rotation fails
    
    def _rotate_auto(self, image_path: str, output_path: Optional[str] = None) -> str:
        """
        Automatically rotate image using EXIF first, then angle detection as fallback
        
        Args:
            image_path: Path to input image
            output_path: Path for output image (if None, overwrites input)
            
        Returns:
            Path to rotated image
        """
        # First try EXIF rotation
        result = self._rotate_by_exif(image_path, output_path)
        
        # If EXIF didn't find orientation or didn't rotate, try angle detection
        if result == image_path:
            result = self._rotate_by_angle_detection(image_path, output_path)
        
        return result
    
    def batch_rotate(self, image_paths: list, progress_callback=None) -> list:
        """
        Rotate multiple images
        
        Args:
            image_paths: List of image paths to rotate
            progress_callback: Optional callback function to report progress
            
        Returns:
            List of paths to rotated images
        """
        rotated_paths = []
        for i, path in enumerate(image_paths):
            rotated_path = self.rotate_image(path)
            rotated_paths.append(rotated_path)
            
            if progress_callback:
                progress_callback(i + 1, len(image_paths))
        
        return rotated_paths