import json
import logging
import os
import sys
import time
from pathlib import Path
from datetime import datetime

# Add the current directory to Python path
sys.path.append(str(Path(__file__).parent))

from ai_identification_module import process_inventory_directory
from main_pipeline import load_config

# Configure logging specifically for the batch processor
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'inventory_batch_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def run_batch_processing():
    """Run the batch processing from source to destination with full error handling"""
    logger.info("="*60)
    logger.info("RECOVERED TREASURES INVENTORY PIPELINE - BATCH PROCESSOR")
    logger.info("="*60)
    
    # Load configuration
    config = load_config()
    
    # Override directories to match the specific request
    source_dir = Path(r"D:\C&D PHOTOS\Inventory-PHOTOS")
    dest_dir = Path(r"H:\INVENTORY")
    
    # Update config with specific directories
    config["directories"]["input"] = str(source_dir)
    config["directories"]["output"] = str(dest_dir)
    
    logger.info(f"Source directory: {source_dir}")
    logger.info(f"Destination directory: {dest_dir}")
    
    # Validate directories
    if not source_dir.exists():
        logger.error(f"Source directory does not exist: {source_dir}")
        return False
    
    try:
        dest_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"Destination directory verified/created: {dest_dir}")
    except Exception as e:
        logger.error(f"Failed to create destination directory: {e}")
        return False
    
    # Process with specific configuration
    use_two_phase = config["processing_options"].get("use_two_phase", True)
    max_workers = config["processing_options"].get("max_workers", 1)
    
    logger.info(f"Two-phase processing enabled: {use_two_phase}")
    logger.info(f"Number of workers: {max_workers}")
    
    start_time = time.time()
    
    try:
        logger.info("Starting batch processing...")
        logger.info("-" * 40)
        
        process_inventory_directory(
            input_dir=str(source_dir),
            output_dir=str(dest_dir),
            use_two_phase=use_two_phase,
            max_workers=max_workers
        )
        
        total_time = time.time() - start_time
        logger.info("-" * 40)
        logger.info(f"BATCH PROCESSING COMPLETED SUCCESSFULLY")
        logger.info(f"Total processing time: {total_time:.2f} seconds ({total_time/60:.2f} minutes)")
        
        return True
        
    except KeyboardInterrupt:
        logger.info("Processing interrupted by user")
        total_time = time.time() - start_time
        logger.info(f"Processing stopped after {total_time:.2f} seconds")
        return False
        
    except Exception as e:
        logger.error(f"UNEXPECTED ERROR during batch processing: {str(e)}")
        logger.error("Please check the configuration and ensure Ollama is running.")
        total_time = time.time() - start_time
        logger.info(f"Processing failed after {total_time:.2f} seconds")
        return False

def check_ollama_status():
    """Check if Ollama service is running"""
    try:
        import requests
        response = requests.get("http://localhost:11434/api/tags", timeout=10)
        if response.status_code == 200:
            models = response.json().get("models", [])
            model_names = [model["name"] for model in models]
            logger.info(f"Ollama is running. Available models: {model_names[:5]}...")  # Show first 5
            return True
        else:
            logger.warning("Ollama service responded but with non-200 status")
            return False
    except requests.ConnectionError:
        logger.error("Ollama service is not running or not accessible at http://localhost:11434")
        logger.error("Please start Ollama before running this script: 'ollama serve'")
        return False
    except Exception as e:
        logger.error(f"Error checking Ollama status: {e}")
        return False

if __name__ == "__main__":
    logger.info("Checking system prerequisites...")
    
    # Check if Ollama is running
    if not check_ollama_status():
        logger.error("Cannot proceed without Ollama service running.")
        input("Press Enter to exit...")
        sys.exit(1)
    
    logger.info("All prerequisites verified. Starting batch processing...")
    success = run_batch_processing()
    
    if success:
        logger.info("Pipeline completed successfully!")
        logger.info(f"Results saved to: H:\\INVENTORY")
    else:
        logger.error("Pipeline encountered errors.")
    
    logger.info("Batch processing finished.")
    input("Press Enter to exit...")