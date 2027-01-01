"""
AI-based image sorting using custom annotations
"""

import os
import json
import numpy as np
from PIL import Image
import cv2
from typing import List, Dict, Tuple, Optional
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import pickle


class AnnotationBasedImageSorter:
    """Uses custom annotations to sort and find similar images"""
    
    def __init__(self, config_manager):
        self.config = config_manager
        self.annotation_dir = "annotation_cache"
        
        # Create annotation cache directory if it doesn't exist
        if not os.path.exists(self.annotation_dir):
            os.makedirs(self.annotation_dir)
    
    def extract_features_from_annotations(self, image_path: str) -> Dict:
        """Extract features from image based on annotations"""
        features = {
            "annotations": [],
            "image_features": {},
            "combined_features": ""
        }
        
        # Load annotations if they exist
        annotation_file = self._get_annotation_file_path(image_path)
        if os.path.exists(annotation_file):
            with open(annotation_file, 'r') as f:
                annotation_data = json.load(f)
            
            features["annotations"] = annotation_data.get("annotations", [])
            
            # Create a combined string of all labels for text-based similarity
            labels = [ann["label"] for ann in annotation_data.get("annotations", [])]
            features["combined_features"] = " ".join(labels)
        
        # Extract visual features from annotated regions
        features["image_features"] = self._extract_visual_features(image_path)
        
        return features
    
    def _get_annotation_file_path(self, image_path: str) -> str:
        """Get the annotation file path for an image"""
        base_name, _ = os.path.splitext(image_path)
        return f"{base_name}_annotations.json"
    
    def _extract_visual_features(self, image_path: str) -> Dict:
        """Extract visual features from annotated regions in the image"""
        image_features = {
            "histogram_features": [],
            "region_features": []
        }
        
        try:
            # Load the image
            img = cv2.imread(image_path)
            if img is None:
                return image_features
            
            h, w = img.shape[:2]
            
            # Load annotations
            annotation_file = self._get_annotation_file_path(image_path)
            if os.path.exists(annotation_file):
                with open(annotation_file, 'r') as f:
                    annotation_data = json.load(f)
                
                # Extract features from each annotated region
                for annotation in annotation_data.get("annotations", []):
                    bbox = annotation["bbox"]  # [x, y, x2, y2]
                    
                    # Ensure coordinates are within image bounds
                    x, y, x2, y2 = bbox
                    x, y, x2, y2 = max(0, int(x)), max(0, int(y)), min(w, int(x2)), min(h, int(y2))
                    
                    # Extract the region
                    if x < x2 and y < y2:
                        region = img[y:y2, x:x2]
                        
                        # Compute histogram features
                        hist_features = self._compute_histogram_features(region)
                        image_features["histogram_features"].extend(hist_features)
                        
                        # Compute other region-specific features
                        region_features = {
                            "area": (x2 - x) * (y2 - y),
                            "aspect_ratio": (x2 - x) / (y2 - y) if (y2 - y) != 0 else 0,
                            "color_stats": self._compute_color_stats(region)
                        }
                        image_features["region_features"].append(region_features)
        except Exception as e:
            print(f"Error extracting visual features: {e}")
        
        return image_features
    
    def _compute_histogram_features(self, region) -> List[float]:
        """Compute histogram features for a region"""
        try:
            # Compute color histograms for each channel
            hist_b = cv2.calcHist([region], [0], None, [32], [0, 256])
            hist_g = cv2.calcHist([region], [1], None, [32], [0, 256])
            hist_r = cv2.calcHist([region], [2], None, [32], [0, 256])
            
            # Normalize histograms
            hist_b = cv2.normalize(hist_b, hist_b).flatten()
            hist_g = cv2.normalize(hist_g, hist_g).flatten()
            hist_r = cv2.normalize(hist_r, hist_r).flatten()
            
            # Combine all histograms
            combined_hist = np.concatenate([hist_b, hist_g, hist_r])
            
            return combined_hist.tolist()
        except:
            return []
    
    def _compute_color_stats(self, region) -> Dict:
        """Compute basic color statistics for a region"""
        try:
            mean_bgr = cv2.mean(region)[:3]  # Extract only the values, not the number of pixels
            std_bgr = np.std(region, axis=(0, 1))
            return {
                "mean_bgr": [float(x) for x in mean_bgr],
                "std_bgr": [float(x) for x in std_bgr]
            }
        except:
            return {"mean_bgr": [0, 0, 0], "std_bgr": [0, 0, 0]}
    
    def find_similar_images(self, image_path: str, all_image_paths: List[str], 
                           top_k: int = 10) -> List[Tuple[str, float]]:
        """Find similar images based on annotations and visual features"""
        try:
            # Extract features from the reference image
            ref_features = self.extract_features_from_annotations(image_path)
            
            # Calculate similarity with all other images
            similarities = []
            
            for img_path in all_image_paths:
                if img_path == image_path:
                    continue
                
                img_features = self.extract_features_from_annotations(img_path)
                
                # Calculate text-based similarity (based on labels)
                text_sim = self._calculate_text_similarity(
                    ref_features["combined_features"], 
                    img_features["combined_features"]
                )
                
                # Calculate visual similarity (based on histogram features)
                visual_sim = self._calculate_visual_similarity(
                    ref_features["image_features"], 
                    img_features["image_features"]
                )
                
                # Combine similarities (50% text, 50% visual)
                combined_sim = 0.5 * text_sim + 0.5 * visual_sim
                similarities.append((img_path, combined_sim))
            
            # Sort by similarity in descending order and return top_k
            similarities.sort(key=lambda x: x[1], reverse=True)
            return similarities[:top_k]
        
        except Exception as e:
            print(f"Error finding similar images: {e}")
            return []
    
    def _calculate_text_similarity(self, text1: str, text2: str) -> float:
        """Calculate similarity between two text strings"""
        if not text1 and not text2:
            return 1.0
        if not text1 or not text2:
            return 0.0
        
        try:
            # Use TF-IDF to calculate text similarity
            vectorizer = TfidfVectorizer().fit([text1, text2])
            tfidf_matrix = vectorizer.transform([text1, text2])
            
            similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
            return float(similarity)
        except:
            return 0.0
    
    def _calculate_visual_similarity(self, features1: Dict, features2: Dict) -> float:
        """Calculate visual similarity between two sets of features"""
        try:
            # Compare histogram features
            hist_features1 = features1.get("histogram_features", [])
            hist_features2 = features2.get("histogram_features", [])
            
            if not hist_features1 or not hist_features2:
                return 0.0
            
            # Convert to numpy arrays and calculate cosine similarity
            v1 = np.array(hist_features1)
            v2 = np.array(hist_features2)
            
            # Ensure vectors have the same length
            min_len = min(len(v1), len(v2))
            v1 = v1[:min_len]
            v2 = v2[:min_len]
            
            if len(v1) == 0 or len(v2) == 0:
                return 0.0
            
            # Calculate cosine similarity
            dot_product = np.dot(v1, v2)
            norm_v1 = np.linalg.norm(v1)
            norm_v2 = np.linalg.norm(v2)
            
            if norm_v1 == 0 or norm_v2 == 0:
                return 0.0
            
            return float(dot_product / (norm_v1 * norm_v2))
        
        except Exception as e:
            print(f"Error calculating visual similarity: {e}")
            return 0.0
    
    def sort_images_by_annotation(self, all_image_paths: List[str], 
                                 sort_by_annotation: str) -> List[str]:
        """Sort images based on a specific annotation label"""
        annotated_images = []
        
        for img_path in all_image_paths:
            features = self.extract_features_from_annotations(img_path)
            annotations = features.get("annotations", [])
            
            # Check if the image has the specified annotation
            has_annotation = any(
                ann.get("label", "").lower() == sort_by_annotation.lower() 
                for ann in annotations
            )
            
            if has_annotation:
                annotated_images.append(img_path)
        
        return annotated_images