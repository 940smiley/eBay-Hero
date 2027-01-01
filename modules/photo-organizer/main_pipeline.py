import json
import logging
import os
import time
from pathlib import Path
from ai_identification_module import process_inventory_directory

# Configure logging
logging.basicConfig(
    level=logging.INFO, 
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('inventory_processing.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def load_config(config_path: str = "config.json") -> dict:
    """Load configuration from JSON file"""
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        logger.error(f"Configuration file not found: {config_path}")
        # Return default configuration
        return {
            "ollama_base_url": "http://localhost:11434",
            "local_lightweight_model": "qwen2-vl-2b:latest",
            "cloud_heavy_model": "qwen2-vl-72b:latest",
            "fallback_models": [
                "qwen2-vl-72b:latest",
                "llava-next-34b:latest", 
                "internvl2-40b:latest",
                "qwen2-vl-2b:latest",
                "internvl2-2b:latest",
                "llava:7b-q4"
            ],
            "image_extensions": [".jpg", ".jpeg", ".png", ".tiff", ".tif", ".bmp", ".webp"],
            "processing_options": {
                "use_two_phase": True,
                "max_workers": 1,
                "timeout_seconds": 300,
                "temperature": 0.1
            },
            "directories": {
                "input": "D:\\C&D PHOTOS\\Inventory-PHOTOS",
                "output": "H:\\INVENTORY"
            }
        }

def validate_directories(config: dict) -> bool:
    """Validate that input and output directories exist or can be created"""
    input_dir = Path(config["directories"]["input"])
    output_dir = Path(config["directories"]["output"])
    
    if not input_dir.exists():
        logger.error(f"Input directory does not exist: {input_dir}")
        return False
    
    # Try to create output directory if it doesn't exist
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"Output directory is ready: {output_dir}")
    except PermissionError:
        logger.error(f"Permission denied creating output directory: {output_dir}")
        return False
    except Exception as e:
        logger.error(f"Error creating output directory: {e}")
        return False
    
    return True

def main():
    """Main function to run the inventory processing pipeline"""
    logger.info("Starting Recovered Treasures Inventory Pipeline")
    
    # Load configuration
    config = load_config()
    
    # Validate directories
    if not validate_directories(config):
        logger.error("Directory validation failed. Exiting.")
        return
    
    # Get configuration values
    input_dir = config["directories"]["input"]
    output_dir = config["directories"]["output"]
    use_two_phase = config["processing_options"].get("use_two_phase", True)
    max_workers = config["processing_options"].get("max_workers", 1)
    
    logger.info(f"Input directory: {input_dir}")
    logger.info(f"Output directory: {output_dir}")
    logger.info(f"Two-phase processing: {use_two_phase}")
    logger.info(f"Max workers: {max_workers}")
    
    # Start processing
    start_time = time.time()
    
    try:
        logger.info("Beginning inventory processing...")
        process_inventory_directory(
            input_dir=input_dir,
            output_dir=output_dir,
            use_two_phase=use_two_phase,
            max_workers=max_workers
        )
        
        total_time = time.time() - start_time
        logger.info(f"Inventory processing completed successfully in {total_time:.2f} seconds")
        
    except KeyboardInterrupt:
        logger.info("Processing interrupted by user")
    except Exception as e:
        logger.error(f"Error during inventory processing: {str(e)}")
        raise

if __name__ == "__main__":
    main()