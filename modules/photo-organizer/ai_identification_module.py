import json
import logging
import os
import time
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
import requests
import base64
from pathlib import Path
import re

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Define the expert identification prompt
IDENTIFICATION_PROMPT = """You are an expert collectibles identification model for the Recovered Treasures Inventory Pipeline.

Your job is to analyze an image and produce a complete, structured breakdown of every distinct item visible. 
You must detect single items AND multi-item lots (e.g., 50 stamps, 10 Atari cartridges, bundles of letters, stacks of newspapers, mixed collectibles, toys, ephemera, etc.).

### CORE OBJECTIVES
1. Identify every individual item in the image.
2. Treat multi-item images as a set of separate items.
3. For each item, provide a detailed description suitable for inventory listing.

### REQUIRED OUTPUT FORMAT (JSON)
Return ONLY valid JSON in the following structure:

{
  "items": [
    {
      "item_number": 1,
      "category": "",
      "subcategory": "",
      "title": "",
      "description": "",
      "notable_features": [],
      "estimated_era": "",
      "condition_notes": "",
      "quantity": 1
    }
  ],
  "overall_lot_notes": ""
}

### CATEGORY RULES
Use these categories when applicable:
- "stamp"
- "cover"
- "cover_clipping"
- "toy"
- "video_game"
- "newspaper"
- "magazine"
- "letter"
- "collectible"
- "ephemera"
- "unknown" (only if absolutely necessary)

### DETAILING REQUIREMENTS
For each item:
- Identify text, logos, denominations, characters, dates, postmarks, publishers, brands, or visible markings.
- Describe colors, shapes, themes, and imagery.
- Estimate era (e.g., "1970s", "early 1900s", "modern").
- Note condition indicators (creases, tears, fading, stains, wear).
- If items are duplicates, list them separately but note duplication in "description".

### MULTI‑ITEM LOT HANDLING
If the image contains many similar items (e.g., 50 stamps):
- Identify each unique design as a separate item.
- Group identical items using "quantity".
- Do NOT skip small or partially visible items—include them with best-effort detail.

### STRICT RULES
- Never hallucinate impossible details.
- If uncertain, state uncertainty clearly.
- Always return valid JSON.
- Never include commentary outside the JSON.

Begin analysis when the image is provided."""

@dataclass
class IdentificationResult:
    """Data class to store the identification result"""
    items: List[Dict]
    overall_lot_notes: str
    source_model: str
    processing_time: float

class OllamaVisionClient:
    """Client for interacting with Ollama vision models"""
    
    def __init__(self, base_url: str = "http://localhost:11434"):
        self.base_url = base_url
        self.session = requests.Session()
        
    def encode_image(self, image_path: str) -> str:
        """Encode image to base64 string"""
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')
    
    def query_vision_model(self, image_path: str, prompt: str, model: str, 
                          temperature: float = 0.1) -> Optional[str]:
        """Query a vision model with an image and prompt"""
        try:
            image_data = self.encode_image(image_path)
            
            payload = {
                "model": model,
                "prompt": prompt,
                "images": [image_data],
                "stream": False,
                "options": {
                    "temperature": temperature
                }
            }
            
            response = self.session.post(
                f"{self.base_url}/api/generate",
                json=payload,
                timeout=300  # 5 minute timeout
            )
            
            if response.status_code == 200:
                result = response.json()
                return result.get('response', '')
            else:
                logger.error(f"Error querying {model}: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Exception querying {model}: {str(e)}")
            return None

class CollectiblesIdentifier:
    """Main class for identifying collectibles with fallback model chain"""
    
    def __init__(self, 
                 local_model: str = "qwen2-vl-2b:latest",
                 cloud_model: str = "qwen2-vl-72b:latest",
                 fallback_models: Optional[List[str]] = None):
        
        # Initialize Ollama client
        self.client = OllamaVisionClient()
        
        # Set up model chain
        self.local_model = local_model
        self.cloud_model = cloud_model
        
        # Default fallback chain
        if fallback_models is None:
            self.fallback_models = [
                "qwen2-vl-72b:latest",      # Primary cloud model
                "llava-next-34b:latest",    # Fallback 1
                "internvl2-40b:latest",     # Fallback 2
                "qwen2-vl-2b:latest",       # Fallback 3
                "internvl2-2b:latest",      # Fallback 4
                "llava:7b-q4",              # Fallback 5 (Q4 quantized)
            ]
        else:
            self.fallback_models = fallback_models
        
        # Valid categories for validation
        self.valid_categories = {
            "stamp", "cover", "cover_clipping", "toy", "video_game", 
            "newspaper", "magazine", "letter", "collectible", 
            "ephemera", "unknown"
        }
    
    def validate_json_response(self, response_text: str) -> Optional[Dict]:
        """Validate and parse the JSON response from the AI model"""
        try:
            # Clean up the response by removing any non-JSON text
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                json_str = json_match.group(0)
                result = json.loads(json_str)
                
                # Validate the structure
                if 'items' not in result:
                    logger.error("JSON response missing 'items' field")
                    return None
                
                if not isinstance(result['items'], list):
                    logger.error("'items' field is not a list")
                    return None
                
                # Validate each item in the list
                for item in result['items']:
                    if not self._validate_item_structure(item):
                        logger.error(f"Invalid item structure: {item}")
                        return None
                
                # Validate categories
                for item in result['items']:
                    category = item.get('category', '').lower()
                    if category not in self.valid_categories:
                        logger.warning(f"Invalid category '{category}' for item, using 'unknown'")
                        item['category'] = 'unknown'
                
                return result
            else:
                logger.error("No JSON found in response")
                return None
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error: {str(e)}")
            logger.debug(f"Response text: {response_text}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error validating JSON: {str(e)}")
            return None
    
    def _validate_item_structure(self, item: Dict) -> bool:
        """Validate the structure of a single item"""
        required_fields = ['item_number', 'category', 'title', 'description', 'quantity']
        for field in required_fields:
            if field not in item:
                return False
        
        # Validate types
        if not isinstance(item['item_number'], int):
            return False
        if not isinstance(item['category'], str):
            return False
        if not isinstance(item['title'], str):
            return False
        if not isinstance(item['description'], str):
            return False
        if not isinstance(item['quantity'], int) or item['quantity'] < 1:
            return False
        
        # Check if notable_features exists and is a list
        if 'notable_features' in item and not isinstance(item.get('notable_features'), list):
            return False
        
        return True
    
    def identify_collectibles(self, image_path: str, use_local_first: bool = True) -> Optional[IdentificationResult]:
        """Identify collectibles in an image using the model chain"""
        if not os.path.exists(image_path):
            logger.error(f"Image path does not exist: {image_path}")
            return None
        
        start_time = time.time()
        
        # Phase 1: Try local lightweight model first if enabled
        result = None
        model_used = None
        
        if use_local_first:
            logger.info(f"Attempting identification with local model: {self.local_model}")
            response = self.client.query_vision_model(
                image_path=image_path,
                prompt=IDENTIFICATION_PROMPT,
                model=self.local_model
            )
            
            if response:
                validated_result = self.validate_json_response(response)
                if validated_result:
                    result = validated_result
                    model_used = self.local_model
                    processing_time = time.time() - start_time
                    logger.info(f"Successfully identified with local model: {self.local_model}")
                    return IdentificationResult(
                        items=result['items'],
                        overall_lot_notes=result.get('overall_lot_notes', ''),
                        source_model=model_used,
                        processing_time=processing_time
                    )
                else:
                    logger.warning("Local model response validation failed, proceeding to cloud models")
        
        # Phase 2: Try cloud models with fallback chain
        for model in self.fallback_models:
            logger.info(f"Attempting identification with model: {model}")
            
            response = self.client.query_vision_model(
                image_path=image_path,
                prompt=IDENTIFICATION_PROMPT,
                model=model
            )
            
            if response:
                validated_result = self.validate_json_response(response)
                if validated_result:
                    result = validated_result
                    model_used = model
                    processing_time = time.time() - start_time
                    logger.info(f"Successfully identified with model: {model}")
                    return IdentificationResult(
                        items=result['items'],
                        overall_lot_notes=result.get('overall_lot_notes', ''),
                        source_model=model_used,
                        processing_time=processing_time
                    )
                else:
                    logger.warning(f"Model {model} response validation failed")
            else:
                logger.warning(f"Model {model} query failed")
        
        # If all models failed
        logger.error("All models in the chain failed to provide a valid response")
        return None
    
    def identify_collectibles_two_phase(self, image_path: str) -> Optional[IdentificationResult]:
        """Two-phase approach: local initial → cloud refinement"""
        if not os.path.exists(image_path):
            logger.error(f"Image path does not exist: {image_path}")
            return None
        
        start_time = time.time()
        
        # Phase 1: Initial identification with local lightweight model
        logger.info(f"Phase 1: Initial identification with local model: {self.local_model}")
        initial_response = self.client.query_vision_model(
            image_path=image_path,
            prompt=IDENTIFICATION_PROMPT,
            model=self.local_model
        )
        
        refined_result = None
        model_used = self.local_model
        
        if initial_response:
            # If local model gives valid result, use it directly
            validated_result = self.validate_json_response(initial_response)
            if validated_result:
                logger.info("Local model provided valid result, skipping cloud refinement")
                processing_time = time.time() - start_time
                return IdentificationResult(
                    items=validated_result['items'],
                    overall_lot_notes=validated_result.get('overall_lot_notes', ''),
                    source_model=model_used,
                    processing_time=processing_time
                )
            else:
                logger.info("Local model response needs refinement, proceeding to cloud model")
        
        # Phase 2: Refinement with cloud heavy model
        logger.info(f"Phase 2: Refinement with cloud model: {self.cloud_model}")
        refined_response = self.client.query_vision_model(
            image_path=image_path,
            prompt=IDENTIFICATION_PROMPT,
            model=self.cloud_model
        )
        
        if refined_response:
            validated_result = self.validate_json_response(refined_response)
            if validated_result:
                refined_result = validated_result
                model_used = self.cloud_model
                logger.info(f"Cloud model provided refined result: {self.cloud_model}")
        
        if refined_result:
            processing_time = time.time() - start_time
            return IdentificationResult(
                items=refined_result['items'],
                overall_lot_notes=refined_result.get('overall_lot_notes', ''),
                source_model=model_used,
                processing_time=processing_time
            )
        else:
            logger.error("Both local and cloud models failed to provide a valid response")
            return None

def process_inventory_directory(input_dir: str, output_dir: str, 
                              use_two_phase: bool = False, 
                              max_workers: int = 1):
    """Process all images in the input directory and save results to output directory"""
    
    # Create output directory if it doesn't exist
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    identifier = CollectiblesIdentifier()
    
    # Supported image extensions
    image_extensions = {'.jpg', '.jpeg', '.png', '.tiff', '.tif', '.bmp', '.webp'}
    
    # Find all image files in the input directory
    image_files = []
    for ext in image_extensions:
        image_files.extend(Path(input_dir).glob(f'**/*{ext}'))
        image_files.extend(Path(input_dir).glob(f'**/*{ext.upper()}'))
    
    logger.info(f"Found {len(image_files)} image files to process")
    
    for i, image_path in enumerate(image_files, 1):
        logger.info(f"Processing {i}/{len(image_files)}: {image_path.name}")
        
        try:
            # Choose identification method
            if use_two_phase:
                result = identifier.identify_collectibles_two_phase(str(image_path))
            else:
                result = identifier.identify_collectibles(str(image_path))
            
            if result:
                # Create output file name
                output_file = Path(output_dir) / f"{image_path.stem}_identification.json"
                
                # Save the result
                output_data = {
                    "source_image": str(image_path),
                    "identification_result": {
                        "items": result.items,
                        "overall_lot_notes": result.overall_lot_notes
                    },
                    "metadata": {
                        "source_model": result.source_model,
                        "processing_time_seconds": result.processing_time,
                        "processed_at": time.strftime('%Y-%m-%d %H:%M:%S')
                    }
                }
                
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(output_data, f, indent=2, ensure_ascii=False)
                
                logger.info(f"Saved identification result to: {output_file}")
            else:
                logger.error(f"Failed to identify items in: {image_path}")
                
        except Exception as e:
            logger.error(f"Error processing {image_path}: {str(e)}")
    
    logger.info("Inventory processing completed")

if __name__ == "__main__":
    # Example usage
    input_path = r"D:\C&D PHOTOS\Inventory-PHOTOS"
    output_path = r"H:\INVENTORY"
    
    logger.info(f"Starting inventory processing from {input_path} to {output_path}")
    process_inventory_directory(input_path, output_path, use_two_phase=True)