"""
Background removal module for the Inventory Image Cleaner
Uses rembg library to remove backgrounds from images
"""

import os
import numpy as np
import cv2
from PIL import Image
import rembg
from typing import Optional


class BackgroundRemover:
    def __init__(self, model: str = "u2net", post_process: bool = True):
        """
        Initialize the background remover
        
        Args:
            model: Model to use for background removal ('u2net', 'u2netp', 'u2net_human_seg', 'silueta', 'isnet-general-use', 'isnet-anime')
            post_process: Whether to apply post-processing to clean up the mask
        """
        self.model = model
        self.post_process = post_process
        self.session = rembg.new_session(model)
    
    def remove_background(self, input_path: str, output_path: Optional[str] = None) -> str:
        """
        Remove background from an image
        
        Args:
            input_path: Path to input image
            output_path: Path for output image (if None, creates a new file with '_no_bg' suffix)
            
        Returns:
            Path to image with background removed
        """
        try:
            # Set default output path if not provided
            if output_path is None:
                name, ext = os.path.splitext(input_path)
                output_path = f"{name}_no_bg{ext}"
            
            # Open and process the image
            with Image.open(input_path) as img:
                # Convert to RGB if necessary (RGBA would have transparency)
                if img.mode in ('RGBA', 'LA'):
                    rgb_img = Image.new('RGB', img.size, (255, 255, 255))
                    rgb_img.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                else:
                    rgb_img = img.convert('RGB')
                
                # Use rembg to remove background
                output_array = rembg.remove(
                    rgb_img,
                    session=self.session,
                    post_process=self.post_process
                )
                
                # Convert back to PIL Image
                output_img = Image.fromarray(output_array)
                
                # Save the image with transparency (PNG format)
                if output_path.lower().endswith(('.jpg', '.jpeg')):
                    # If output is JPEG, convert to PNG to preserve transparency
                    output_path = output_path.rsplit('.', 1)[0] + '.png'
                
                output_img.save(output_path, optimize=True, quality=95)
                
            return output_path
        except Exception as e:
            print(f"Error removing background from {input_path}: {e}")
            # Return the original path if processing fails
            return input_path if output_path is None else output_path
    
    def batch_remove_background(self, image_paths: list, progress_callback=None) -> list:
        """
        Remove background from multiple images
        
        Args:
            image_paths: List of image paths to process
            progress_callback: Optional callback function to report progress
            
        Returns:
            List of paths to images with backgrounds removed
        """
        processed_paths = []
        for i, path in enumerate(image_paths):
            output_path = self.remove_background(path)
            processed_paths.append(output_path)
            
            if progress_callback:
                progress_callback(i + 1, len(image_paths))
        
        return processed_paths