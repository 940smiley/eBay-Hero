# Inventory Image Cleaner - Fully Enhanced

This is a completely refactored and enhanced version of the inventory image cleaning application that addresses all previous functionality issues and adds extensive new capabilities.

## Features

- **Deduplication**: Identify and remove duplicate images using perceptual hashing
- **Automatic Image Rotation**: Correct image orientation based on EXIF data or computer vision
- **Background Removal**: Remove backgrounds using rembg or OpenCV as fallback
- **Intelligent Cropping**: Automatically crop to focus on main subjects
- **Manual Crop Tool**: Interactive cropping tool for precise manual selections
- **360° Rotation Tool**: Fine-tune image rotation with circular slider for precise control
- **Batch Rotation**: Process multiple images with consistent rotation adjustments
- **AI Identification**: Identify objects in images using AI models (now with Qwen3-VL support)
- **Auto Tagging**: Generate tags for images based on content
- **Settings Management**: Configurable processing options
- **Annotation Tool**: Create bounding boxes with custom labels on images
- **Grid View**: Browse multiple images simultaneously with batch processing capabilities
- **Flexible Layout**: Choose between 10, 15, 25, or 50 images per grid view
- **Batch Annotation Workflow**: Select multiple images for annotation processing
- **Directory Assignment**: Move selected images to specific directories
- **Batch Editing**: Process multiple images with consistent adjustments (crop, rotate, etc.)
- **Annotation-Based Sorting**: Sort images by annotation labels
- **Interactive Background Removal**: Paint brush tool for precise background removal
- **Reverse Image Search**: Search for similar images across multiple platforms (DuckDuckGo, Google, Bing, Yandex, TinEye, eBay)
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
  - `grid_view.py` - New grid interface with batch operations
  - `rotation_360_tool.py` - Advanced rotation with 360-degree controls
  - `multi_image_view.py`
  - `reverse_image_search.py`
  - `heic_converter.py`

## New Enhanced Features

### Grid View with Batch Processing
- **Grid Layout Options**: Choose between 10, 15, 25, or 50 images per grid view
- **Adjustable Thumbnail Size**: Customize thumbnail size from 50px to 300px
- **Multi-Selection**: Select multiple images using Ctrl+click or right-click context menu
- **Batch Processing Tools**: 
  - Batch Annotation: Annotate multiple images efficiently
  - Batch Rotation: Rotate multiple images with consistent angle adjustments
  - Batch Cropping: Apply cropping to multiple images
  - Batch Background Removal: Remove backgrounds from multiple images
- **Directory Assignment**: Move selected images to specific directories
- **Context Menu**: Right-click context menu for quick access to operations

### 360° Rotation Tool
- **Precision Angular Control**: Fine-tune image rotation with precision using circular slider
- **Visual Angle Indicator**: See exact rotation angle (0-360°) with visual indicator
- **Keyboard Controls**: Use arrow keys to adjust rotation by 1-degree increments
- **Drag-to-Rotate**: Click and drag on the circular slider for intuitive rotation
- **Preview Window**: See real-time preview of rotated image
- **Batch Rotation Mode**: Apply consistent rotation to multiple images sequentially

### Batch Workflow Capabilities
- **Sequential Batch Processing**: Process images one by one with consistent adjustments
- **Progress Tracking**: Visual feedback during batch operations
- **Error Recovery**: Continue batch processing when individual images fail
- **Uniform Operations**: Apply same operations to all selected images

### Enhanced User Interface
- **Grid View Integration**: Seamless transition between single and grid views
- **Toolbar Enhancements**: Additional buttons for new functionality
- **Status Bar Improvements**: More detailed status information during operations
- **Responsive Design**: Adapts to different screen sizes and orientations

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

### 5. Batch Processing
- Comprehensive batch workflows for all major operations
- Multi-image selection and processing capabilities
- Directory management and assignment tools

## Annotation and AI Enhancement Features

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

## Configuration

Settings are stored in `config.json` and can be modified via the Settings window in the UI.

## Usage Tips

1. Use the "Grid View" button to browse multiple images simultaneously  
2. Use the layout options (10, 15, 25, 50) to control how many images appear per view
3. Use the thumbnail size slider to adjust image display size
4. Use Ctrl+click to select multiple images in Grid View
5. Use the right-click context menu for quick access to operations
6. Use the "360° Rotation" tool for precise image rotation adjustments
7. Use "Batch Rotate" to process multiple images with consistent rotation
8. Use "Assign Directory" to move selected images to specific folders
9. Use the "Annotate Image" button to label important objects in your inventory photos
10. Select labels from the dropdown to reuse previously used annotations
11. Use "Sort by Annotations" to automatically organize images by object type
12. Select Qwen3-VL:4b in settings for the best AI identification performance
13. Use "Reverse Image Search" to find similar images on various platforms
14. Configure eBay API credentials in the API Settings tab for enhanced eBay search
15. The AI identification and tagging features will use your custom annotations to provide more accurate results
16. The interactive background removal tool gives you precise control over which parts of the image to keep/remove