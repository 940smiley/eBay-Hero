"""
Tagging module for the Inventory Image Cleaner
Generates tags for images based on content with support for custom annotations
"""

import os
from typing import List, Optional
from PIL import Image
import json


class TaggingModule:
    def __init__(self, config_manager):
        self.config = config_manager
        self.enabled = config_manager.get('tagging.enabled', False)
        self.method = config_manager.get('tagging.method', 'similarity')
        self.similarity_threshold = config_manager.get('tagging.similarity_threshold', 0.7)

        # Try to initialize tagging capabilities
        self._initialize_tagging()

    def _initialize_tagging(self):
        """Initialize the tagging system"""
        try:
            # Try to import and setup sentence transformers
            from sentence_transformers import util
            self.sentence_transformers_available = True
        except ImportError:
            print("Sentence transformers not available for tagging")
            self.sentence_transformers_available = False

        try:
            # Try to import transformers
            from transformers import pipeline
            self.transformers_available = True
        except ImportError:
            print("Transformers not available for tagging")
            self.transformers_available = False

        # If no tagging method is available, disable the module
        if not (self.sentence_transformers_available or self.transformers_available):
            self.enabled = False
            print("Tagging disabled due to missing dependencies")

    def tag(self, image_path: str) -> List[str]:
        """
        Generate tags for an image with consideration for custom annotations

        Args:
            image_path: Path to the image file

        Returns:
            List of tags
        """
        if not self.enabled:
            return ["tagging_disabled"]

        if not os.path.exists(image_path):
            return [f"file_not_found_{os.path.basename(image_path)}"]

        try:
            tags = []

            # Check for custom annotations
            annotation_file = self._get_annotation_file_path(image_path)
            custom_annotations = []

            if os.path.exists(annotation_file):
                with open(annotation_file, 'r') as f:
                    annotation_data = json.load(f)
                    custom_annotations = annotation_data.get("annotations", [])

            # Add tags from custom annotations
            if custom_annotations:
                for ann in custom_annotations:
                    label = ann.get("label", "object")
                    # Normalize the label for use as a tag
                    tag = label.replace(' ', '_').replace('/', '_').replace('-', '_').lower()
                    if tag and tag not in tags:
                        tags.append(tag)

            if self.transformers_available:
                # Use transformers for image classification to generate additional tags
                from transformers import pipeline

                # Initialize the image classification pipeline
                classifier = pipeline("image-classification",
                                    model="google/vit-base-patch16-224")

                # Load and process the image
                image = Image.open(image_path)
                results = classifier(image)

                # Extract top labels as tags (with score > threshold)
                for item in results:
                    if item['score'] >= self.similarity_threshold:
                        # Clean up the label for use as a tag
                        tag = item['label'].replace(' ', '_').replace('/', '_').replace('-', '_').lower()
                        if tag and tag not in tags:
                            tags.append(tag)

            # Return up to 10 tags
            return tags[:10]

        except Exception as e:
            print(f"Error in tagging: {e}")
            return ["tagging_error"]

        return ["no_tags_generated"]

    def batch_tag(self, image_paths: List[str], progress_callback=None) -> List[List[str]]:
        """
        Generate tags for multiple images

        Args:
            image_paths: List of image paths to tag
            progress_callback: Optional callback function to report progress

        Returns:
            List of tag lists for each image
        """
        all_tags = []
        for i, path in enumerate(image_paths):
            tags = self.tag(path)
            all_tags.append(tags)

            if progress_callback:
                progress_callback(i + 1, len(image_paths), "Tagging")

        return all_tags

    def _get_annotation_file_path(self, image_path: str) -> str:
        """Get the annotation file path for an image"""
        base_name, _ = os.path.splitext(image_path)
        return f"{base_name}_annotations.json"


class FallbackTaggingModule:
    """Fallback module when tagging dependencies are not available"""

    def __init__(self, config_manager):
        self.config = config_manager
        self.enabled = config_manager.get('tagging.enabled', False)

    def tag(self, image_path: str) -> List[str]:
        """Fallback tagging that returns basic file information with annotation support"""
        if not self.enabled:
            return ["tagging_disabled"]

        try:
            # Extract basic information from filename and path
            filename = os.path.basename(image_path)
            name, ext = os.path.splitext(filename)

            # Basic tags based on file properties
            tags = ["inventory", "image"]

            # Add extension as a tag
            tags.append(ext[1:].lower())  # Remove the dot from extension

            # Try to extract additional info from filename
            if 'product' in name.lower():
                tags.append('product')
            if 'item' in name.lower():
                tags.append('item')
            if 'photo' in name.lower():
                tags.append('photo')

            # Check for custom annotations
            base_name, _ = os.path.splitext(image_path)
            annotation_file = f"{base_name}_annotations.json"

            if os.path.exists(annotation_file):
                try:
                    with open(annotation_file, 'r') as f:
                        annotation_data = json.load(f)
                        custom_annotations = annotation_data.get("annotations", [])

                        # Add labels from annotations as tags
                        for ann in custom_annotations:
                            label = ann.get("label", "object")
                            tag = label.replace(' ', '_').replace('/', '_').replace('-', '_').lower()
                            if tag and tag not in tags:
                                tags.append(tag)
                except:
                    pass

            return tags
        except Exception as e:
            return ["tagging_error"]

    def batch_tag(self, image_paths: List[str], progress_callback=None) -> List[List[str]]:
        """Fallback batch tagging"""
        all_tags = []
        for i, path in enumerate(image_paths):
            tags = self.tag(path)
            all_tags.append(tags)

            if progress_callback:
                progress_callback(i + 1, len(image_paths), "Tagging")

        return all_tags