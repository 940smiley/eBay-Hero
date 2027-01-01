"""
Caching and resource management module for Intel i7-4770 optimized performance
Implements caching strategies and resource management for efficient image processing
"""

import os
import pickle
import hashlib
import threading
from typing import Any, Optional, Dict
from pathlib import Path
from PIL import Image
import time
import gc
from datetime import datetime, timedelta


class ImageCache:
    """Cache for processed images to avoid reprocessing"""
    
    def __init__(self, max_size: int = 500 * 1024 * 1024):  # 500MB default cache
        self.max_size = max_size
        self.cache = {}
        self.access_times = {}
        self.cache_size = 0
        self.lock = threading.RLock()
        
    def _get_cache_key(self, image_path: str, operation: str) -> str:
        """Generate a unique cache key for an image and operation"""
        file_hash = self._get_file_hash(image_path)
        return f"{file_hash}_{operation}"
    
    def _get_file_hash(self, image_path: str) -> str:
        """Get hash of file contents"""
        with open(image_path, 'rb') as f:
            file_content = f.read()
            return hashlib.md5(file_content).hexdigest()
    
    def get(self, image_path: str, operation: str) -> Optional[Any]:
        """Get cached result for an image operation"""
        key = self._get_cache_key(image_path, operation)
        
        with self.lock:
            if key in self.cache:
                # Update access time
                self.access_times[key] = time.time()
                return self.cache[key]
            return None
    
    def put(self, image_path: str, operation: str, result: Any) -> bool:
        """Put result in cache"""
        key = self._get_cache_key(image_path, operation)
        
        # Estimate size of result (simplified)
        try:
            result_size = len(pickle.dumps(result))
        except:
            result_size = 1024 * 1024  # Default estimate of 1MB if pickle fails
        
        with self.lock:
            # Check if we need to evict items to stay within size limit
            while (self.cache_size + result_size > self.max_size) and self.cache:
                # Evict least recently used item
                oldest_key = min(self.access_times.keys(), key=lambda k: self.access_times[k])
                removed_size = len(pickle.dumps(self.cache[oldest_key])) if oldest_key in self.cache else 0
                del self.cache[oldest_key]
                del self.access_times[oldest_key]
                self.cache_size -= removed_size
            
            # Add new item
            if self.cache_size + result_size <= self.max_size:
                self.cache[key] = result
                self.access_times[key] = time.time()
                self.cache_size += result_size
                return True
            return False  # Could not add due to size constraints
    
    def invalidate(self, image_path: str, operation: str):
        """Remove specific item from cache"""
        key = self._get_cache_key(image_path, operation)
        with self.lock:
            if key in self.cache:
                result_size = len(pickle.dumps(self.cache[key]))
                del self.cache[key]
                del self.access_times[key]
                self.cache_size -= result_size
    
    def clear(self):
        """Clear all cache"""
        with self.lock:
            self.cache.clear()
            self.access_times.clear()
            self.cache_size = 0


class ResourcePool:
    """Pool of reusable resources to minimize object creation overhead"""
    
    def __init__(self):
        self.image_processors = []
        self.lock = threading.Lock()
    
    def get_image_processor(self):
        """Get an image processor from the pool or create a new one"""
        with self.lock:
            if self.image_processors:
                return self.image_processors.pop()
            else:
                # Create a new processor (in real implementation, this might be a more sophisticated object)
                return ImageProcessor()
    
    def return_image_processor(self, processor):
        """Return an image processor to the pool"""
        with self.lock:
            if len(self.image_processors) < 5:  # Limit pool size
                self.image_processors.append(processor)
            else:
                # If pool is full, just let the processor be garbage collected
                pass


class ImageProcessor:
    """Simple image processor that can be pooled"""
    
    def __init__(self):
        self.processed_count = 0
    
    def process(self, image_path: str, operation: str) -> Any:
        """Process an image with a specific operation"""
        self.processed_count += 1
        # This is a simplified implementation - in real use, this would be more complex
        return f"processed_{operation}_result"


class MemoryManager:
    """Manages memory usage to prevent excessive consumption on i7-4770 systems"""
    
    def __init__(self, memory_limit_mb: int = 2048):  # 2GB default
        self.memory_limit_bytes = memory_limit_mb * 1024 * 1024
        self.active_operations = 0
        self.lock = threading.Lock()
        
    def can_start_operation(self, estimated_memory_mb: int = 100) -> bool:
        """Check if we can start a new operation without exceeding memory limits"""
        import psutil
        
        current_memory = psutil.virtual_memory()
        estimated_usage = current_memory.used + (estimated_memory_mb * 1024 * 1024)
        
        # Leave some buffer (10% of total RAM)
        buffer = psutil.virtual_memory().total * 0.1
        return estimated_usage < (psutil.virtual_memory().total - buffer)
    
    def start_operation(self) -> bool:
        """Start an operation if memory allows"""
        with self.lock:
            if self.can_start_operation():
                self.active_operations += 1
                return True
            return False
    
    def end_operation(self):
        """End an operation and free up resources"""
        with self.lock:
            if self.active_operations > 0:
                self.active_operations -= 1
                # Force garbage collection periodically
                if self.active_operations % 5 == 0:
                    gc.collect()


class ResourceManager:
    """Main resource manager that combines caching and memory management"""
    
    def __init__(self, cache_size_mb: int = 500, memory_limit_mb: int = 2048):
        self.cache = ImageCache(max_size=cache_size_mb * 1024 * 1024)
        self.memory_manager = MemoryManager(memory_limit_mb=memory_limit_mb)
        self.resource_pool = ResourcePool()
        self.processing_stats = {
            'processed': 0,
            'cached_hits': 0,
            'start_time': datetime.now()
        }
        self.stats_lock = threading.Lock()
    
    def get_cached_result(self, image_path: str, operation: str) -> Optional[Any]:
        """Get cached result if available"""
        result = self.cache.get(image_path, operation)
        if result is not None:
            with self.stats_lock:
                self.processing_stats['cached_hits'] += 1
        return result
    
    def cache_result(self, image_path: str, operation: str, result: Any) -> bool:
        """Cache a result"""
        return self.cache.put(image_path, operation, result)
    
    def process_with_cache(self, image_path: str, operation: str, processor_func) -> Any:
        """Process an image with automatic caching"""
        # Check if result is already cached
        cached_result = self.get_cached_result(image_path, operation)
        if cached_result is not None:
            return cached_result
        
        # Check if we can start the operation
        if not self.memory_manager.can_start_operation():
            # If memory is tight, try to force GC and check again
            gc.collect()
            if not self.memory_manager.can_start_operation():
                # Process without caching if memory is too tight
                return processor_func()
        
        # Start the memory operation
        if not self.memory_manager.start_operation():
            # Fallback if we can't start operation
            return processor_func()
        
        try:
            # Process the image
            result = processor_func()
            
            # Cache the result
            self.cache_result(image_path, operation, result)
            
            # Update stats
            with self.stats_lock:
                self.processing_stats['processed'] += 1
            
            return result
        finally:
            self.memory_manager.end_operation()

    def get_stats(self) -> Dict[str, Any]:
        """Get resource management statistics"""
        with self.stats_lock:
            stats = self.processing_stats.copy()
            stats['cache_size_mb'] = self.cache.cache_size / (1024 * 1024)
            stats['active_operations'] = self.memory_manager.active_operations
            stats['cache_items'] = len(self.cache.cache)
            stats['runtime'] = datetime.now() - stats['start_time']
            return stats
    
    def clear_cache(self):
        """Clear the image cache"""
        self.cache.clear()
    
    def force_cleanup(self):
        """Force cleanup of resources"""
        self.clear_cache()
        gc.collect()


# Global resource manager instance
resource_manager = ResourceManager(cache_size_mb=500, memory_limit_mb=1500)


def get_resource_manager() -> ResourceManager:
    """Get the global resource manager instance"""
    return resource_manager


def process_with_caching(image_path: str, operation: str, processor_func) -> Any:
    """Process an image with automatic caching and memory management"""
    return resource_manager.process_with_cache(image_path, operation, processor_func)


def get_caching_stats() -> Dict[str, Any]:
    """Get current caching and resource statistics"""
    return resource_manager.get_stats()


def clear_cache():
    """Clear the image cache"""
    resource_manager.clear_cache()


def force_resource_cleanup():
    """Force cleanup of resources"""
    resource_manager.force_cleanup()


# Example usage
if __name__ == "__main__":
    # Example: Process an image with caching
    def example_image_processor():
        import time
        time.sleep(0.1)  # Simulate processing
        return "processed_result"
    
    # First call (not cached)
    result1 = process_with_caching("test_image.jpg", "crop", example_image_processor)
    print(f"First result: {result1}")
    
    # Second call (should be cached)
    result2 = process_with_caching("test_image.jpg", "crop", example_image_processor)
    print(f"Second result: {result2}")
    
    # Show stats
    stats = get_caching_stats()
    print(f"Stats: {stats}")