"""
HEIC to JPG conversion module for the Inventory Image Cleaner
Converts HEIC images to JPG format for processing compatibility
"""

import os
from PIL import Image
from pathlib import Path
import pillow_heif
from typing import List, Tuple


class HeicConverter:
    """Module for converting HEIC images to JPG format"""
    
    def __init__(self):
        # Register HEIF plugin with Pillow
        pillow_heif.register_heif_opener()
    
    def convert_single_heic_to_jpg(self, heic_path: str, output_path: str = None) -> str:
        """
        Convert a single HEIC image to JPG format
        
        Args:
            heic_path: Path to the HEIC file
            output_path: Output path for the JPG file (if None, uses same name with .jpg extension)
        
        Returns:
            Path to the converted JPG file
        """
        if not os.path.exists(heic_path):
            raise FileNotFoundError(f"HEIC file not found: {heic_path}")
        
        if output_path is None:
            output_path = str(Path(heic_path).with_suffix('.jpg'))
        
        try:
            # Open the HEIC image
            heic_image = Image.open(heic_path)
            
            # Convert to RGB if necessary (HEIF images might be in different color modes)
            if heic_image.mode in ('RGBA', 'P'):
                heic_image = heic_image.convert('RGB')
            
            # Save as JPG
            heic_image.save(output_path, 'JPEG', quality=95, optimize=True)
            
            return output_path
        except Exception as e:
            raise Exception(f"Error converting {heic_path} to JPG: {str(e)}")
    
    def batch_convert_heic_to_jpg(self, heic_paths: List[str], output_dir: str = None) -> List[Tuple[str, str, bool]]:
        """
        Batch convert multiple HEIC images to JPG format
        
        Args:
            heic_paths: List of HEIC file paths to convert
            output_dir: Directory to save the converted JPG files (if None, saves in same locations)
        
        Returns:
            List of tuples (input_path, output_path, success)
        """
        results = []
        
        for heic_path in heic_paths:
            try:
                if output_dir:
                    filename = os.path.splitext(os.path.basename(heic_path))[0] + '.jpg'
                    output_path = os.path.join(output_dir, filename)
                else:
                    output_path = str(Path(heic_path).with_suffix('.jpg'))
                
                converted_path = self.convert_single_heic_to_jpg(heic_path, output_path)
                results.append((heic_path, converted_path, True))
            except Exception as e:
                results.append((heic_path, "", False))
        
        return results
    
    def convert_directory(self, directory: str, recursive: bool = True) -> List[Tuple[str, str, bool]]:
        """
        Convert all HEIC files in a directory to JPG format
        
        Args:
            directory: Directory to search for HEIC files
            recursive: Whether to search subdirectories
        
        Returns:
            List of tuples (input_path, output_path, success)
        """
        heic_extensions = {'.heic', '.heif', '.hif'}
        heic_files = []
        
        if recursive:
            for root, dirs, files in os.walk(directory):
                for file in files:
                    if Path(file).suffix.lower() in heic_extensions:
                        heic_files.append(os.path.join(root, file))
        else:
            for file in os.listdir(directory):
                if Path(file).suffix.lower() in heic_extensions:
                    heic_files.append(os.path.join(directory, file))
        
        return self.batch_convert_heic_to_jpg(heic_files)
    
    def is_heic_file(self, file_path: str) -> bool:
        """Check if a file is a HEIC file based on extension"""
        return Path(file_path).suffix.lower() in {'.heic', '.heif', '.hif'}
    
    def get_converted_path(self, heic_path: str) -> str:
        """Get the expected JPG path for a HEIC file"""
        return str(Path(heic_path).with_suffix('.jpg'))