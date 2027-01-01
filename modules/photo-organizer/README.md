# Inventory Image Cleaner

A comprehensive tool for cleaning and organizing inventory photos with advanced AI features.

## Features

- **Deduplication**: Find and remove duplicate images (100% matches and perceptual duplicates)
- **Automatic Rotation**: Rotate images based on EXIF data or angle detection
- **Background Removal**: Remove backgrounds using AI models
- **Intelligent Cropping**: Automatically crop to focus on main subjects
- **AI Identification**: Describe images using Ollama
- **Reverse Image Search**: Search for similar images online
- **AI Auto-Tagging**: Automatically tag images based on examples
- **Extensive Settings**: Configurable options for all features

## Requirements

- Python 3.7+
- Ollama (for AI features)
- Required Python packages (see requirements.txt)

## Installation

1. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Install and run Ollama:
   - Download from [ollama.com](https://ollama.com)
   - Pull required models:
     ```bash
     ollama pull llava
     ollama pull bakllava
     ollama pull moondream
     ollama pull minicpm-v
     ```

3. Run the application:
   ```bash
   python main.py
   ```

**Note**: If you're having issues with installing the Python dependencies on Windows, consider using Anaconda or installing the Microsoft C++ Build Tools. Some packages like `numpy`, `opencv-python`, and `onnxruntime` require compilation on Windows which needs these build tools.

## Usage

1. Open the application
2. Set source and target directories
3. Configure settings as needed
4. Load images
5. Select processing options:
   - Remove Background
   - Auto Rotate
   - Intelligent Crop
   - AI Identify
   - Auto Tag
6. Process:
   - Process Current Image: Process the displayed image
   - Process All: Process all loaded images
   - Deduplicate: Find and remove duplicate images

## Settings

The application includes a comprehensive settings panel with the following configurable options:

### General
- Max Width/Height: Resize images to these dimensions
- Quality: JPEG quality setting (1-100)

### Deduplication
- Algorithm: Choose from phash, ahash, dhash, chash, whash
- Similarity Threshold: Minimum similarity to consider duplicates

### Rotation
- Enable Auto Rotation
- Rotation Method: auto, exif, or angle_detection

### Background Removal
- Enable Background Removal
- Model: u2net, u2netp, u2net_human_seg, silueta, isnet-general-use, or isnet-anime
- Post-process mask

### Cropping
- Enable Intelligent Crop
- Aspect Ratio: free, 1:1, 4:3, 16:9, 3:2
- Padding: Pixels to add around main subject

### AI Identification
- Enable AI Identify Objects
- Ollama Model: llava, bakllava, moondream, or minicpm-v
- Prompt Template: Custom prompt for image description

### Tagging
- Enable Auto-tag Images
- Tagging Method: similarity, classification, or clustering
- Similarity Threshold

### Ollama
- Host: Ollama server address
- Timeout: Request timeout in seconds

## Auto-Tagging Workflow

1. Select a few images and manually assign tags (e.g., "stamps", "postcards", "china", "toys")
2. Use the tagging feature to automatically assign tags to the remaining images based on your examples
3. The AI will compare image embeddings to classify similar images

## License

This project is available for personal and commercial use.