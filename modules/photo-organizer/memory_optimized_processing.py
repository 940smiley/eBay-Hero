"""
Memory-optimized image processing module for Intel i7-4770
Optimizes memory usage during image processing to prevent system overload
"""

import gc
import psutil
import os
from typing import List, Optional, Callable, Any
from concurrent.futures import ThreadPoolExecutor, as_completed
from PIL import Image
import numpy as np


class MemoryOptimizedProcessor:
    """
    A memory-optimized processor that manages system resources efficiently
    on Intel i7-4770 architecture to prevent performance degradation
    """
    
    def __init__(self, max_memory_percent: float = 75.0, chunk_size: int = 5):
        """
        Initialize the memory-optimized processor
        
        Args:
            max_memory_percent: Maximum percentage of memory to use (default 75%)
            chunk_size: Number of images to process at once
        """
        self.max_memory_percent = max_memory_percent
        self.chunk_size = chunk_size
        self.available_memory = self._get_available_memory()
        
    def _get_available_memory(self) -> int:
        """Get available system memory in bytes"""
        memory = psutil.virtual_memory()
        return int(memory.available)
    
    def _calculate_memory_usage(self, image_path: str) -> int:
        """Calculate estimated memory usage for an image file"""
        try:
            img_size = os.path.getsize(image_path)
            # Estimate memory usage (typically 3-4x file size for image processing)
            return img_size * 4
        except:
            # Default estimate for unknown files
            return 10 * 1024 * 1024  # 10MB default
    
    def _check_memory_safety(self, estimated_usage: int) -> bool:
        """Check if processing will stay within memory limits"""
        current_memory = psutil.virtual_memory()
        used_percent = (current_memory.used / current_memory.total) * 100
        
        if used_percent > self.max_memory_percent:
            return False
            
        # Check if estimated usage fits in available memory (with safety margin)
        safety_margin = 0.8  # Use only 80% of available memory
        available_for_processing = current_memory.available * safety_margin
        
        return estimated_usage < available_for_processing
    
    def process_with_memory_management(
        self, 
        image_paths: List[str], 
        process_func: Callable[[str], Any], 
        progress_callback: Optional[Callable[[int, int, str], None]] = None
    ) -> List[Any]:
        """
        Process images with careful memory management
        
        Args:
            image_paths: List of image paths to process
            process_func: Function to process each image
            progress_callback: Optional callback for progress updates
            
        Returns:
            List of processing results
        """
        results = []
        total = len(image_paths)
        processed = 0
        
        # Process in chunks to manage memory usage
        for i in range(0, len(image_paths), self.chunk_size):
            chunk = image_paths[i:i + self.chunk_size]
            
            # Calculate memory requirements for this chunk
            chunk_memory = sum(self._calculate_memory_usage(path) for path in chunk)
            
            if not self._check_memory_safety(chunk_memory):
                # Reduce chunk size if memory is tight
                if self.chunk_size > 2:
                    self.chunk_size = max(2, self.chunk_size // 2)
                    # Re-process this chunk with smaller size
                    continue
            
            # Process the chunk
            chunk_results = self._process_chunk(
                chunk, process_func, progress_callback, processed, total
            )
            results.extend(chunk_results)
            processed += len(chunk)
            
            # Force garbage collection to free memory between chunks
            gc.collect()
        
        return results
    
    def _process_chunk(
        self, 
        chunk: List[str], 
        process_func: Callable[[str], Any], 
        progress_callback: Optional[Callable[[int, int, str], None]] = None,
        current_processed: int,
        total: int
    ) -> List[Any]:
        """
        Process a chunk of images with parallel execution
        """
        results = [None] * len(chunk)
        
        # Use limited number of threads to avoid overwhelming i7-4770
        max_workers = min(4, len(chunk))  # Limit to 4 workers (i7-4770 has 4 cores)
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all tasks
            future_to_index = {
                executor.submit(process_func, path): idx
                for idx, path in enumerate(chunk)
            }
            
            # Collect results
            for future in as_completed(future_to_index):
                idx = future_to_index[future]
                try:
                    result = future.result(timeout=60)  # 60 second timeout
                    results[idx] = result
                    
                    # Update progress
                    if progress_callback:
                        overall_progress = current_processed + idx + 1
                        progress_callback(overall_progress, total, "Processing")
                        
                except Exception as e:
                    print(f"Error processing image at index {idx}: {e}")
                    results[idx] = None
        
        return results


def create_optimized_processor() -> MemoryOptimizedProcessor:
    """Create a memory-optimized processor with i7-4770-specific settings"""
    return MemoryOptimizedProcessor(max_memory_percent=70.0, chunk_size=5)


# Example usage functions
def process_image_optimized(image_path: str, process_func: Callable[[str], Any]) -> Any:
    """
    Process a single image with memory optimization
    
    Args:
        image_path: Path to the image to process
        process_func: Function that performs the actual processing
        
    Returns:
        Result of the processing function
    """
    try:
        # Get memory usage before processing
        memory_before = psutil.virtual_memory().percent
        
        # Process the image
        result = process_func(image_path)
        
        # Check if we should trigger garbage collection
        memory_after = psutil.virtual_memory().percent
        if memory_after > memory_before + 10:  # If memory usage increased significantly
            gc.collect()
        
        return result
    except Exception as e:
        print(f"Error processing {image_path}: {e}")
        return None


def batch_process_optimized(
    image_paths: List[str],
    process_func: Callable[[str], Any],
    max_workers: int = 4,
    progress_callback: Optional[Callable[[int, int, str], None]] = None
) -> List[Any]:
    """
    Optimized batch processing for multiple images
    
    Args:
        image_paths: List of image paths to process
        process_func: Function to process each image
        max_workers: Maximum number of worker threads (set to 4 for i7-4770)
        progress_callback: Optional callback for progress updates
        
    Returns:
        List of processing results
    """
    # Initialize the memory-optimized processor
    processor = create_optimized_processor()
    
    # Use the processor for memory-safe processing
    return processor.process_with_memory_management(
        image_paths, 
        lambda path: process_image_optimized(path, process_func),
        progress_callback
    )


class ImageSizeOptimizer:
    """
    Optimizes image sizes to reduce memory usage during processing
    """
    
    def __init__(self, max_width: int = 1920, max_height: int = 1080):
        self.max_width = max_width
        self.max_height = max_height
    
    def optimize_image_size(self, image_path: str, output_path: Optional[str] = None) -> str:
        """
        Optimize image size to reduce memory usage
        
        Args:
            image_path: Path to input image
            output_path: Path for output (if None, overwrites input)
            
        Returns:
            Path to optimized image
        """
        try:
            with Image.open(image_path) as img:
                # Calculate new size maintaining aspect ratio
                img.thumbnail((self.max_width, self.max_height), Image.Resampling.LANCZOS)
                
                # Determine output path
                save_path = output_path or image_path
                
                # Save optimized image
                img.save(save_path, optimize=True, quality=90)
                
                return save_path
        except Exception as e:
            print(f"Error optimizing image {image_path}: {e}")
            # Return original if optimization fails
            return image_path or image_path
    
    def batch_optimize(
        self, 
        image_paths: List[str], 
        progress_callback: Optional[Callable[[int, int, str], None]] = None
    ) -> List[str]:
        """
        Optimize multiple images' sizes
        
        Args:
            image_paths: List of image paths to optimize
            progress_callback: Optional callback for progress updates
            
        Returns:
            List of optimized image paths
        """
        optimized_paths = []
        
        for i, path in enumerate(image_paths):
            optimized_path = self.optimize_image_size(path)
            optimized_paths.append(optimized_path)
            
            if progress_callback:
                progress_callback(i + 1, len(image_paths), "Optimizing image sizes")
        
        return optimized_paths


def create_size_optimizer(max_width: int = 1920, max_height: int = 1080) -> ImageSizeOptimizer:
    """Create an image size optimizer with i7-4770-appropriate settings"""
    return ImageSizeOptimizer(max_width=max_width, max_height=max_height)