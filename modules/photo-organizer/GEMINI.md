# Recovered Treasures Inventory Pipeline - Project Context

## Project Overview
This project is an advanced inventory management system designed for identifying, processing, and cataloging collectible items (stamps, coins, toys, ephemera, etc.) from high-resolution images. It utilizes a multi-stage AI pipeline to detect objects, manage metadata, and prepare items for listing.

## Key Objectives
- **Automated Identification**: Use computer vision and LLMs to identify collectibles.
- **Image Processing**: Deduplication, background removal, cropping, rotation (including 360° fine-tuning).
- **Inventory Management**: JSON-based metadata generation compatible with inventory systems.

## System Architecture

### 1. AI Identification Module (`ai_identification_module.py`)
This is the core intelligence of the system.
- **Primary Logic**: Two-phase identification process to balance cost/speed and accuracy.
  - **Phase 1 (Local/Fast)**: `qwen2-vl-2b` (Local) performs initial detection.
  - **Phase 2 (Cloud/Deep)**: `qwen2-vl-72b` (Cloud) refines details if needed.
- **Fallback Chain**:
  1. `qwen2-vl-72b` (Cloud)
  2. `llava-next-34b` (Cloud)
  3. `internvl2-40b` (Cloud)
  4. `qwen2-vl-2b` (Local fallback)
  5. `internvl2-2b`
  6. `llava:7b-q4`
- **Prompt**: A specialized "Expert Collectibles Identification" prompt is used to enforce strict JSON output with fields for category, condition, era, and quantity.

### 2. Configuration (`config.json`)
Centralized configuration for models and paths.
- **Input Directory**: `D:\C&D PHOTOS\Inventory-PHOTOS`
- **Output Directory**: `H:\INVENTORY`
- **Ollama Base URL**: `http://localhost:11434`

### 3. User Interface (`new_main.py`)
A Tkinter-based GUI for interactive management.
- **Grid View**: Batch selection and processing.
- **Tools**: Manual annotation, 360° rotation, cropping.

## Key Files
- `ai_identification_module.py`: Main script for the AI pipeline.
- `config.json`: Configuration settings.
- `settings.py`: UI settings manager.
- `README_enhanced.md`: Detailed documentation of features.
- `main_pipeline.py` / `run_inventory_pipeline.bat`: Execution scripts.

## Operational Workflows

### Running the Pipeline
To start the automated identification process:
```bash
python ai_identification_module.py
```
*Note: Ensure Ollama is running and the required models are pulled.*

### Two-Phase Identification
The system defaults to a **Two-Phase** approach:
1.  **Local Check**: Runs a lightweight model (2B) to check for items.
2.  **Refinement**: If items are found or validation is needed, it promotes the task to the heavy cloud model (72B).

## Development Notes
- **Dependencies**: Requires `rembg`, `opencv-python`, `Pillow`, `requests`.
- **Environment**: Python 3.10+ recommended.
- **Ollama**: Must be accessible at the configured URL.

## Current Goals
- Refine the JSON output accuracy.
- Ensure fallback models trigger correctly upon failure.
- Optimize processing speed for large batches.
