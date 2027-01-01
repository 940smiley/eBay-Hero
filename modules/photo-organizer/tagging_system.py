"""
Tag management system for the Inventory Image Cleaner
Handles assigning tags to images and managing tag-based directory organization
"""

import os
import json
import hashlib
from typing import Dict, List, Tuple
from pathlib import Path


class TagManager:
    """Manages image tagging and tag-based directory organization"""
    
    def __init__(self, base_directory: str = None):
        self.base_directory = base_directory or ""
        self.tag_file = os.path.join(self.base_directory, ".image_tags.json") if self.base_directory else ".image_tags.json"
        self.tags_data = self._load_tags()
    
    def _load_tags(self) -> Dict[str, List[str]]:
        """Load existing tags from the tags file"""
        if os.path.exists(self.tag_file):
            try:
                with open(self.tag_file, 'r') as f:
                    return json.load(f)
            except (json.JSONDecodeError, FileNotFoundError):
                return {}
        return {}
    
    def _save_tags(self):
        """Save tags to the tags file"""
        try:
            with open(self.tag_file, 'w') as f:
                json.dump(self.tags_data, f, indent=2)
        except Exception as e:
            print(f"Error saving tags: {e}")
    
    def _get_file_hash(self, file_path: str) -> str:
        """Generate a hash for a file to use as a unique identifier"""
        with open(file_path, 'rb') as f:
            file_content = f.read()
            return hashlib.md5(file_content).hexdigest()
    
    def assign_tag(self, image_path: str, tag: str) -> bool:
        """Assign a tag to an image"""
        try:
            file_hash = self._get_file_hash(image_path)
            if file_hash not in self.tags_data:
                self.tags_data[file_hash] = []
            
            # Add tag if it's not already assigned
            if tag not in self.tags_data[file_hash]:
                self.tags_data[file_hash].append(tag)
                self._save_tags()
                return True
            return True  # Already assigned
        except Exception as e:
            print(f"Error assigning tag to {image_path}: {e}")
            return False
    
    def assign_tags(self, image_paths: List[str], tags: List[str]) -> bool:
        """Assign multiple tags to multiple images"""
        success = True
        for img_path in image_paths:
            for tag in tags:
                if not self.assign_tag(img_path, tag):
                    success = False
        return success
    
    def get_tags_for_image(self, image_path: str) -> List[str]:
        """Get all tags assigned to an image"""
        try:
            file_hash = self._get_file_hash(image_path)
            return self.tags_data.get(file_hash, [])
        except Exception:
            return []
    
    def get_images_for_tag(self, tag: str) -> List[str]:
        """Get all images that have a specific tag"""
        matching_images = []
        for file_hash, tags in self.tags_data.items():
            if tag in tags:
                # Note: This is limited since we're only storing hashes, not paths
                # We would need to maintain a reverse mapping to retrieve full paths
                pass
        return matching_images
    
    def remove_tag(self, image_path: str, tag: str) -> bool:
        """Remove a tag from an image"""
        try:
            file_hash = self._get_file_hash(image_path)
            if file_hash in self.tags_data and tag in self.tags_data[file_hash]:
                self.tags_data[file_hash].remove(tag)
                self._save_tags()
                return True
            return True  # Tag wasn't assigned anyway
        except Exception as e:
            print(f"Error removing tag from {image_path}: {e}")
            return False
    
    def get_all_tags(self) -> List[str]:
        """Get all unique tags in the system"""
        all_tags = set()
        for tags in self.tags_data.values():
            all_tags.update(tags)
        return list(all_tags)
    
    def get_tag_statistics(self) -> Dict[str, int]:
        """Get statistics on tag usage"""
        stats = {}
        for tags in self.tags_data.values():
            for tag in tags:
                stats[tag] = stats.get(tag, 0) + 1
        return stats


class TagBasedDirectoryManager:
    """Manages directory organization based on tags"""
    
    def __init__(self, base_directory: str):
        self.base_directory = base_directory
        self.tag_manager = TagManager(base_directory)
    
    def organize_by_tag(self, images_and_tags: List[Tuple[str, str]]) -> bool:
        """Organize images into tag-based directories"""
        success = True
        
        for image_path, tag in images_and_tags:
            if not self._move_to_tag_directory(image_path, tag):
                success = False
        
        return success
    
    def _move_to_tag_directory(self, image_path: str, tag: str) -> bool:
        """Move an image to a directory named after its tag"""
        try:
            # Create tag directory
            tag_dir = os.path.join(self.base_directory, tag)
            os.makedirs(tag_dir, exist_ok=True)
            
            # Get the filename and create destination path
            filename = os.path.basename(image_path)
            dest_path = os.path.join(tag_dir, filename)
            
            # If file with same name exists, add a number
            counter = 1
            original_dest_path = dest_path
            while os.path.exists(dest_path):
                name, ext = os.path.splitext(original_dest_path)
                dest_path = f"{name}_{counter}{ext}"
                counter += 1
            
            # Copy the file to the tag directory (don't move, keep original)
            import shutil
            shutil.copy2(image_path, dest_path)
            
            # Assign tag to the image in the tag manager
            self.tag_manager.assign_tag(image_path, tag)
            
            return True
        except Exception as e:
            print(f"Error organizing {image_path} by tag {tag}: {e}")
            return False
    
    def get_tag_directories(self) -> List[str]:
        """Get list of tag-based directories"""
        directories = []
        for item in os.listdir(self.base_directory):
            item_path = os.path.join(self.base_directory, item)
            if os.path.isdir(item_path) and item in self.tag_manager.get_all_tags():
                directories.append(item_path)
        return directories


class TaggingSystem:
    """Main tagging system that combines tag management and directory organization"""
    
    def __init__(self, base_directory: str = None):
        self.tag_manager = TagManager(base_directory)
        if base_directory:
            self.directory_manager = TagBasedDirectoryManager(base_directory)
        else:
            self.directory_manager = None
    
    def assign_tag_to_images(self, image_paths: List[str], tag: str) -> bool:
        """Assign a tag to multiple images and organize them in tag-based directories"""
        success = True
        
        # Assign tags to images
        for img_path in image_paths:
            if not self.tag_manager.assign_tag(img_path, tag):
                success = False
        
        # If directory manager exists, also organize in directories
        if self.directory_manager:
            for img_path in image_paths:
                if not self.directory_manager._move_to_tag_directory(img_path, tag):
                    success = False
        
        return success
    
    def get_image_tags(self, image_path: str) -> List[str]:
        """Get tags for a specific image"""
        return self.tag_manager.get_tags_for_image(image_path)
    
    def get_all_tags(self) -> List[str]:
        """Get all tags in the system"""
        return self.tag_manager.get_all_tags()
    
    def get_tag_statistics(self) -> Dict[str, int]:
        """Get tag usage statistics"""
        return self.tag_manager.get_tag_statistics()


# Example usage
if __name__ == "__main__":
    # Example usage
    tag_system = TaggingSystem("./test_images")
    
    # Assign tag to images
    images = ["image1.jpg", "image2.png"]
    tag_system.assign_tag_to_images(images, "product_photos")
    
    # Get tags for an image
    tags = tag_system.get_image_tags("image1.jpg")
    print(f"Tags for image1.jpg: {tags}")
    
    # Get all tags in the system
    all_tags = tag_system.get_all_tags()
    print(f"All tags: {all_tags}")
    
    # Get tag statistics
    stats = tag_system.get_tag_statistics()
    print(f"Tag statistics: {stats}")