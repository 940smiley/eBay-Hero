"""
AI-based auto-tagging module for the Inventory Image Cleaner
Learns from user examples to automatically tag inventory photos
"""

import os
import numpy as np
from PIL import Image
from sentence_transformers import SentenceTransformer
from sklearn.cluster import KMeans
from sklearn.metrics.pairwise import cosine_similarity
from transformers import CLIPProcessor, CLIPModel
import torch
import pickle
from typing import List, Dict, Optional


class AutoTagger:
    def __init__(self, model_name: str = 'openai/clip-vit-base-patch32', tagging_method: str = 'similarity',
                 similarity_threshold: float = 0.7):
        """
        Initialize the auto-tagger using CLIP model for image-text similarity

        Args:
            model_name: Name of the CLIP model to use
            tagging_method: Method for tagging ('similarity', 'classification', 'clustering')
            similarity_threshold: Threshold for similarity-based tagging (0.0-1.0)
        """
        self.model_name = model_name
        self.tagging_method = tagging_method
        self.similarity_threshold = similarity_threshold

        # Load CLIP model and processor
        self.model = CLIPModel.from_pretrained(model_name)
        self.processor = CLIPProcessor.from_pretrained(model_name)

        # Storage for trained examples
        self.example_images = []  # Paths to example images
        self.example_tags = []    # Corresponding tags
        self.example_embeddings = None  # Embeddings of example images

        # Storage for computed embeddings of all images in dataset
        self.image_paths = []
        self.image_embeddings = None

    def add_example(self, image_path: str, tag: str):
        """
        Add a training example with a tag

        Args:
            image_path: Path to the example image
            tag: Tag for the example image
        """
        self.example_images.append(image_path)
        self.example_tags.append(tag)
        self.example_embeddings = None  # Reset embeddings when examples change

    def load_examples_from_dict(self, examples: Dict[str, str]):
        """
        Load examples from a dictionary

        Args:
            examples: Dictionary mapping image paths to tags
        """
        for image_path, tag in examples.items():
            self.add_example(image_path, tag)

    def compute_example_embeddings(self):
        """Compute embeddings for all example images and their corresponding text tags"""
        if not self.example_images or not self.example_tags:
            return

        # Load example images
        images = []
        for img_path in self.example_images:
            img = Image.open(img_path).convert('RGB')
            images.append(img)

        # Process images and text
        inputs = self.processor(
            text=self.example_tags,
            images=images,
            return_tensors="pt",
            padding=True
        )

        # Get embeddings
        with torch.no_grad():
            image_features = self.model.get_image_features(pixel_values=inputs['pixel_values'])
            text_features = self.model.get_text_features(input_ids=inputs['input_ids'], attention_mask=inputs['attention_mask'])

            # Normalize features
            image_features = image_features / image_features.norm(p=2, dim=-1, keepdim=True)
            text_features = text_features / text_features.norm(p=2, dim=-1, keepdim=True)

            # Combine image and text embeddings or use one of them
            # For this example, we'll use the average of both
            self.example_embeddings = (image_features + text_features) / 2

    def compute_image_embeddings(self, image_paths: List[str]):
        """
        Compute embeddings for a set of images

        Args:
            image_paths: List of paths to images to process
        """
        self.image_paths = image_paths
        images = []

        for img_path in image_paths:
            # Load and preprocess image
            img = Image.open(img_path).convert('RGB')
            images.append(img)

        # Process images
        inputs = self.processor(
            images=images,
            return_tensors="pt",
            padding=True
        )

        # Get image embeddings
        with torch.no_grad():
            image_features = self.model.get_image_features(**inputs)
            self.image_embeddings = image_features

    def tag_similar_images(self) -> Dict[str, str]:
        """
        Tag images based on similarity to examples

        Returns:
            Dictionary mapping image paths to tags
        """
        if self.example_embeddings is None:
            self.compute_example_embeddings()

        if self.image_embeddings is None:
            raise ValueError("Must compute image embeddings first using compute_image_embeddings")

        # Calculate similarity between all images and examples
        image_embeddings_np = self.image_embeddings.cpu().numpy()
        example_embeddings_np = self.example_embeddings.cpu().numpy()

        similarities = cosine_similarity(image_embeddings_np, example_embeddings_np)

        # For each image, assign the tag of the most similar example
        results = {}
        for i, img_path in enumerate(self.image_paths):
            # Find the most similar example
            most_similar_idx = np.argmax(similarities[i])
            similarity_score = similarities[i][most_similar_idx]

            if similarity_score >= self.similarity_threshold:
                tag = self.example_tags[most_similar_idx]
            else:
                # If below threshold, could use a default tag or mark as "unclassified"
                tag = "unclassified"

            results[img_path] = tag

        return results

    def tag_with_clustering(self, n_clusters: Optional[int] = None) -> Dict[str, str]:
        """
        Tag images using clustering

        Args:
            n_clusters: Number of clusters (if None, inferred from examples)

        Returns:
            Dictionary mapping image paths to tags
        """
        if self.image_embeddings is None:
            raise ValueError("Must compute image embeddings first using compute_image_embeddings")

        # Determine number of clusters
        if n_clusters is None:
            if self.example_tags:
                n_clusters = len(set(self.example_tags))
            else:
                n_clusters = 5  # default number

        # Convert to numpy for clustering
        embeddings_np = self.image_embeddings.cpu().numpy()

        # Perform clustering
        kmeans = KMeans(n_clusters=n_clusters, random_state=42)
        cluster_labels = kmeans.fit_predict(embeddings_np)

        # Create tags based on clusters
        results = {}
        for i, img_path in enumerate(self.image_paths):
            tag = f"cluster_{cluster_labels[i]}"
            results[img_path] = tag

        return results

    def tag_images(self) -> Dict[str, str]:
        """
        Tag images based on the selected method

        Returns:
            Dictionary mapping image paths to tags
        """
        if self.tagging_method == "similarity":
            return self.tag_similar_images()
        elif self.tagging_method == "clustering":
            return self.tag_with_clustering()
        else:
            # Default to similarity
            return self.tag_similar_images()

    def batch_tag(self, image_paths: List[str], progress_callback=None) -> Dict[str, str]:
        """
        Tag multiple images

        Args:
            image_paths: List of image paths to tag
            progress_callback: Optional callback function to report progress

        Returns:
            Dictionary mapping image paths to tags
        """
        # Compute embeddings for all images to tag
        self.compute_image_embeddings(image_paths)

        # Perform tagging
        results = self.tag_images()

        # Report progress if callback provided
        if progress_callback:
            progress_callback(len(image_paths), len(image_paths))

        return results

    def save_model(self, filepath: str):
        """
        Save the trained model to a file

        Args:
            filepath: Path to save the model
        """
        model_data = {
            'example_images': self.example_images,
            'example_tags': self.example_tags,
            'tagging_method': self.tagging_method,
            'similarity_threshold': self.similarity_threshold,
            'model_name': self.model_name
        }

        with open(filepath, 'wb') as f:
            pickle.dump(model_data, f)

    def load_model(self, filepath: str):
        """
        Load a trained model from a file

        Args:
            filepath: Path to load the model from
        """
        with open(filepath, 'rb') as f:
            model_data = pickle.load(f)

        self.example_images = model_data['example_images']
        self.example_tags = model_data['example_tags']
        self.tagging_method = model_data['tagging_method']
        self.similarity_threshold = model_data['similarity_threshold']
        self.model_name = model_data['model_name']

        # Reinitialize the model
        self.model = CLIPModel.from_pretrained(self.model_name)
        self.processor = CLIPProcessor.from_pretrained(self.model_name)
        self.example_embeddings = None  # Will be computed when needed