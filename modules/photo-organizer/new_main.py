"""
Completely refactored Image Cleaning Application for Inventory Photos
Features:
- Deduplication (100% matches)
- Automatic image rotation
- Background removal with multiple options
- Intelligent cropping with manual tool
- AI identification
- Reverse image search
- AI-based auto-tagging
- Settings page
- Memory-optimized processing for Intel i7-4770
"""
import os
import sys
import json
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinter import simpledialog
from pathlib import Path
import threading
from typing import List, Optional, Dict, Any
import concurrent.futures
import multiprocessing
from queue import Queue
import time
import gc

# Import PIL for image handling
from PIL import Image, ImageTk
import PIL.ImageGrab

# Import memory optimization utilities
from memory_optimized_processing import (
    MemoryOptimizedProcessor,
    batch_process_optimized,
    create_size_optimizer
)

# Import progress tracking utilities
from progress_tracking import (
    ProgressTracker,
    BatchProcessor,
    create_progress_callback
)

# Import performance monitoring
from performance_monitoring import (
    start_performance_monitoring,
    stop_performance_monitoring,
    get_optimal_settings,
    is_likely_i7_4770_system
)

# Import caching and resource management
from caching_and_resource_management import (
    get_resource_manager,
    process_with_caching,
    get_caching_stats,
    clear_cache,
    force_resource_cleanup
)

# Configuration management
class ConfigManager:
    def __init__(self, config_path: str = "config.json"):
        self.config_path = config_path
        self.config = self.load_config()
        self.max_workers = min(4, multiprocessing.cpu_count())  # Optimize for i7-4770

    def load_config(self) -> Dict[str, Any]:
        """Load configuration from JSON file"""
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r') as f:
                    content = f.read()
                    if content.strip():  # Check if file has content
                        return json.loads(content)
                    else:
                        print("Config file is empty, returning defaults")
                        return self.get_default_config()
        except json.JSONDecodeError as e:
            print(f"Invalid JSON in config file: {e}")
        except PermissionError as e:
            print(f"Permission denied accessing config: {e}")
        except OSError as e:
            print(f"OS error loading config: {e}")
        except Exception as e:
            print(f"Unexpected error loading config: {e}")

        # Return default configuration
        return self.get_default_config()

    def save_config(self) -> None:
        """Save current configuration to file"""
        try:
            # Ensure the directory exists
            config_dir = os.path.dirname(self.config_path)
            if config_dir:  # Only try to create directory if path has a directory component
                os.makedirs(config_dir, exist_ok=True)

            with open(self.config_path, 'w') as f:
                json.dump(self.config, f, indent=4)
        except PermissionError as e:
            print(f"Permission denied saving config: {e}")
        except OSError as e:
            print(f"OS error saving config: {e}")
        except Exception as e:
            print(f"Unexpected error saving config: {e}")

    def get_default_config(self) -> Dict[str, Any]:
        """Return default configuration"""
        return {
            "general": {
                "max_width": 1920,
                "max_height": 1080,
                "quality": 95
            },
            "deduplication": {
                "algorithm": "phash",
                "threshold": 0.95
            },
            "rotation": {
                "enabled": True,
                "method": "auto"
            },
            "background_removal": {
                "enabled": True,
                "method": "rembg",  # Options: "rembg", "opencv", "skip"
                "max_workers": 4    # Optimize for i7-4770
            },
            "cropping": {
                "enabled": True,
                "aspect_ratio": "free",
                "padding": 10,
                "max_workers": 4
            },
            "ai_identification": {
                "enabled": False,
                "model": "llava",
                "prompt_template": "Describe this image in detail, focusing on the object's category, color, and features."
            },
            "tagging": {
                "enabled": False,
                "method": "similarity",
                "similarity_threshold": 0.7
            },
            "performance": {
                "max_workers": 4,
                "chunk_size": 6,
                "memory_limit_percent": 75,
                "cpu_limit_percent": 90,
                "use_memory_optimization": True
            }
        }

    def get(self, key: str, default=None) -> Any:
        """Get configuration value with dot notation (e.g., 'general.max_width')"""
        try:
            keys = key.split('.')
            value = self.config

            for k in keys:
                if isinstance(value, dict) and k in value:
                    value = value[k]
                else:
                    return default

            return value
        except TypeError:
            # If config is not a dict, return default
            return default
        except Exception:
            # For any other error, return default
            return default

    def set(self, key: str, value: Any) -> None:
        """Set configuration value with dot notation"""
        try:
            keys = key.split('.')
            config_ref = self.config

            for k in keys[:-1]:
                if not isinstance(config_ref, dict):
                    config_ref = {}
                if k not in config_ref:
                    config_ref[k] = {}
                config_ref = config_ref[k]

            config_ref[keys[-1]] = value
            self.save_config()
        except Exception as e:
            print(f"Error setting config value {key}: {e}")

class ImageProcessingManager:
    """Manager for all image processing modules with dependency fallbacks and optimized performance for i7-4770"""

    def __init__(self, config_manager: ConfigManager):
        self.config = config_manager
        self.modules = {}
        self._initialize_modules()

        # Use performance settings from config or defaults for i7-4770
        self.max_workers = config_manager.get('performance.max_workers', 4)
        self.chunk_size = config_manager.get('performance.chunk_size', 6)

        # Ensure max workers doesn't exceed system capabilities
        import multiprocessing
        self.max_workers = min(self.max_workers, multiprocessing.cpu_count())

        # Create batch processor with optimized settings
        self.batch_processor = BatchProcessor(
            max_workers=self.max_workers,
            chunk_size=self.chunk_size
        )

        # Initialize caching and resource management
        self.resource_manager = get_resource_manager()
        self.use_caching = config_manager.get('performance.use_memory_optimization', True)

    def _initialize_modules(self):
        """Initialize all image processing modules with fallbacks"""
        try:
            self.modules['rotation'] = self._init_rotation_module()
        except Exception as e:
            print(f"Error initializing rotation module: {e}")
            self.modules['rotation'] = self._fallback_rotation_module()

        # Background removal has been removed from this version
        self.modules['background_removal'] = None

        try:
            self.modules['cropping'] = self._init_cropping_module()
        except Exception as e:
            print(f"Error initializing cropping module: {e}")
            self.modules['cropping'] = self._fallback_cropping_module()

        try:
            self.modules['deduplication'] = self._init_deduplication_module()
        except Exception as e:
            print(f"Error initializing deduplication module: {e}")
            self.modules['deduplication'] = self._fallback_deduplication_module()

        try:
            self.modules['ai_identification'] = self._init_ai_identification_module()
        except Exception as e:
            print(f"Error initializing AI identification module: {e}")
            self.modules['ai_identification'] = self._fallback_ai_identification_module()

        try:
            self.modules['tagging'] = self._init_tagging_module()
        except Exception as e:
            print(f"Error initializing tagging module: {e}")
            self.modules['tagging'] = self._fallback_tagging_module()

        try:
            self.modules['annotation'] = self._init_annotation_module()
        except Exception as e:
            print(f"Error initializing annotation module: {e}")
            self.modules['annotation'] = None

        try:
            self.modules['annotation_sorter'] = self._init_annotation_sorter_module()
        except Exception as e:
            print(f"Error initializing annotation sorter module: {e}")
            self.modules['annotation_sorter'] = None

        try:
            self.modules['multi_image'] = self._init_multi_image_module()
        except Exception as e:
            print(f"Error initializing multi image module: {e}")
            self.modules['multi_image'] = None

        try:
            self.modules['reverse_search'] = self._init_reverse_search_module()
        except Exception as e:
            print(f"Error initializing reverse search module: {e}")
            self.modules['reverse_search'] = None

        self.modules['heic_converter'] = self._init_heic_converter_module()

    def _fallback_rotation_module(self):
        """Fallback rotation module"""
        try:
            from rotation_module import FallbackRotationModule
            return FallbackRotationModule()
        except ImportError:
            # Ultimate fallback
            class MinimalFallbackRotationModule:
                def process_single(self, input_path: str, output_path: str = None) -> str:
                    return input_path
                def process_batch(self, image_paths: List[str], progress_callback=None) -> List[str]:
                    if progress_callback:
                        for i, path in enumerate(image_paths):
                            progress_callback(i + 1, len(image_paths), "Rotation")
                    return image_paths
            return MinimalFallbackRotationModule()

    def _fallback_background_removal_module(self):
        """Fallback background removal module"""
        try:
            from background_removal_module import SkipBackgroundRemovalModule
            return SkipBackgroundRemovalModule()
        except ImportError:
            # Ultimate fallback
            class MinimalFallbackBackgroundRemovalModule:
                def process_single(self, input_path: str, output_path: str = None) -> str:
                    return input_path
                def process_batch(self, image_paths: List[str], progress_callback=None) -> List[str]:
                    if progress_callback:
                        for i, path in enumerate(image_paths):
                            progress_callback(i + 1, len(image_paths), "Background Removal")
                    return image_paths
            return MinimalFallbackBackgroundRemovalModule()

    def _fallback_cropping_module(self):
        """Fallback cropping module"""
        try:
            from cropping_module import FallbackCroppingModule
            return FallbackCroppingModule()
        except ImportError:
            # Ultimate fallback
            class MinimalFallbackCroppingModule:
                def process_single(self, input_path: str, output_path: str = None) -> str:
                    return input_path
                def process_batch(self, image_paths: List[str], progress_callback=None) -> List[str]:
                    if progress_callback:
                        for i, path in enumerate(image_paths):
                            progress_callback(i + 1, len(image_paths), "Cropping")
                    return image_paths
            return MinimalFallbackCroppingModule()

    def _fallback_deduplication_module(self):
        """Fallback deduplication module"""
        try:
            from deduplication_module import FallbackDeduplicationModule
            return FallbackDeduplicationModule()
        except ImportError:
            # Ultimate fallback
            class MinimalFallbackDeduplicationModule:
                def find_duplicates(self, directory: str):
                    return [], []
            return MinimalFallbackDeduplicationModule()

    def _fallback_ai_identification_module(self):
        """Fallback AI identification module"""
        try:
            from ai_identification_module import FallbackAIIdentificationModule
            return FallbackAIIdentificationModule(self.config)
        except ImportError:
            # Ultimate fallback
            class MinimalFallbackAIIdentificationModule:
                def __init__(self, config_manager):
                    self.config = config_manager
                def identify(self, image_path: str) -> str:
                    return "AI identification not available"
            return MinimalFallbackAIIdentificationModule(self.config)

    def _fallback_tagging_module(self):
        """Fallback tagging module"""
        try:
            from tagging_module import FallbackTaggingModule
            return FallbackTaggingModule(self.config)
        except ImportError:
            # Ultimate fallback
            class MinimalFallbackTaggingModule:
                def __init__(self, config_manager):
                    self.config = config_manager
                def tag(self, image_path: str) -> List[str]:
                    return ["unknown"]
                def batch_tag(self, image_paths: List[str], progress_callback=None) -> List[List[str]]:
                    all_tags = [["unknown"]] * len(image_paths)
                    if progress_callback:
                        for i, path in enumerate(image_paths):
                            progress_callback(i + 1, len(image_paths), "Tagging")
                    return all_tags
            return MinimalFallbackTaggingModule(self.config)

    def _init_rotation_module(self):
        """Initialize rotation module with fallbacks"""
        try:
            from rotation_module import RotationModule
            return RotationModule(self.config)
        except ImportError:
            print("Rotation module not available, using fallback")
            return FallbackRotationModule()

    def _init_background_removal_module(self):
        """Initialize background removal module with fallbacks"""
        method = self.config.get('background_removal.method', 'skip')
        if method == 'rembg':
            try:
                from background_removal_module import BackgroundRemovalModule
                return BackgroundRemovalModule(self.config)
            except ImportError:
                print("Background removal (rembg) not available, falling back to OpenCV")
                try:
                    from background_removal_cv2 import OpenCVBackgroundRemovalModule
                    return OpenCVBackgroundRemovalModule(self.config)
                except ImportError:
                    print("OpenCV background removal not available, using skip")
                    return SkipBackgroundRemovalModule()
        elif method == 'opencv':
            try:
                from background_removal_cv2 import OpenCVBackgroundRemovalModule
                return OpenCVBackgroundRemovalModule(self.config)
            except ImportError:
                print("OpenCV background removal not available, using skip")
                return SkipBackgroundRemovalModule()
        else:
            return SkipBackgroundRemovalModule()

    def _init_cropping_module(self):
        """Initialize cropping module with fallbacks"""
        try:
            from cropping_module import CroppingModule
            return CroppingModule(self.config)
        except ImportError:
            print("Cropping module not available, using fallback")
            return FallbackCroppingModule()

    def _init_deduplication_module(self):
        """Initialize deduplication module with fallbacks"""
        try:
            from deduplication_module import DeduplicationModule
            return DeduplicationModule(self.config)
        except ImportError:
            print("Deduplication module not available, using fallback")
            return FallbackDeduplicationModule()

    def _init_ai_identification_module(self):
        """Initialize AI identification module with fallbacks"""
        enabled = self.config.get('ai_identification.enabled', False)
        if enabled:
            try:
                from ai_identification_module import AIIdentificationModule
                return AIIdentificationModule(self.config)
            except ImportError:
                print("AI identification not available, using fallback")
                return FallbackAIIdentificationModule()
        else:
            return FallbackAIIdentificationModule()

    def _init_tagging_module(self):
        """Initialize tagging module with fallbacks"""
        enabled = self.config.get('tagging.enabled', False)
        if enabled:
            try:
                from tagging_module import TaggingModule
                return TaggingModule(self.config)
            except ImportError:
                print("Tagging module not available, using fallback")
                return FallbackTaggingModule()
        else:
            return FallbackTaggingModule()

    def _init_annotation_module(self):
        """Initialize annotation module"""
        try:
            from annotation_tool import AnnotationManager
            return AnnotationManager(self.config)
        except ImportError:
            print("Annotation tool not available")
            return None

    def _init_annotation_sorter_module(self):
        """Initialize annotation-based sorter"""
        try:
            from annotation_sorter import AnnotationBasedImageSorter
            return AnnotationBasedImageSorter(self.config)
        except ImportError:
            print("Annotation sorter not available")
            return None

    def _init_multi_image_module(self):
        """Initialize multi-image grid module"""
        try:
            from multi_image_view import MultiImageGridManager
            return MultiImageGridManager(self.config)
        except ImportError:
            print("Multi-image grid module not available")
            return None

    def _init_reverse_search_module(self):
        """Initialize reverse image search module"""
        try:
            from reverse_image_search import ReverseImageSearchModule
            return ReverseImageSearchModule(self.config)
        except ImportError:
            print("Reverse image search module not available")
            return None

    def _init_heic_converter_module(self):
        """Initialize HEIC converter module"""
        try:
            from heic_converter import HeicConverter
            return HeicConverter()
        except ImportError:
            print("HEIC converter module not available")
            return None
    
    def get_module(self, module_name: str):
        """Get a specific module with fallback handling"""
        try:
            module = self.modules.get(module_name)
            if module is None:
                print(f"Module {module_name} not available")
                # Return a minimal fallback module for each type
                if module_name == 'rotation':
                    class MinimalRotationModule:
                        def process_single(self, input_path: str, output_path: str = None) -> str:
                            return input_path
                        def process_batch(self, image_paths: List[str], progress_callback=None) -> List[str]:
                            if progress_callback:
                                for i, path in enumerate(image_paths):
                                    progress_callback(i + 1, len(image_paths), "Rotation")
                            return image_paths
                    return MinimalRotationModule()
                elif module_name == 'background_removal':
                    return None
                elif module_name == 'cropping':
                    class MinimalCroppingModule:
                        def process_single(self, input_path: str, output_path: str = None) -> str:
                            return input_path
                        def process_batch(self, image_paths: List[str], progress_callback=None) -> List[str]:
                            if progress_callback:
                                for i, path in enumerate(image_paths):
                                    progress_callback(i + 1, len(image_paths), "Cropping")
                            return image_paths
                    return MinimalCroppingModule()
                elif module_name == 'ai_identification':
                    class MinimalAIIdentificationModule:
                        def identify(self, image_path: str) -> str:
                            return "AI identification not available"
                    return MinimalAIIdentificationModule()
                elif module_name == 'tagging':
                    class MinimalTaggingModule:
                        def tag(self, image_path: str) -> List[str]:
                            return ["unknown"]
                        def batch_tag(self, image_paths: List[str], progress_callback=None) -> List[List[str]]:
                            all_tags = [["unknown"]] * len(image_paths)
                            if progress_callback:
                                for i, path in enumerate(image_paths):
                                    progress_callback(i + 1, len(image_paths), "Tagging")
                            return all_tags
                    return MinimalTaggingModule()
                # For all other modules, return None to indicate they're not available
                return None
            return module
        except Exception as e:
            print(f"Error getting module {module_name}: {e}")
            return None
    
    def process_single_image(self, image_path: str, options: Dict[str, Any]) -> bool:
        """Process a single image with selected options in an optimized sequence with caching"""
        import os

        success = True

        # Get all required modules first to avoid repeated lookups
        rotation_module = self.get_module('rotation') if options.get('rotation', False) else None
        cropping_module = self.get_module('cropping') if options.get('cropping', False) else None
        ai_identify_module = self.get_module('ai_identification') if options.get('identify', False) else None
        tagging_module = self.get_module('tagging') if options.get('tagging', False) else None

        # Check if the image file exists before processing
        if not os.path.exists(image_path):
            print(f"Image file does not exist: {image_path}")
            return False

        # Process operations with caching if enabled
        operations = []

        # Build operations list (without background removal)
        if rotation_module:
            operations.append(('rotation', rotation_module, (image_path,)))
        if cropping_module:
            operations.append(('cropping', cropping_module, (image_path, image_path)))
        if ai_identify_module:
            operations.append(('ai_identification', ai_identify_module, (image_path,)))
        if tagging_module:
            operations.append(('tagging', tagging_module, (image_path,)))

        # Execute operations
        for op_name, module, args in operations:
            try:
                if self.use_caching and op_name in ['rotation', 'cropping']:
                    # Use caching for file-modifying operations (excluding background removal)
                    def process_func():
                        if op_name in ['rotation', 'cropping']:
                            return module.process_single(*args)
                        elif op_name == 'ai_identification':
                            return module.identify(*args)
                        elif op_name == 'tagging':
                            return module.tag(*args)
                        return None

                    # Use caching with operation-specific keys
                    cache_key = f"{op_name}_{os.path.getmtime(image_path) if os.path.exists(image_path) else time.time()}"
                    result = process_with_caching(image_path, cache_key, process_func)

                    if result is not None:
                        if op_name in ['rotation', 'cropping']:
                            if result != image_path:
                                print(f"{op_name.replace('_', ' ').title()} completed: {result}")
                        elif op_name == 'ai_identification':
                            print(f"AI identification: {result}")
                        elif op_name == 'tagging':
                            print(f"Tags generated: {result}")
                else:
                    # Execute without caching
                    if op_name in ['rotation', 'cropping']:
                        result = module.process_single(*args)
                        if result != image_path:
                            print(f"{op_name.replace('_', ' ').title()} completed: {result}")
                    elif op_name == 'ai_identification':
                        result = module.identify(*args)
                        print(f"AI identification: {result}")
                    elif op_name == 'tagging':
                        tags = module.tag(*args)
                        print(f"Tags generated: {tags}")
            except Exception as e:
                print(f"{op_name.replace('_', ' ').title()} failed for {image_path}: {e}")
                success = False
                # Continue processing other operations even if one fails

        return success
    
    def batch_process(self, image_paths: List[str], options: Dict[str, Any], progress_callback=None) -> bool:
        """Batch process multiple images with optimized concurrent processing for i7-4770"""
        success = True
        total = len(image_paths)

        # Process each type of operation separately to handle dependencies
        # First, handle file-modifying operations
        modifying_operations = []
        if options.get('rotation', False):
            modifying_operations.append(('rotation', image_paths))
        if options.get('cropping', False):
            modifying_operations.append(('cropping', image_paths))

        for op_name, paths in modifying_operations:
            module = self.get_module(op_name)
            if module:
                with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                    future_to_path = {
                        executor.submit(module.process_single, path, path): path
                        for path in paths
                    }

                    completed = 0
                    for future in concurrent.futures.as_completed(future_to_path):
                        path = future_to_path[future]
                        try:
                            result = future.result(timeout=60)
                            completed += 1
                            if progress_callback:
                                progress_callback(completed, total, f"Processing ({op_name})")
                        except concurrent.futures.TimeoutError:
                            print(f"Operation timed out for {path} - {op_name}")
                            success = False
                        except Exception as e:
                            print(f"Error processing {path} for {op_name}: {e}")
                            success = False

        # Then, handle non-file-modifying operations that can use tag information
        info_operations = []
        if options.get('identify', False):
            info_operations.append(('ai_identification', image_paths))
        if options.get('tagging', False):
            info_operations.append(('tagging', image_paths))

        for op_name, paths in info_operations:
            module = self.get_module(op_name)
            if module:
                if op_name == 'ai_identification':
                    # For AI identification, get tags if available to provide context
                    tags_for_paths = []
                    if hasattr(self, 'app') and hasattr(self.app, 'tagging_system'):
                        for path in paths:
                            try:
                                tags = self.app.tagging_system.get_image_tags(path)
                                if tags:
                                    tags_for_paths.append(tags[0])  # Use first tag
                                else:
                                    tags_for_paths.append("")  # No tag
                            except:
                                tags_for_paths.append("")  # No tag
                    else:
                        tags_for_paths = [""] * len(paths)

                    # Use batch identification with tag context
                    try:
                        result = module.batch_identify(paths, tags=tags_for_paths, progress_callback=progress_callback)
                    except Exception as e:
                        print(f"Error in batch AI identification: {e}")
                        # Fallback to individual processing
                        for i, path in enumerate(paths):
                            try:
                                result = module.identify(path)
                                if progress_callback:
                                    progress_callback(i + 1, len(paths), f"AI Identification")
                            except Exception as e:
                                print(f"Error identifying {path}: {e}")
                                success = False
                elif op_name == 'tagging':
                    for i, path in enumerate(paths):
                        try:
                            result = module.tag(path)
                            if progress_callback:
                                progress_callback(i + 1, len(paths), f"Tagging")
                        except Exception as e:
                            print(f"Error tagging {path}: {e}")
                            success = False

        return success

    def _process_single_with_module(self, module, operation_name: str, input_path: str, output_path: str):
        """Helper method to process a single image with a specific module"""
        if operation_name in ['rotation', 'background_removal', 'cropping']:
            return module.process_single(input_path, output_path)
        elif operation_name == 'ai_identification':
            return module.identify(input_path)
        elif operation_name == 'tagging':
            return module.tag(input_path)
        return None

    def optimized_batch_process(self, image_paths: List[str], options: Dict[str, Any],
                              progress_callback=None, chunk_size: int = None) -> bool:
        """Optimized batch processing with memory management for i7-4770"""
        if chunk_size is None:
            # Optimize chunk size based on available resources and image count
            chunk_size = max(1, min(8, len(image_paths) // self.max_workers))
            if chunk_size < 3:
                chunk_size = 3  # Minimum chunk size
            elif chunk_size > 10:
                chunk_size = 10  # Maximum chunk size to manage memory

        success = True
        total = len(image_paths)
        processed = 0

        # Create memory-optimized processor
        memory_processor = MemoryOptimizedProcessor(max_memory_percent=70.0, chunk_size=chunk_size)

        # Process with memory optimization
        for i in range(0, len(image_paths), chunk_size):
            chunk = image_paths[i:i + chunk_size]

            # Dynamically adjust processing based on system resources
            def process_chunk_item(image_path: str):
                return self.process_single_image(image_path, options)

            # Use memory-optimized processing
            chunk_results = memory_processor.process_with_memory_management(
                chunk,
                process_chunk_item,
                progress_callback
            )

            chunk_success = all(chunk_results) if chunk_results else True
            success = success and chunk_success
            processed += len(chunk)

            if progress_callback:
                progress_callback(processed, total, "Processing batch")

            # Force garbage collection between chunks
            gc.collect()

        return success

    def batch_rotate_images(self, image_paths: List[str], angle: float, progress_callback=None) -> bool:
        """Batch rotate multiple images by a specific angle with optimized processing for i7-4770"""
        success = True

        # Use ThreadPoolExecutor to process multiple images at once
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all rotation tasks
            future_to_path = {
                executor.submit(self._rotate_single_image, path, angle): path
                for path in image_paths
            }

            # Process results with progress tracking
            completed = 0
            for future in concurrent.futures.as_completed(future_to_path):
                path = future_to_path[future]
                try:
                    result = future.result(timeout=30)  # 30 second timeout
                    completed += 1
                    if progress_callback:
                        progress_callback(completed, len(image_paths), f"Rotating {angle}°")
                except concurrent.futures.TimeoutError:
                    print(f"Rotation timed out for {path}")
                    success = False
                except Exception as e:
                    print(f"Rotation failed for {path}: {e}")
                    success = False

        return success

    def _rotate_single_image(self, path: str, angle: float):
        """Helper method to rotate a single image"""
        try:
            with Image.open(path) as img:
                rotated_img = img.rotate(angle, expand=True)
                rotated_img.save(path)
        except Exception as e:
            raise e

    def batch_process_operation(self, image_paths: List[str], operation: str, progress_callback=None, **kwargs) -> bool:
        """Batch process images with a specific operation, optimized for i7-4770"""
        success = True

        try:
            if operation == "rotate":
                angle = kwargs.get('angle', 0)
                return self.batch_rotate_images(image_paths, angle, progress_callback)

            # Use ThreadPoolExecutor for parallel processing
            with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                future_to_path = {}

                for path in image_paths:
                    if operation == "crop":
                        module = self.get_module('cropping')
                        if module:
                            future = executor.submit(module.process_single, path, path)
                            future_to_path[future] = path
                    elif operation == "background_removal":
                        module = self.get_module('background_removal')
                        if module:
                            future = executor.submit(module.process_single, path, path)
                            future_to_path[future] = path
                    elif operation == "annotate":
                        module = self.get_module('annotation')
                        if module:
                            # This would be implemented based on annotation module
                            pass
                    elif operation == "tag":
                        module = self.get_module('tagging')
                        if module:
                            future = executor.submit(module.tag, path)
                            future_to_path[future] = path
                    elif operation == "identify":
                        module = self.get_module('ai_identification')
                        if module:
                            future = executor.submit(module.identify, path)
                            future_to_path[future] = path

                # Process results with progress tracking
                completed = 0
                for future in concurrent.futures.as_completed(future_to_path):
                    path = future_to_path[future]
                    try:
                        result = future.result(timeout=60)  # 60 second timeout
                        completed += 1
                        if progress_callback:
                            progress_callback(completed, len(image_paths), operation.title())
                    except concurrent.futures.TimeoutError:
                        print(f"Operation timed out for {path}")
                        success = False
                    except Exception as e:
                        print(f"{operation.title()} failed for {path}: {e}")
                        success = False

        except Exception as e:
            print(f"Batch {operation} failed: {e}")
            success = False

        return success

# Fallback modules for when dependencies aren't available
class BaseFallbackModule:
    def process_single(self, input_path: str, output_path: str = None) -> str:
        return input_path
    
    def process_batch(self, image_paths: List[str], progress_callback=None) -> List[str]:
        if progress_callback:
            for i, path in enumerate(image_paths):
                progress_callback(i + 1, len(image_paths), "Processing")
        return image_paths

class FallbackRotationModule(BaseFallbackModule):
    def process_single(self, input_path: str, output_path: str = None) -> str:
        return input_path  # No rotation
    
    def process_batch(self, image_paths: List[str], progress_callback=None) -> List[str]:
        if progress_callback:
            for i, path in enumerate(image_paths):
                progress_callback(i + 1, len(image_paths), "Rotation")
        return image_paths

class FallbackCroppingModule(BaseFallbackModule):
    def process_single(self, input_path: str, output_path: str = None) -> str:
        return input_path  # No cropping
    
    def process_batch(self, image_paths: List[str], progress_callback=None) -> List[str]:
        if progress_callback:
            for i, path in enumerate(image_paths):
                progress_callback(i + 1, len(image_paths), "Cropping")
        return image_paths

class SkipBackgroundRemovalModule(BaseFallbackModule):
    def process_single(self, input_path: str, output_path: str = None) -> str:
        return input_path  # Skip background removal
    
    def process_batch(self, image_paths: List[str], progress_callback=None) -> List[str]:
        if progress_callback:
            for i, path in enumerate(image_paths):
                progress_callback(i + 1, len(image_paths), "Background Removal")
        return image_paths

class FallbackDeduplicationModule(BaseFallbackModule):
    def find_duplicates(self, directory: str):
        # Return empty list - no duplicates found
        return [], []

class FallbackAIIdentificationModule(BaseFallbackModule):
    def identify(self, image_path: str) -> str:
        return "AI identification not available"

class FallbackTaggingModule(BaseFallbackModule):
    def tag(self, image_path: str) -> List[str]:
        return ["tagging_not_available"]

class ImageCleaningApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Inventory Image Cleaner - Refactored")
        self.root.geometry("1400x800")
        
        # Initialize configuration
        self.config_manager = ConfigManager()
        
        # Initialize processing manager
        self.processing_manager = ImageProcessingManager(self.config_manager)

        # Status callback for long-running operations
        self.progress_callback = self.update_status_from_thread
        
        # Variables
        self.source_dir = tk.StringVar()
        self.target_dir = tk.StringVar()
        self.selected_subdir = tk.StringVar(value="(All)")
        self.image_files = []
        self.current_image_index = 0
        self.current_image_tk = None
        
        # Processing options (without background removal)
        self.rotation_var = tk.BooleanVar(value=self.config_manager.get('rotation.enabled', True))
        self.cropping_var = tk.BooleanVar(value=self.config_manager.get('cropping.enabled', True))
        self.identify_var = tk.BooleanVar(value=self.config_manager.get('ai_identification.enabled', False))
        self.tagging_var = tk.BooleanVar(value=self.config_manager.get('tagging.enabled', False))

        # Multi-selection and tagging variables
        self.selected_images = []  # Track selected images
        self.current_tag_var = tk.StringVar(value="")
        
        # Create widgets
        self.create_widgets()
    
    def create_widgets(self):
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(2, weight=1)
        
        # Configuration frame
        self.create_config_frame(main_frame)
        
        # Control buttons
        self.create_control_buttons(main_frame)
        
        # Main content area
        content_frame = ttk.Frame(main_frame)
        content_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10)
        content_frame.columnconfigure(0, weight=2)
        content_frame.columnconfigure(1, weight=1)
        content_frame.rowconfigure(0, weight=1)
        
        # Image display area
        self.create_image_display_area(content_frame)
        
        # Processing options
        self.create_processing_options(content_frame)
        
        # Status bar
        self.create_status_bar(main_frame)

    def update_status_from_thread(self, current, total, operation):
        """Update status from a background thread"""
        self.root.after(0, lambda: self.status_var.set(f"Processing {operation}: {current}/{total}"))
    
    def create_config_frame(self, parent):
        config_frame = ttk.LabelFrame(parent, text="Configuration", padding="10")
        config_frame.grid(row=0, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        config_frame.columnconfigure(1, weight=1)
        
        # Source directory
        ttk.Label(config_frame, text="Source Directory:").grid(row=0, column=0, sticky=tk.W, padx=(0, 5))
        source_entry = ttk.Entry(config_frame, textvariable=self.source_dir, width=50)
        source_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(0, 5))
        ttk.Button(config_frame, text="Browse", command=self.browse_source).grid(row=0, column=2)
        
        # Subdirectory selection
        ttk.Label(config_frame, text="Subdirectory:").grid(row=1, column=0, sticky=tk.W, padx=(0, 5), pady=(5, 0))
        self.subdir_combo = ttk.Combobox(config_frame, textvariable=self.selected_subdir, width=47, state="readonly")
        self.subdir_combo.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(0, 5), pady=(5, 0))
        ttk.Button(config_frame, text="Refresh", command=self.refresh_subdirs).grid(row=1, column=2, pady=(5, 0))
        
        # Target directory
        ttk.Label(config_frame, text="Target Directory:").grid(row=2, column=0, sticky=tk.W, padx=(0, 5), pady=(5, 0))
        ttk.Entry(config_frame, textvariable=self.target_dir, width=50).grid(row=2, column=1, sticky=(tk.W, tk.E), padx=(0, 5), pady=(5, 0))
        ttk.Button(config_frame, text="Browse", command=self.browse_target).grid(row=2, column=2, pady=(5, 0))
        
        # Configure column weights
        config_frame.columnconfigure(1, weight=1)
    
    def create_control_buttons(self, parent):
        controls_frame = ttk.Frame(parent)
        controls_frame.grid(row=1, column=0, columnspan=3, pady=(0, 10))
        
        ttk.Button(controls_frame, text="Load Images", command=self.load_images).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(controls_frame, text="Deduplicate", command=self.deduplicate).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(controls_frame, text="Process All", command=self.process_all).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(controls_frame, text="Settings", command=self.open_settings).pack(side=tk.LEFT, padx=(0, 5))
    
    def create_image_display_area(self, parent):
        image_frame = ttk.LabelFrame(parent, text="Image Preview", padding="10")
        image_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 10))
        image_frame.columnconfigure(0, weight=1)
        image_frame.rowconfigure(0, weight=1)
        
        # Image label
        self.image_label = ttk.Label(image_frame, text="No image loaded", anchor=tk.CENTER)
        self.image_label.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Navigation and editing
        bottom_frame = ttk.Frame(image_frame)
        bottom_frame.grid(row=1, column=0, pady=(10, 0), sticky=(tk.W, tk.E))
        
        # Navigation
        nav_frame = ttk.Frame(bottom_frame)
        nav_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        ttk.Button(nav_frame, text="Previous", command=self.prev_image).pack(side=tk.LEFT, padx=(0, 5))
        self.image_counter = ttk.Label(nav_frame, text="0/0")
        self.image_counter.pack(side=tk.LEFT, padx=5)
        ttk.Button(nav_frame, text="Next", command=self.next_image).pack(side=tk.LEFT, padx=(5, 0))
        
        # Manual editing tools
        edit_frame = ttk.Frame(bottom_frame)
        edit_frame.pack(side=tk.RIGHT)
        
        # Rotation buttons
        rotation_frame = ttk.Frame(edit_frame)
        rotation_frame.pack(side=tk.LEFT, padx=(0, 10))
        ttk.Label(rotation_frame, text="Rotation:").pack()
        ttk.Button(rotation_frame, text="90°", command=lambda: self.manual_rotate(90)).pack(pady=1)
        ttk.Button(rotation_frame, text="180°", command=lambda: self.manual_rotate(180)).pack(pady=1)
        ttk.Button(rotation_frame, text="270°", command=lambda: self.manual_rotate(270)).pack(pady=1)
        
        # Crop button
        crop_frame = ttk.Frame(edit_frame)
        crop_frame.pack(side=tk.LEFT)
        ttk.Button(crop_frame, text="Crop Tool", command=self.open_crop_tool).pack(pady=2)
    
    def create_processing_options(self, parent):
        options_frame = ttk.LabelFrame(parent, text="Processing Options", padding="10")
        options_frame.grid(row=0, column=1, sticky=(tk.W, tk.E, tk.N, tk.S))

        # Multi-selection and tagging controls
        tag_frame = ttk.LabelFrame(options_frame, text="Multi-Select & Tagging", padding="5")
        tag_frame.pack(fill=tk.X, pady=(0, 10))

        # Tag input
        ttk.Label(tag_frame, text="Tag:").pack(anchor=tk.W)
        tag_entry = ttk.Entry(tag_frame, textvariable=self.current_tag_var, width=20)
        tag_entry.pack(fill=tk.X, pady=(0, 5))
        tag_entry.bind('<Return>', lambda e: self.assign_tag_to_selection())

        # Multi-selection buttons
        btn_frame = ttk.Frame(tag_frame)
        btn_frame.pack(fill=tk.X)

        ttk.Button(btn_frame, text="Select All", command=self.select_all_images).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="Clear Selection", command=self.clear_selection).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="Assign Tag", command=self.assign_tag_to_selection).pack(side=tk.LEFT, padx=(0, 5))

        # Selected count display
        self.selected_count_var = tk.StringVar(value="0 selected")
        ttk.Label(tag_frame, textvariable=self.selected_count_var, foreground="blue").pack(anchor=tk.W)
        
        # Checkbuttons for other processing options
        ttk.Checkbutton(options_frame, text="Auto Rotate", variable=self.rotation_var).pack(anchor=tk.W, pady=2)
        ttk.Checkbutton(options_frame, text="Intelligent Crop", variable=self.cropping_var).pack(anchor=tk.W, pady=2)
        ttk.Checkbutton(options_frame, text="AI Identify", variable=self.identify_var).pack(anchor=tk.W, pady=2)
        ttk.Checkbutton(options_frame, text="Auto Tag", variable=self.tagging_var).pack(anchor=tk.W, pady=2)
        
        # Process single image button
        ttk.Button(options_frame, text="Process Current Image", command=self.process_current).pack(pady=(10, 5))

        # Process selected images button
        ttk.Button(options_frame, text="Process Selected Images", command=self.process_selected_images).pack(pady=5)

        # Annotation buttons
        ttk.Button(options_frame, text="Annotate Image", command=self.annotate_current_image).pack(pady=5)
        ttk.Button(options_frame, text="Sort by Annotations", command=self.sort_by_annotations).pack(pady=5)

        # Grid view button
        ttk.Button(options_frame, text="Grid View", command=self.show_grid_view).pack(pady=5)

        # 360-degree rotation tool
        ttk.Button(options_frame, text="360° Rotation", command=self.open_rotation_360_tool).pack(pady=5)

        # Reverse image search button
        ttk.Button(options_frame, text="Reverse Image Search", command=self.reverse_image_search).pack(pady=5)
    
    def select_all_images(self):
        """Select all loaded images"""
        self.selected_images = self.image_files.copy()
        self.update_selection_display()
        self.status_var.set(f"Selected all {len(self.selected_images)} images")

    def clear_selection(self):
        """Clear the current selection"""
        self.selected_images = []
        self.update_selection_display()
        self.status_var.set("Cleared image selection")

    def update_selection_display(self):
        """Update the display showing how many images are selected"""
        count = len(self.selected_images)
        self.selected_count_var.set(f"{count} selected")

    def assign_tag_to_selection(self):
        """Assign the current tag to the selected images"""
        tag = self.current_tag_var.get().strip()
        if not tag:
            messagebox.showwarning("Warning", "Please enter a tag name")
            return

        if not self.selected_images:
            messagebox.showwarning("Warning", "Please select some images first")
            return

        # Initialize tagging system if not already done
        if not hasattr(self, 'tagging_system'):
            from tagging_system import TaggingSystem
            base_dir = self.target_dir.get() or self.source_dir.get()
            self.tagging_system = TaggingSystem(base_dir)

        # Assign tag to images using the tagging system
        success = self.tagging_system.assign_tag_to_images(self.selected_images, tag)

        if success:
            self.status_var.set(f"Assigned tag '{tag}' to {len(self.selected_images)} images")
            messagebox.showinfo("Success", f"Tag '{tag}' assigned to {len(self.selected_images)} images")
        else:
            messagebox.showerror("Error", "Failed to assign tags to some images")

    def process_selected_images(self):
        """Process all selected images with the selected options"""
        if not self.selected_images:
            messagebox.showwarning("Warning", "Please select some images first")
            return

        # Get processing options
        options = {
            'rotation': self.rotation_var.get(),
            'cropping': self.cropping_var.get(),
            'identify': self.identify_var.get(),
            'tagging': self.tagging_var.get()
        }

        # Process in a separate thread to prevent UI freezing
        def run_batch_processing():
            def progress_callback(current, total, operation):
                try:
                    self.root.after(
                        0,
                        lambda: self.status_var.set(f"Processing {operation}: {current}/{total}")
                    )
                except:
                    pass  # UI destroyed, ignore

            try:
                # If tagging is enabled, make sure tagging system is initialized
                if options['tagging'] and not hasattr(self, 'tagging_system'):
                    from tagging_system import TaggingSystem
                    base_dir = self.target_dir.get() or self.source_dir.get()
                    self.tagging_system = TaggingSystem(base_dir)

                success = self.processing_manager.optimized_batch_process(
                    self.selected_images,
                    options,
                    progress_callback
                )
                self.root.after(0, lambda: self.on_process_selected_complete(success))
            except Exception as e:
                self.root.after(0, lambda e=e: messagebox.showerror("Error", f"Error processing images: {str(e)}"))

        try:
            threading.Thread(target=run_batch_processing, daemon=True).start()
            self.status_var.set(f"Processing {len(self.selected_images)} selected images...")
        except Exception as e:
            messagebox.showerror("Error", f"Error starting batch processing thread: {str(e)}")

    def on_process_selected_complete(self, success: bool):
        """Callback when selected images processing completes"""
        if success:
            self.status_var.set("Successfully processed selected images")
            messagebox.showinfo("Success", f"Successfully processed {len(self.selected_images)} selected images")
        else:
            self.status_var.set("Error processing selected images")
            messagebox.showerror("Error", "Failed to process selected images")

    def create_status_bar(self, parent):
        self.status_var = tk.StringVar(value="Ready")
        status_bar = ttk.Label(parent, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(10, 0))
    
    def browse_source(self):
        directory = filedialog.askdirectory()
        if directory:
            self.source_dir.set(directory)
            self.refresh_subdirs()
    
    def browse_target(self):
        directory = filedialog.askdirectory()
        if directory:
            self.target_dir.set(directory)
    
    def refresh_subdirs(self):
        """Refresh the list of subdirectories in the source directory"""
        source_path = self.source_dir.get()
        if not source_path or not os.path.isdir(source_path):
            return

        # Get all subdirectories
        subdirs = []
        for item in os.listdir(source_path):
            item_path = os.path.join(source_path, item)
            if os.path.isdir(item_path):
                subdirs.append(item)

        # Update the combobox
        self.subdir_combo['values'] = ['(All)'] + subdirs
        if subdirs:
            self.selected_subdir.set(subdirs[0])
        else:
            self.selected_subdir.set('(All)')
    
    def load_images(self):
        source_path = self.source_dir.get()
        if not source_path:
            messagebox.showerror("Error", "Please select a source directory")
            return

        # Determine which directory to load from
        if self.selected_subdir.get() and self.selected_subdir.get() != '(All)':
            load_path = os.path.join(source_path, self.selected_subdir.get())
        else:
            load_path = source_path

        # Find all image files
        image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp', '.gif', '.heic', '.heif', '.hif'}
        self.image_files = []
        heic_files = []

        if os.path.isdir(load_path):
            for root, dirs, files in os.walk(load_path):
                for file in files:
                    file_ext = Path(file).suffix.lower()
                    file_path = os.path.join(root, file)

                    if file_ext in image_extensions:
                        if file_ext in {'.heic', '.heif', '.hif'}:
                            heic_files.append(file_path)
                        else:
                            self.image_files.append(file_path)

            # Convert HEIC files to JPG if converter is available
            heic_converter = self.processing_manager.get_module('heic_converter')
            if heic_converter and heic_files:
                temp_dir = os.path.join(load_path, ".temp_converted")
                os.makedirs(temp_dir, exist_ok=True)

                conversion_results = heic_converter.batch_convert_heic_to_jpg(heic_files, temp_dir)

                for input_path, output_path, success in conversion_results:
                    if success:
                        self.image_files.append(output_path)
                    else:
                        print(f"Failed to convert HEIC file: {input_path}")
        else:
            messagebox.showwarning("Warning", f"Directory does not exist: {load_path}")

        self.current_image_index = 0
        self.selected_images = []  # Reset selection when loading new images
        self.update_selection_display()
        self.update_image_display()
        self.status_var.set(f"Loaded {len(self.image_files)} images from {os.path.basename(load_path)}")

        # Update the grid view if it exists
        if hasattr(self, 'grid_view') and self.grid_view:
            self.grid_view.set_image_files(self.image_files)
    
    def update_image_display(self):
        if not self.image_files or self.current_image_index >= len(self.image_files):
            self.image_label.configure(image='', text="No image loaded")
            self.image_counter.config(text="0/0")
            return

        image_path = self.image_files[self.current_image_index]
        try:
            # Check if file exists and is accessible
            if not os.path.exists(image_path) or not os.access(image_path, os.R_OK):
                self.image_label.configure(image='', text=f"File not accessible: {os.path.basename(image_path)}")
                self.image_counter.config(text=f"{self.current_image_index + 1}/{len(self.image_files)}")
                self.status_var.set(f"File not accessible: {image_path}")
                return

            # Load and resize image for display
            img = Image.open(image_path)
            img.thumbnail((400, 400))  # Resize for display
            self.current_image_tk = ImageTk.PhotoImage(img)
            self.image_label.configure(image=self.current_image_tk, text="")
            self.image_counter.config(text=f"{self.current_image_index + 1}/{len(self.image_files)}")
        except PermissionError:
            self.image_label.configure(image='', text=f"Permission denied: {os.path.basename(image_path)}")
            self.image_counter.config(text=f"{self.current_image_index + 1}/{len(self.image_files)}")
            self.status_var.set(f"Permission denied: {image_path}")
        except OSError:
            self.image_label.configure(image='', text=f"Cannot read image: {os.path.basename(image_path)}")
            self.image_counter.config(text=f"{self.current_image_index + 1}/{len(self.image_files)}")
            self.status_var.set(f"Cannot read image: {image_path}")
        except Exception as e:
            self.image_label.configure(image='', text=f"Error loading: {os.path.basename(image_path)}")
            self.image_counter.config(text=f"{self.current_image_index + 1}/{len(self.image_files)}")
            self.status_var.set(f"Error loading image: {str(e)}")
    
    def prev_image(self):
        try:
            if self.image_files and self.current_image_index > 0:
                self.current_image_index -= 1
                self.update_image_display()
        except Exception as e:
            self.status_var.set(f"Error navigating to previous image: {str(e)}")

    def next_image(self):
        try:
            if self.image_files and self.current_image_index < len(self.image_files) - 1:
                self.current_image_index += 1
                self.update_image_display()
        except Exception as e:
            self.status_var.set(f"Error navigating to next image: {str(e)}")
    
    def manual_rotate(self, angle):
        """Manually rotate the current image by a specified angle"""
        if not self.image_files or self.current_image_index >= len(self.image_files):
            messagebox.showerror("Error", "No image selected")
            return

        image_path = self.image_files[self.current_image_index]

        try:
            # Check if file is accessible and writable
            if not os.path.exists(image_path):
                messagebox.showerror("Error", f"Image file does not exist: {image_path}")
                return
            if not os.access(image_path, os.R_OK | os.W_OK):
                messagebox.showerror("Error", f"File not readable/writable: {image_path}")
                return

            # Load the image
            img = Image.open(image_path)
            # Rotate the image
            rotated_img = img.rotate(angle, expand=True)
            # Save the rotated image back to the same file
            rotated_img.save(image_path)

            # Update the display
            self.update_image_display()
            self.status_var.set(f"Image rotated by {angle} degrees")
        except PermissionError:
            messagebox.showerror("Error", f"Permission denied when accessing: {image_path}")
        except OSError as e:
            messagebox.showerror("Error", f"Cannot process image file: {str(e)}")
        except Exception as e:
            messagebox.showerror("Error", f"Error rotating image: {str(e)}")
    
    def open_crop_tool(self):
        """Open the crop tool window"""
        if not self.image_files or self.current_image_index >= len(self.image_files):
            messagebox.showerror("Error", "No image selected")
            return

        image_path = self.image_files[self.current_image_index]
        CropToolWindow(self.root, image_path, self.on_crop_complete)
    
    def on_crop_complete(self, success: bool, message: str = ""):
        """Callback when crop operation completes"""
        if success:
            self.update_image_display()
            self.status_var.set(message or "Image cropped successfully")
        else:
            self.status_var.set(f"Crop operation failed: {message}")
    
    def deduplicate(self):
        """Deduplicate images in the source directory"""
        source_path = self.source_dir.get()
        if not source_path:
            messagebox.showerror("Error", "Please select a source directory")
            return

        try:
            dedup_module = self.processing_manager.get_module('deduplication')
            if not dedup_module:
                messagebox.showerror("Error", "Deduplication module not available")
                return
            
            # Run deduplication in a separate thread to prevent UI freezing
            def run_dedup():
                try:
                    deleted_files, duplicate_groups = dedup_module.find_duplicates(source_path)
                    self.root.after(0, lambda: self.on_dedup_complete(deleted_files, duplicate_groups))
                except Exception as e:
                    self.root.after(0, lambda e=e: messagebox.showerror("Error", f"Error during deduplication: {str(e)}"))
            
            threading.Thread(target=run_dedup, daemon=True).start()
            self.status_var.set("Deduplicating images...")
        except Exception as e:
            messagebox.showerror("Error", f"Error starting deduplication: {str(e)}")
    
    def on_dedup_complete(self, deleted_files, duplicate_groups):
        """Callback when deduplication completes"""
        self.status_var.set(f"Deduplication complete. Deleted {len(deleted_files)} files.")
        messagebox.showinfo("Deduplication Complete",
                          f"Found and removed {len(deleted_files)} duplicate images.\n"
                          f"Found {len(duplicate_groups)} groups of duplicates.")
    
    def process_current(self):
        """Process the current image with selected options"""
        if not self.image_files or self.current_image_index >= len(self.image_files):
            messagebox.showerror("Error", "No image selected")
            return

        image_path = self.image_files[self.current_image_index]

        # Get processing options
        try:
            options = {
                'rotation': self.rotation_var.get(),
                'cropping': self.cropping_var.get(),
                'bg_removal': self.bg_removal_var.get() != 'skip',
                'identify': self.identify_var.get(),
                'tagging': self.tagging_var.get(),
                'manual_rotate': False  # Default is not manual rotation
            }
        except Exception as e:
            messagebox.showerror("Error", f"Error getting processing options: {str(e)}")
            return

        # Verify image file exists and is accessible before processing
        if not os.path.exists(image_path):
            messagebox.showerror("Error", f"Image file does not exist: {image_path}")
            return
        if not os.access(image_path, os.R_OK):
            messagebox.showerror("Error", f"Image file is not accessible: {image_path}")
            return

        # Run processing in a separate thread to prevent UI freezing
        def run_processing():
            try:
                success = self.processing_manager.process_single_image(image_path, options)
                self.root.after(0, lambda: self.on_process_current_complete(success))
            except Exception as e:
                self.root.after(0, lambda e=e: messagebox.showerror("Error", f"Error processing image: {str(e)}"))

        try:
            threading.Thread(target=run_processing, daemon=True).start()
            self.status_var.set(f"Processing current image: {os.path.basename(image_path)}")
        except Exception as e:
            messagebox.showerror("Error", f"Error starting processing thread: {str(e)}")
    
    def on_process_current_complete(self, success: bool):
        """Callback when current image processing completes"""
        if success:
            self.update_image_display()
            self.status_var.set("Current image processed successfully")
        else:
            self.status_var.set("Error processing current image")
    
    def process_all(self):
        """Process all loaded images with selected options using optimized processing"""
        if not self.image_files:
            messagebox.showerror("Error", "No images loaded")
            return

        # Get processing options
        try:
            options = {
                'rotation': self.rotation_var.get(),
                'cropping': self.cropping_var.get(),
                'bg_removal': self.bg_removal_var.get() != 'skip',
                'identify': self.identify_var.get(),
                'tagging': self.tagging_var.get()
            }
        except Exception as e:
            messagebox.showerror("Error", f"Error getting processing options: {str(e)}")
            return

        # Verify all files exist and are accessible before processing
        inaccessible_files = []
        for path in self.image_files:
            if not os.path.exists(path) or not os.access(path, os.R_OK):
                inaccessible_files.append(path)

        if inaccessible_files:
            messagebox.showerror("Error", f"The following files are not accessible: {len(inaccessible_files)} files.\nProcessing will continue with only accessible files.")
            self.image_files = [path for path in self.image_files if path not in inaccessible_files]

        if not self.image_files:
            messagebox.showerror("Error", "No accessible files to process")
            return

        # Start performance monitoring
        start_performance_monitoring()

        # Run processing in a separate thread to prevent UI freezing
        def run_batch_processing():
            def progress_callback(current, total, operation):
                try:
                    # Update UI with progress info
                    percentage = (current / total) * 100 if total > 0 else 0
                    self.root.after(
                        0,
                        lambda: self.status_var.set(
                            f"Processing {operation}: {current}/{total} ({percentage:.1f}%)"
                        )
                    )
                except:
                    # If UI has been destroyed, silently fail
                    pass

            try:
                # Use optimized batch processing with memory management
                success = self.processing_manager.optimized_batch_process(
                    self.image_files,
                    options,
                    progress_callback
                )

                # Get performance stats after processing
                stats = stop_performance_monitoring()

                # Update UI with completion status
                self.root.after(0, lambda: self.on_process_all_complete(success))

                # Log performance stats
                if stats:
                    print(f"Performance stats: {stats}")

            except Exception as e:
                # Stop performance monitoring even if there's an error
                try:
                    stop_performance_monitoring()
                except:
                    pass  # Ignore errors when stopping monitoring
                self.root.after(0, lambda e=e: messagebox.showerror("Error", f"Error processing images: {str(e)}"))

        try:
            # Start processing in a background thread
            processing_thread = threading.Thread(target=run_batch_processing, daemon=True)
            processing_thread.start()
            self.status_var.set("Processing all images... (monitoring performance)")
        except Exception as e:
            messagebox.showerror("Error", f"Error starting batch processing thread: {str(e)}")
    
    def on_process_all_complete(self, success: bool):
        """Callback when batch processing completes"""
        if success:
            self.status_var.set(f"Processing complete. Processed {len(self.image_files)} images.")
        else:
            self.status_var.set("Error processing images")

    def open_interactive_bg_removal(self):
        """Open the interactive background removal tool"""
        if not self.image_files or self.current_image_index >= len(self.image_files):
            messagebox.showerror("Error", "No image selected")
            return

        image_path = self.image_files[self.current_image_index]

        try:
            # Check if file exists and is accessible
            if not os.path.exists(image_path) or not os.access(image_path, os.R_OK):
                messagebox.showerror("Error", f"Selected image not accessible: {image_path}")
                return

            # Import the interactive background removal tool
            try:
                from interactive_bg_removal import BrushBasedBackgroundRemoval
                removal_tool = BrushBasedBackgroundRemoval(self.config_manager)
                removal_tool.open_interactive_tool(self.root, image_path, self.on_interactive_bg_complete)
            except ImportError as e:
                messagebox.showerror("Error", f"Could not load interactive background removal tool: {str(e)}")
        except Exception as e:
            messagebox.showerror("Error", f"Error opening interactive background removal: {str(e)}")

    def on_interactive_bg_complete(self, success: bool, message: str = ""):
        """Callback when interactive background removal completes"""
        if success:
            self.update_image_display()
            self.status_var.set(message or "Background removal completed successfully")
        else:
            self.status_var.set(f"Background removal failed: {message}")

    def annotate_current_image(self):
        """Open the annotation tool for the current image"""
        if not self.image_files or self.current_image_index >= len(self.image_files):
            messagebox.showerror("Error", "No image selected")
            return

        image_path = self.image_files[self.current_image_index]

        try:
            # Check if file exists and is accessible
            if not os.path.exists(image_path) or not os.access(image_path, os.R_OK):
                messagebox.showerror("Error", f"Selected image not accessible: {image_path}")
                return

            annotation_module = self.processing_manager.get_module('annotation')
            if annotation_module:
                annotation_module.create_annotation_session(self.root, image_path, self.on_annotation_complete)
            else:
                messagebox.showerror("Error", "Annotation tool is not available")
        except ImportError as e:
            messagebox.showerror("Error", f"Annotation module could not be imported: {str(e)}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open annotation tool: {str(e)}")

    def on_annotation_complete(self, success: bool, message: str = ""):
        """Callback when annotation completes"""
        if success:
            self.status_var.set(message or "Annotation completed successfully")
        else:
            self.status_var.set(f"Annotation failed: {message}")

    def sort_by_annotations(self):
        """Sort images based on annotations"""
        if not self.image_files:
            messagebox.showerror("Error", "No images loaded")
            return

        try:
            # Get annotation sorter module
            sorter_module = self.processing_manager.get_module('annotation_sorter')
            if not sorter_module:
                messagebox.showerror("Error", "Annotation sorter is not available")
                return

            # Get all unique annotation labels from loaded images
            all_labels = set()
            for img_path in self.image_files:
                features = sorter_module.extract_features_from_annotations(img_path)
                for ann in features.get("annotations", []):
                    label = ann.get("label", "object")
                    all_labels.add(label)

            if not all_labels:
                messagebox.showinfo("Info", "No annotations found in loaded images")
                return

            # Show dialog to select label for sorting
            label_list = sorted(list(all_labels))
            selected_label = simpledialog.askstring(
                "Select Label",
                f"Select a label to sort by:\n\nAvailable labels:\n{', '.join(label_list)}",
                initialvalue=label_list[0] if label_list else ""
            )

            if selected_label and selected_label in all_labels:
                # Sort images by the selected annotation
                sorted_paths = sorter_module.sort_images_by_annotation(self.image_files, selected_label)

                # Update the image list to show sorted images first
                other_images = [path for path in self.image_files if path not in sorted_paths]
                self.image_files = sorted_paths + other_images

                # Update the display
                self.current_image_index = 0
                self.update_image_display()

                self.status_var.set(f"Images sorted by '{selected_label}' annotation. {len(sorted_paths)} images match.")
            else:
                messagebox.showinfo("Info", "No valid label selected")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to sort images by annotations: {str(e)}")

    def show_grid_view(self):
        """Show the grid view for batch processing"""
        if not self.image_files:
            messagebox.showerror("Error", "No images loaded")
            return

        try:
            from grid_view import GridView
            # Create a new top-level window for the grid view
            grid_window = tk.Toplevel(self.root)
            grid_window.title("Grid View")
            grid_window.geometry("1200x800")

            # Create grid view
            self.grid_view = GridView(grid_window, self)
            self.grid_view.set_image_files(self.image_files)

        except ImportError as e:
            messagebox.showerror("Error", f"Could not load grid view module: {str(e)}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to show grid view: {str(e)}")

    def open_rotation_360_tool(self):
        """Open the 360-degree rotation tool"""
        if not self.image_files or self.current_image_index >= len(self.image_files):
            messagebox.showerror("Error", "No image selected")
            return

        image_path = self.image_files[self.current_image_index]

        try:
            from rotation_360_tool import Rotation360Tool
            Rotation360Tool(self.root, image_path, self.on_rotation_360_complete)
        except ImportError as e:
            messagebox.showerror("Error", f"Could not load 360-degree rotation tool: {str(e)}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open 360-degree rotation tool: {str(e)}")

    def on_rotation_360_complete(self, success: bool, message: str = ""):
        """Callback when 360-degree rotation tool completes"""
        if success:
            self.update_image_display()
            self.status_var.set(message or "360-degree rotation completed successfully")
        else:
            self.status_var.set(f"360-degree rotation failed: {message}")

    def show_multi_image_grid(self):
        """Show multi-image grid view"""
        if not self.image_files:
            messagebox.showerror("Error", "No images loaded")
            return

        try:
            # Get multi-image grid module
            multi_image_module = self.processing_manager.get_module('multi_image')
            if not multi_image_module:
                messagebox.showerror("Error", "Multi-image grid module is not available")
                return

            # Show the multi-image view
            multi_image_module.show_multi_image_view(self.root, self.image_files, self.on_multi_image_selected)

        except Exception as e:
            messagebox.showerror("Error", f"Failed to show multi-image grid: {str(e)}")

    def on_multi_image_selected(self, success, selected_path):
        """Callback when an image is selected from the multi-image view"""
        if success and selected_path:
            # Find the index of the selected image
            try:
                self.current_image_index = self.image_files.index(selected_path)
                self.update_image_display()
                self.status_var.set(f"Selected: {os.path.basename(selected_path)}")
            except ValueError:
                # Image is not in current list (shouldn't happen)
                pass

    def reverse_image_search(self):
        """Initiate reverse image search for the current image"""
        if not self.image_files or self.current_image_index >= len(self.image_files):
            messagebox.showerror("Error", "No image selected")
            return

        image_path = self.image_files[self.current_image_index]

        try:
            # Check if file exists and is accessible
            if not os.path.exists(image_path) or not os.access(image_path, os.R_OK):
                messagebox.showerror("Error", f"Selected image not accessible: {image_path}")
                return

            search_module = self.processing_manager.get_module('reverse_search')
            if search_module:
                try:
                    from reverse_image_search_ui import ReverseImageSearchUI
                    ReverseImageSearchUI(self.root, image_path, search_module)
                except ImportError as e:
                    messagebox.showerror("Error", f"Could not import reverse image search UI: {str(e)}")
            else:
                messagebox.showerror("Error", "Reverse image search module is not available")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to initiate reverse image search: {str(e)}")
    
    def open_settings(self):
        """Open settings window"""
        SettingsWindow(self.root, self.config_manager)

class SettingsWindow:
    def __init__(self, parent, config_manager: ConfigManager):
        self.window = tk.Toplevel(parent)
        self.window.title("Settings")
        self.window.geometry("500x600")
        self.window.transient(parent)
        self.window.grab_set()

        self.config_manager = config_manager
        self.create_widgets()

    def create_widgets(self):
        main_frame = ttk.Frame(self.window, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Create notebook for different settings sections
        notebook = ttk.Notebook(main_frame)
        notebook.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        # General settings
        self.create_general_settings(notebook)

        # Processing settings
        self.create_processing_settings(notebook)

        # AI settings
        self.create_ai_settings(notebook)

        # API settings for external services
        self.create_api_settings(notebook)

        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X)
        ttk.Button(button_frame, text="Save", command=self.save_settings).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(button_frame, text="Cancel", command=self.window.destroy).pack(side=tk.LEFT)

    def create_general_settings(self, notebook):
        general_frame = ttk.Frame(notebook, padding="10")
        notebook.add(general_frame, text="General")

        # Max width
        ttk.Label(general_frame, text="Max Width:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.max_width_var = tk.IntVar(value=self.config_manager.get('general.max_width', 1920))
        ttk.Entry(general_frame, textvariable=self.max_width_var).grid(row=0, column=1, pady=2, padx=(10, 0))

        # Max height
        ttk.Label(general_frame, text="Max Height:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.max_height_var = tk.IntVar(value=self.config_manager.get('general.max_height', 1080))
        ttk.Entry(general_frame, textvariable=self.max_height_var).grid(row=1, column=1, pady=2, padx=(10, 0))

        # Quality
        ttk.Label(general_frame, text="Quality (1-100):").grid(row=2, column=0, sticky=tk.W, pady=2)
        self.quality_var = tk.IntVar(value=self.config_manager.get('general.quality', 95))
        ttk.Entry(general_frame, textvariable=self.quality_var).grid(row=2, column=1, pady=2, padx=(10, 0))

    def create_processing_settings(self, notebook):
        processing_frame = ttk.Frame(notebook, padding="10")
        notebook.add(processing_frame, text="Processing")

        # Deduplication settings
        ttk.Label(processing_frame, text="Deduplication Algorithm:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.dup_algorithm_var = tk.StringVar(value=self.config_manager.get('deduplication.algorithm', 'phash'))
        algorithm_combo = ttk.Combobox(processing_frame, textvariable=self.dup_algorithm_var,
                                      values=['phash', 'ahash', 'dhash', 'chash', 'whash'])
        algorithm_combo.grid(row=0, column=1, pady=2, padx=(10, 0))

        # Deduplication threshold
        ttk.Label(processing_frame, text="Deduplication Threshold:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.dup_threshold_var = tk.DoubleVar(value=self.config_manager.get('deduplication.threshold', 0.95))
        ttk.Entry(processing_frame, textvariable=self.dup_threshold_var).grid(row=1, column=1, pady=2, padx=(10, 0))

        # Rotation method
        ttk.Label(processing_frame, text="Rotation Method:").grid(row=2, column=0, sticky=tk.W, pady=2)
        self.rotation_method_var = tk.StringVar(value=self.config_manager.get('rotation.method', 'auto'))
        rotation_combo = ttk.Combobox(processing_frame, textvariable=self.rotation_method_var,
                                     values=['auto', 'exif', 'angle_detection'])
        rotation_combo.grid(row=2, column=1, pady=2, padx=(10, 0))

        # Background removal method
        ttk.Label(processing_frame, text="Background Removal:").grid(row=3, column=0, sticky=tk.W, pady=2)
        self.bg_removal_method_var = tk.StringVar(value=self.config_manager.get('background_removal.method', 'rembg'))
        bg_removal_combo = ttk.Combobox(processing_frame, textvariable=self.bg_removal_method_var,
                                       values=['rembg', 'opencv', 'skip'])
        bg_removal_combo.grid(row=3, column=1, pady=2, padx=(10, 0))

        # Cropping settings
        ttk.Label(processing_frame, text="Cropping Aspect Ratio:").grid(row=4, column=0, sticky=tk.W, pady=2)
        self.crop_aspect_var = tk.StringVar(value=self.config_manager.get('cropping.aspect_ratio', 'free'))
        crop_combo = ttk.Combobox(processing_frame, textvariable=self.crop_aspect_var,
                                 values=['free', '1:1', '4:3', '16:9', '3:2'])
        crop_combo.grid(row=4, column=1, pady=2, padx=(10, 0))

        # Cropping padding
        ttk.Label(processing_frame, text="Cropping Padding:").grid(row=5, column=0, sticky=tk.W, pady=2)
        self.crop_padding_var = tk.IntVar(value=self.config_manager.get('cropping.padding', 10))
        ttk.Entry(processing_frame, textvariable=self.crop_padding_var).grid(row=5, column=1, pady=2, padx=(10, 0))

    def create_ai_settings(self, notebook):
        ai_frame = ttk.Frame(notebook, padding="10")
        notebook.add(ai_frame, text="AI")

        # AI identification
        ttk.Label(ai_frame, text="AI Identification:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.ai_enabled_var = tk.BooleanVar(value=self.config_manager.get('ai_identification.enabled', False))
        ttk.Checkbutton(ai_frame, variable=self.ai_enabled_var, text="Enabled").grid(row=0, column=1, pady=2, padx=(10, 0), sticky=tk.W)

        # AI model selection
        ttk.Label(ai_frame, text="AI Model:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.ai_model_var = tk.StringVar(value=self.config_manager.get('ai_identification.model', 'qwen3-vl:4b'))
        model_combo = ttk.Combobox(ai_frame, textvariable=self.ai_model_var,
                                  values=['qwen3-vl:4b', 'llava', 'bakllava', 'moondream'],
                                  state="readonly")
        model_combo.grid(row=1, column=1, pady=2, padx=(10, 0))

        # Tagging
        ttk.Label(ai_frame, text="Auto Tagging:").grid(row=2, column=0, sticky=tk.W, pady=2)
        self.tagging_enabled_var = tk.BooleanVar(value=self.config_manager.get('tagging.enabled', False))
        ttk.Checkbutton(ai_frame, variable=self.tagging_enabled_var, text="Enabled").grid(row=2, column=1, pady=2, padx=(10, 0), sticky=tk.W)

    def create_api_settings(self, notebook):
        api_frame = ttk.Frame(notebook, padding="10")
        notebook.add(api_frame, text="API Settings")

        # eBay API settings
        ebay_frame = ttk.LabelFrame(api_frame, text="eBay Developer API", padding="10")
        ebay_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(ebay_frame, text="App ID:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.ebay_app_id_var = tk.StringVar(value=self.config_manager.get('api.ebay_app_id', ''))
        ttk.Entry(ebay_frame, textvariable=self.ebay_app_id_var, width=30).grid(row=0, column=1, pady=2, padx=(10, 0))

        ttk.Label(ebay_frame, text="Cert ID:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.ebay_cert_id_var = tk.StringVar(value=self.config_manager.get('api.ebay_cert_id', ''))
        ttk.Entry(ebay_frame, textvariable=self.ebay_cert_id_var, width=30).grid(row=1, column=1, pady=2, padx=(10, 0))

        ttk.Label(ebay_frame, text="Developer Key:").grid(row=2, column=0, sticky=tk.W, pady=2)
        self.ebay_dev_key_var = tk.StringVar(value=self.config_manager.get('api.ebay_developer_key', ''))
        ttk.Entry(ebay_frame, textvariable=self.ebay_dev_key_var, width=30).grid(row=2, column=1, pady=2, padx=(10, 0))

        # Info about where to get API keys
        info_frame = ttk.Frame(api_frame)
        info_frame.pack(fill=tk.X, pady=(10, 0))

        info_text = ("To get eBay API credentials, visit: https://developer.ebay.com/")
        ttk.Label(info_frame, text=info_text, wraplength=480, justify=tk.LEFT).pack(anchor=tk.W)


    def save_settings(self):
        """Save settings with error handling"""
        try:
            # Save general settings
            self.config_manager.set('general.max_width', self.max_width_var.get() if hasattr(self, 'max_width_var') else 1920)
            self.config_manager.set('general.max_height', self.max_height_var.get() if hasattr(self, 'max_height_var') else 1080)
            self.config_manager.set('general.quality', self.quality_var.get() if hasattr(self, 'quality_var') else 95)

            # Save processing settings
            self.config_manager.set('deduplication.algorithm', self.dup_algorithm_var.get() if hasattr(self, 'dup_algorithm_var') else 'phash')
            self.config_manager.set('deduplication.threshold', self.dup_threshold_var.get() if hasattr(self, 'dup_threshold_var') else 0.95)
            self.config_manager.set('rotation.method', self.rotation_method_var.get() if hasattr(self, 'rotation_method_var') else 'auto')
            self.config_manager.set('background_removal.method', self.bg_removal_method_var.get() if hasattr(self, 'bg_removal_method_var') else 'rembg')
            self.config_manager.set('cropping.aspect_ratio', self.crop_aspect_var.get() if hasattr(self, 'crop_aspect_var') else 'free')
            self.config_manager.set('cropping.padding', self.crop_padding_var.get() if hasattr(self, 'crop_padding_var') else 10)

            # Save AI settings
            self.config_manager.set('ai_identification.enabled', self.ai_enabled_var.get() if hasattr(self, 'ai_enabled_var') else False)
            self.config_manager.set('ai_identification.model', self.ai_model_var.get() if hasattr(self, 'ai_model_var') else 'qwen3-vl:4b')
            self.config_manager.set('tagging.enabled', self.tagging_enabled_var.get() if hasattr(self, 'tagging_enabled_var') else False)

            # Save API settings
            self.config_manager.set('api.ebay_app_id', self.ebay_app_id_var.get() if hasattr(self, 'ebay_app_id_var') else '')
            self.config_manager.set('api.ebay_cert_id', self.ebay_cert_id_var.get() if hasattr(self, 'ebay_cert_id_var') else '')
            self.config_manager.set('api.ebay_developer_key', self.ebay_dev_key_var.get() if hasattr(self, 'ebay_dev_key_var') else '')

            from tkinter import messagebox
            messagebox.showinfo("Settings", "Settings saved successfully!")
            self.window.destroy()
        except Exception as e:
            from tkinter import messagebox
            messagebox.showerror("Settings Error", f"Error saving settings: {str(e)}")

class CropToolWindow:
    def __init__(self, parent, image_path: str, callback):
        self.window = tk.Toplevel(parent)
        self.window.title("Crop Tool")
        self.window.geometry("800x600")
        self.window.transient(parent)
        self.window.grab_set()
        
        self.image_path = image_path
        self.callback = callback
        self.original_image = Image.open(image_path)
        self.canvas_image = None
        self.start_x = None
        self.start_y = None
        self.rect = None
        
        self.create_widgets()
        self.load_image()
    
    def create_widgets(self):
        # Main frame
        main_frame = ttk.Frame(self.window)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Canvas for image display and selection
        self.canvas = tk.Canvas(main_frame, bg='gray')
        self.canvas.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # Bind canvas events
        self.canvas.bind("<Button-1>", self.on_canvas_click)
        self.canvas.bind("<B1-Motion>", self.on_canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_canvas_release)
        
        # Buttons frame
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X)
        
        ttk.Button(button_frame, text="Crop", command=self.crop_image).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(button_frame, text="Reset", command=self.reset_selection).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(button_frame, text="Cancel", command=self.window.destroy).pack(side=tk.RIGHT)
    
    def load_image(self):
        # Create a copy of the original image for display
        display_img = self.original_image.copy()
        
        # Resize image to fit canvas while maintaining aspect ratio
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        
        if canvas_width <= 1 or canvas_height <= 1:
            canvas_width, canvas_height = 600, 400  # Default size
        
        img_width, img_height = display_img.size
        scale = min(canvas_width / img_width, canvas_height / img_height)
        new_width = int(img_width * scale)
        new_height = int(img_height * scale)
        
        display_img = display_img.resize((new_width, new_height), Image.Resampling.LANCZOS)
        
        # Convert to PhotoImage and display
        self.canvas_image = ImageTk.PhotoImage(display_img)
        self.canvas.create_image(0, 0, anchor=tk.NW, image=self.canvas_image)
        
        # Store scale for converting canvas coords to image coords
        self.scale_x = img_width / new_width
        self.scale_y = img_height / new_height
    
    def on_canvas_click(self, event):
        self.start_x = event.x
        self.start_y = event.y
        if self.rect:
            self.canvas.delete(self.rect)
        self.rect = self.canvas.create_rectangle(self.start_x, self.start_y, self.start_x, self.start_y, 
                                                 outline='red', width=2)
    
    def on_canvas_drag(self, event):
        if self.rect and self.start_x and self.start_y:
            self.canvas.coords(self.rect, self.start_x, self.start_y, event.x, event.y)
    
    def on_canvas_release(self, event):
        pass  # Nothing needed on release
    
    def reset_selection(self):
        if self.rect:
            self.canvas.delete(self.rect)
            self.rect = None
        self.start_x = None
        self.start_y = None
    
    def crop_image(self):
        if not self.rect or not self.start_x or not self.start_y:
            messagebox.showwarning("Crop Tool", "Please select an area to crop")
            return
        
        # Get the coordinates of the rectangle
        coords = self.canvas.coords(self.rect)
        x1, y1, x2, y2 = coords
        
        # Convert canvas coordinates to image coordinates
        img_x1 = int(min(x1, x2) * self.scale_x)
        img_y1 = int(min(y1, y2) * self.scale_y)
        img_x2 = int(max(x1, x2) * self.scale_x)
        img_y2 = int(max(y1, y2) * self.scale_y)
        
        # Validate coordinates
        img_width, img_height = self.original_image.size
        img_x1 = max(0, min(img_x1, img_width))
        img_y1 = max(0, min(img_y1, img_height))
        img_x2 = max(0, min(img_x2, img_width))
        img_y2 = max(0, min(img_y2, img_height))
        
        if img_x1 >= img_x2 or img_y1 >= img_y2:
            messagebox.showwarning("Crop Tool", "Invalid selection area")
            return
        
        # Crop the original image
        cropped_img = self.original_image.crop((img_x1, img_y1, img_x2, img_y2))
        
        # Save the cropped image back to the original file
        try:
            cropped_img.save(self.image_path)
            self.callback(True, "Image cropped successfully")
            self.window.destroy()
        except Exception as e:
            self.callback(False, f"Error saving cropped image: {str(e)}")


def main():
    root = tk.Tk()
    app = ImageCleaningApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()