# Inventory Image Cleaner - Refactored

This is a completely refactored version of the inventory image cleaning application that addresses all previous functionality issues and adds new AI and annotation capabilities.

## Features

- **Deduplication**: Identify and remove duplicate images using perceptual hashing
- **Automatic Image Rotation**: Correct image orientation based on EXIF data or computer vision
- **Background Removal**: Remove backgrounds using rembg or OpenCV as fallback
- **Intelligent Cropping**: Automatically crop to focus on main subjects
- **Manual Crop Tool**: Interactive cropping tool for precise manual selections
- **AI Identification**: Identify objects in images using AI models (now with Qwen3-VL support)
- **Auto Tagging**: Generate tags for images based on content
- **Settings Management**: Configurable processing options
- **Annotation Tool**: Create bounding boxes with custom labels on images
- **Multi-Image Grid**: View multiple images simultaneously with zoom functionality
- **Annotation-Based Sorting**: Sort images by annotation labels
- **Interactive Background Removal**: Paint brush tool for precise background removal
- **Reverse Image Search**: Search for similar images across multiple platforms (DuckDuckGo, Google Lens, Bing, Yandex, TinEye, eBay) - opens browser to appropriate upload page for manual image upload
- **HEIC to JPG Conversion**: Automatic conversion of HEIC files to JPG for processing compatibility

## Architecture

The application follows a modular architecture:

- `new_main.py`: Main application with Tkinter UI
- `ConfigManager`: Handles configuration loading and saving
- `ImageProcessingManager`: Orchestrates all processing modules
- Individual modules for each feature with fallbacks:
  - `rotation_module.py`
  - `background_removal_module.py`
  - `cropping_module.py`
  - `deduplication_module.py`
  - `ai_identification_module.py`
  - `tagging_module.py`
  - `annotation_tool.py`
  - `annotation_sorter.py`
  - `multi_image_view.py`
  - `reverse_image_search.py`
  - `reverse_image_search_ui.py`

## Key Improvements

### 1. Dependency Management
- Each module checks for dependencies and provides fallbacks
- No crashes when libraries like rembg or Ollama are not available
- Automatic fallback to OpenCV methods when advanced libraries are missing

### 2. Manual Crop Tool
- Added interactive cropping tool with visual selection
- Canvas-based interface for selecting crop areas
- Proper coordinate conversion between display and image space

### 3. Error Handling
- Threading for long-running operations to keep UI responsive
- Proper exception handling throughout
- Graceful degradation when features aren't available

### 4. Path Handling
- Proper path normalization for cross-platform compatibility
- Improved file path handling to avoid permission issues

## Annotation and AI Enhancement Features

The application now includes advanced annotation and AI capabilities:

### Qwen3-VL AI Integration
- **Qwen3-VL Model Support**: Uses Qwen3-VL:4b model for AI identification by default
- Configurable AI model selection in Settings window
- Supports multiple vision models (qwen3-vl:4b, llava, bakllava, moondream)
- Enhanced accuracy for inventory photo identification

### Annotation Label Suggestions
- **Smart Label Suggestions**: Automatically suggests previously used annotation labels
- **Dropdown Menu**: Convenient dropdown with common labels
- **Directory-wide Suggestions**: Finds labels from all annotation files in the image directory
- **Common Labels**: Includes default common annotation labels

### Multi-Image Grid View
- **Grid Layout**: View multiple images in a grid format
- **Zoom Controls**: Adjustable zoom from 20% to 100% (with mouse wheel support)
- **Selection Capability**: Click to select images from the grid
- **Scrollable Interface**: Navigate large image collections
- **Thumbnail Display**: Visual preview with filenames

### Annotation Tool
- **Annotate Image Button**: Creates bounding boxes with custom labels on images
- Allows precise labeling of objects within images
- Saves annotations to JSON files alongside images
- Supports multiple annotations per image

### AI Identification with Annotations
- Uses custom annotations to enhance AI identification
- Considers labeled objects when generating descriptions
- Works with Ollama and Transformers models
- Falls back to basic file information when AI models unavailable

### AI Tagging with Annotations
- Generates tags based on both AI analysis and custom annotations
- Combines automatic tagging with user-defined labels
- Prioritizes annotation labels in tag generation

### Annotation-Based Sorting
- **Sort by Annotations Button**: Sorts images by selected annotation labels
- Uses visual and text features from annotated regions to find similar images
- Groups images with similar objects together

### Interactive Background Removal
- Includes the paint brush tool mentioned in the requirements
- Allows foreground and background selection with brushes
- Adjustable brush size for precise selection
- Preview functionality before applying changes

### Reverse Image Search
- **Multi-Platform Search**: Search across DuckDuckGo, Google, Bing, Yandex, TinEye, and eBay
- **Direct Browser Access**: Opens search results directly in your default browser
- **eBay API Integration**: Configurable eBay developer API credentials
- **API Settings UI**: Dedicated settings panel for API keys

## Configuration

Settings are stored in `config.json` and can be modified via the Settings window in the UI.

## Usage Tips

1. Use the "Multi-Image Grid" button to browse multiple images simultaneously
2. Use the zoom controls to adjust the view of your image collection
3. Use the "Annotate Image" button to label important objects in your inventory photos
4. Select labels from the dropdown to reuse previously used annotations
5. Use "Sort by Annotations" to automatically organize images by object type
6. Select Qwen3-VL:4b in settings for the best AI identification performance
7. Use "Reverse Image Search" to find similar images on various platforms
8. Configure eBay API credentials in the API Settings tab for enhanced eBay search
9. Reverse image search opens the appropriate website; upload the image manually on the website
10. The AI identification and tagging features will use your custom annotations to provide more accurate results
11. The interactive background removal tool gives you precise control over which parts of the image to keep/remove