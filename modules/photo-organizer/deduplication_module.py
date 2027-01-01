"""
Image deduplication module for the Inventory Image Cleaner
Uses perceptual hashing to identify duplicate images
"""

import os
import hashlib
from pathlib import Path
from PIL import Image
import imagehash
from typing import List, Dict, Tuple


class DeduplicationModule:
    def __init__(self, config_manager):
        self.config = config_manager
        self.hash_algorithm = config_manager.get('deduplication.algorithm', 'phash')
        self.threshold = config_manager.get('deduplication.threshold', 0.95)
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
        Find perceptual duplicates based on image content

        Args:
            image_paths: List of image file paths

        Returns:
            Dictionary mapping primary image path to list of similar images
        """
        image_hashes = {}

        # Calculate hashes for all images
        for path in image_paths:
            img_hash = self.calculate_hash(path)
            if img_hash is not None:
                image_hashes[path] = img_hash

        # Find similar images
        duplicates = {}
        processed = set()

        for path1, hash1 in image_hashes.items():
            if path1 in processed:
                continue

            similar_images = []
            for path2, hash2 in image_hashes.items():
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

    def find_duplicates(self, directory: str, recursive: bool = True,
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