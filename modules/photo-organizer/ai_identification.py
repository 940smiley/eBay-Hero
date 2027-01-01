"""
AI identification module for the Inventory Image Cleaner
Uses Ollama to identify and describe objects in images
"""

import base64
import requests
import json
from typing import Optional, Dict, Any


class AIIdentifier:
    def __init__(self, model: str = "llava", host: str = "http://localhost:11434",
                 timeout: int = 300, max_workers: int = 2):
        """
        Initialize the AI identifier with optimizations for i7-4770

        Args:
            model: Ollama model to use for identification ('llava', 'bakllava', 'moondream', 'minicpm-v')
            host: Ollama server host
            timeout: Request timeout in seconds
            max_workers: Maximum number of concurrent requests (limited to avoid overwhelming system)
        """
        self.model = model
        self.host = host
        self.timeout = timeout
        self.max_workers = min(max_workers, 2)  # Limit concurrent requests for i7-4770
        self.url = f"{host}/api/generate"
    
    def encode_image(self, image_path: str) -> str:
        """
        Encode an image to base64 for API transmission
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Base64 encoded string of the image
        """
        with open(image_path, "rb") as image_file:
            encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
        return encoded_string
    
    def identify_image(self, image_path: str, prompt: Optional[str] = None) -> Dict[str, Any]:
        """
        Identify and describe objects in an image using Ollama
        
        Args:
            image_path: Path to the image file
            prompt: Custom prompt for identification (optional)
            
        Returns:
            Dictionary containing identification results
        """
        if prompt is None:
            prompt = "Describe this image in detail, focusing on the object's category, color, and features."
        
        try:
            # Encode the image
            encoded_image = self.encode_image(image_path)
            
            # Prepare the payload for Ollama API
            payload = {
                "model": self.model,
                "prompt": prompt,
                "images": [encoded_image],
                "stream": False
            }
            
            # Send request to Ollama
            response = requests.post(
                self.url,
                json=payload,
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                result = response.json()
                return {
                    "success": True,
                    "description": result.get("response", ""),
                    "model": self.model,
                    "image_path": image_path
                }
            else:
                return {
                    "success": False,
                    "error": f"HTTP {response.status_code}: {response.text}",
                    "image_path": image_path
                }
        except requests.exceptions.ConnectionError:
            return {
                "success": False,
                "error": "Could not connect to Ollama. Please ensure Ollama is running.",
                "image_path": image_path
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "image_path": image_path
            }
    
    def batch_identify(self, image_paths: list, prompt: Optional[str] = None,
                      progress_callback=None, tags: Optional[List[str]] = None) -> list:
        """
        Identify multiple images with optimized processing for i7-4770, using tag information for similarity

        Args:
            image_paths: List of image paths to identify
            prompt: Custom prompt for identification (optional)
            progress_callback: Optional callback function to report progress
            tags: Optional list of tags for context during identification

        Returns:
            List of identification results for each image
        """
        import concurrent.futures

        results = [None] * len(image_paths)

        # Process images in parallel but limit concurrent requests to prevent overwhelming Ollama
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all identification tasks
            future_to_index = {}

            for i, path in enumerate(image_paths):
                # Enhance prompt with tag information if available
                enhanced_prompt = prompt
                if tags and i < len(tags) and tags[i]:
                    if enhanced_prompt:
                        enhanced_prompt = f"{enhanced_prompt}. Context: This image is tagged as '{tags[i]}'. Please consider this when describing the image."
                    else:
                        enhanced_prompt = f"Describe this image, considering it is tagged as '{tags[i]}'."

                future_to_index[executor.submit(self.identify_image, path, enhanced_prompt)] = i

            # Collect results in order
            completed = 0
            for future in concurrent.futures.as_completed(future_to_index):
                idx = future_to_index[future]
                try:
                    result = future.result(timeout=self.timeout + 60)  # Add extra time for network
                    results[idx] = result
                    completed += 1
                    if progress_callback:
                        progress_callback(completed, len(image_paths))
                except concurrent.futures.TimeoutError:
                    print(f"AI identification timed out for image {image_paths[idx]}")
                    results[idx] = {
                        "success": False,
                        "error": "Request timed out",
                        "image_path": image_paths[idx]
                    }
                    completed += 1
                    if progress_callback:
                        progress_callback(completed, len(image_paths))
                except Exception as e:
                    print(f"Error identifying image {image_paths[idx]}: {e}")
                    results[idx] = {
                        "success": False,
                        "error": str(e),
                        "image_path": image_paths[idx]
                    }
                    completed += 1
                    if progress_callback:
                        progress_callback(completed, len(image_paths))

        return results
    
    def get_available_models(self) -> list:
        """
        Get list of available models from Ollama
        
        Returns:
            List of available model names
        """
        try:
            response = requests.get(f"{self.host}/api/tags", timeout=self.timeout)
            if response.status_code == 200:
                models_data = response.json()
                return [model['name'] for model in models_data.get('models', [])]
            else:
                return []
        except:
            return []