"""
Image deduplication module for the Inventory Image Cleaner
Uses perceptual hashing to identify 100% duplicate images
"""

import os
import hashlib
from pathlib import Path
from PIL import Image
import imagehash
from typing import List, Dict, Tuple


class ImageDeduplicator:
    def __init__(self, hash_algorithm: str = "phash", threshold: float = 0.95,
                 max_workers: int = 4, chunk_size: int = 10):
        """
        Initialize the deduplicator with optimizations for i7-4770

        Args:
            hash_algorithm: Hashing algorithm to use ('phash', 'ahash', 'dhash', 'chash', 'whash')
            threshold: Similarity threshold for considering images as duplicates (0.0-1.0)
            max_workers: Maximum number of worker threads (optimized for i7-4770)
            chunk_size: Size of image chunks to process at once
        """
        self.hash_algorithm = hash_algorithm
        self.threshold = threshold
        self.max_workers = min(max_workers, 4)  # Limit for i7-4770
        self.chunk_size = chunk_size
        self.hash_func = self._get_hash_function()
        
    def _get_hash_function(self):
        """Get the appropriate hash function based on the algorithm"""
        if self.hash_algorithm == "phash":
            return imagehash.phash
        elif self.hash_algorithm == "ahash":
            return imagehash.average_hash
        elif self.hash_algorithm == "dhash":
            return imagehash.dhash
        elif self.hash_algorithm == "chash":
            return imagehash.colorhash
        elif self.hash_algorithm == "whash":
            return imagehash.whash
        else:
            # Default to phash
            return imagehash.phash
    
    def calculate_hash(self, image_path: str) -> imagehash.ImageHash:
        """
        Calculate the hash for an image
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Image hash
        """
        try:
            with Image.open(image_path) as img:
                return self.hash_func(img)
        except Exception as e:
            print(f"Error calculating hash for {image_path}: {e}")
            return None
    
    def calculate_file_hash(self, file_path: str) -> str:
        """
        Calculate MD5 hash of file contents for exact duplicate detection
        
        Args:
            file_path: Path to the file
            
        Returns:
            MD5 hash of the file
        """
        try:
            with open(file_path, "rb") as f:
                file_hash = hashlib.md5()
                while chunk := f.read(8192):
                    file_hash.update(chunk)
            return file_hash.hexdigest()
        except Exception as e:
            print(f"Error calculating file hash for {file_path}: {e}")
            return None
    
    def find_exact_duplicates(self, image_paths: List[str]) -> Dict[str, List[str]]:
        """
        Find exact duplicate images based on file content
        
        Args:
            image_paths: List of image file paths
            
        Returns:
            Dictionary mapping hash to list of file paths with that hash
        """
        hash_to_paths = {}
        
        for path in image_paths:
            file_hash = self.calculate_file_hash(path)
            if file_hash:
                if file_hash not in hash_to_paths:
                    hash_to_paths[file_hash] = []
                hash_to_paths[file_hash].append(path)
        
        # Filter to only include hashes that appear more than once
        return {h: paths for h, paths in hash_to_paths.items() if len(paths) > 1}
    
    def find_perceptual_duplicates(self, image_paths: List[str]) -> Dict[str, List[str]]:
        """
        Find perceptual duplicates based on image content with optimized processing for i7-4770

        Args:
            image_paths: List of image file paths

        Returns:
            Dictionary mapping primary image path to list of similar images
        """
        import concurrent.futures
        from typing import Tuple

        # Calculate hashes for all images using parallel processing
        image_hashes = {}

        # Process in chunks to manage memory efficiently
        for i in range(0, len(image_paths), self.chunk_size):
            chunk = image_paths[i:i + self.chunk_size]

            with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                # Submit hash calculation tasks
                future_to_path = {
                    executor.submit(self.calculate_hash, path): path
                    for path in chunk
                }

                # Collect results
                for future in concurrent.futures.as_completed(future_to_path):
                    path = future_to_path[future]
                    try:
                        img_hash = future.result(timeout=30)  # 30 second timeout per hash
                        if img_hash is not None:
                            image_hashes[path] = img_hash
                    except concurrent.futures.TimeoutError:
                        print(f"Hash calculation timed out for {path}")
                    except Exception as e:
                        print(f"Error calculating hash for {path}: {e}")

        # Find similar images using optimized comparison
        duplicates = {}
        processed = set()

        # Convert to list for indexing
        hash_items = list(image_hashes.items())
        total_items = len(hash_items)

        # Process in chunks to manage memory for large image sets
        for start_idx in range(0, total_items, self.chunk_size):
            end_idx = min(start_idx + self.chunk_size, total_items)
            current_chunk = hash_items[start_idx:end_idx]

            for path1, hash1 in current_chunk:
                if path1 in processed:
                    continue

                similar_images = []
                # Only compare with items not yet processed
                for j in range(start_idx, total_items):
                    path2, hash2 = hash_items[j]
                    if path1 == path2 or path2 in processed:
                        continue

                    # Calculate similarity (0.0 to 1.0)
                    similarity = self._calculate_similarity(hash1, hash2)

                    if similarity >= self.threshold:
                        similar_images.append(path2)
                        processed.add(path2)

                if similar_images:
                    duplicates[path1] = similar_images
                    processed.add(path1)

        return duplicates
    
    def _calculate_similarity(self, hash1: imagehash.ImageHash, hash2: imagehash.ImageHash) -> float:
        """
        Calculate similarity between two image hashes
        
        Args:
            hash1, hash2: Image hashes to compare
            
        Returns:
            Similarity score (0.0 to 1.0)
        """
        # Calculate Hamming distance
        distance = hash1 - hash2
        # Convert to similarity (0.0 = completely different, 1.0 = identical)
        # Maximum possible distance is hash size (all bits different)
        max_distance = len(hash1.hash) ** 2  # hash is 2D array
        if max_distance == 0:
            return 1.0  # If hash size is 0, they're identical
        
        return 1.0 - (distance / max_distance)
    
    def remove_duplicates(self, duplicate_groups: Dict[str, List[str]], 
                         strategy: str = "keep_first") -> List[str]:
        """
        Remove duplicate images based on the specified strategy
        
        Args:
            duplicate_groups: Dictionary of duplicate groups
            strategy: Strategy to use ('keep_first', 'keep_last', 'keep_best_quality')
            
        Returns:
            List of deleted file paths
        """
        deleted_files = []
        
        for primary_path, duplicate_paths in duplicate_groups.items():
            all_duplicates = [primary_path] + duplicate_paths
            files_to_delete = []
            
            if strategy == "keep_first":
                files_to_delete = all_duplicates[1:]
            elif strategy == "keep_last":
                files_to_delete = all_duplicates[:-1]
            elif strategy == "keep_best_quality":
                files_to_delete = self._select_best_quality(all_duplicates, primary_path)
            else:
                # Default to keeping first
                files_to_delete = all_duplicates[1:]
            
            for file_path in files_to_delete:
                try:
                    os.remove(file_path)
                    deleted_files.append(file_path)
                    print(f"Deleted duplicate: {file_path}")
                except Exception as e:
                    print(f"Error deleting file {file_path}: {e}")
        
        return deleted_files
    
    def _select_best_quality(self, file_paths: List[str], primary_path: str) -> List[str]:
        """
        Select the best quality image from a group of duplicates
        
        Args:
            file_paths: List of duplicate file paths
            primary_path: The original primary path
            
        Returns:
            List of files to delete (keep the best quality one)
        """
        # Calculate file sizes to determine quality (larger files usually better quality)
        file_sizes = []
        for path in file_paths:
            try:
                size = os.path.getsize(path)
                file_sizes.append((path, size))
            except:
                file_sizes.append((path, 0))  # Assign 0 if can't get size
        
        # Sort by size (largest first)
        file_sizes.sort(key=lambda x: x[1], reverse=True)
        
        # Keep the largest file (best quality), delete others
        best_quality_path = file_sizes[0][0]
        return [path for path in file_paths if path != best_quality_path]
    
    def deduplicate_directory(self, directory: str, recursive: bool = True, 
                             strategy: str = "keep_first") -> Tuple[List[str], List[str]]:
        """
        Deduplicate images in a directory
        
        Args:
            directory: Directory to scan for duplicates
            recursive: Whether to scan subdirectories
            strategy: Strategy for removing duplicates
            
        Returns:
            Tuple of (deleted_files, duplicate_groups)
        """
        # Find all image files in the directory
        image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp', '.gif'}
        image_paths = []
        
        if recursive:
            for root, dirs, files in os.walk(directory):
                for file in files:
                    if Path(file).suffix.lower() in image_extensions:
                        image_paths.append(os.path.join(root, file))
        else:
            for file in os.listdir(directory):
                if Path(file).suffix.lower() in image_extensions:
                    image_paths.append(os.path.join(directory, file))
        
        # Find exact duplicates first (faster)
        exact_duplicates = self.find_exact_duplicates(image_paths)
        
        # Find perceptual duplicates for remaining images
        all_duplicate_paths = set()
        for group in exact_duplicates.values():
            all_duplicate_paths.update(group)
        
        remaining_paths = [p for p in image_paths if p not in all_duplicate_paths]
        perceptual_duplicates = self.find_perceptual_duplicates(remaining_paths)
        
        # Combine results
        all_duplicates = {**exact_duplicates, **perceptual_duplicates}
        
        # Remove duplicates based on strategy
        deleted_files = self.remove_duplicates(all_duplicates, strategy)
        
        return deleted_files, list(all_duplicates.keys())