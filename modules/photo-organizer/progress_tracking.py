"""
Progress tracking module for image processing operations
Provides consistent progress updates during batch operations
"""

import threading
from typing import Callable, Optional, Any
from datetime import datetime, timedelta


class ProgressTracker:
    """Tracks progress for batch operations with real-time updates"""
    
    def __init__(self, total_items: int, operation_name: str = "Processing"):
        self.total_items = total_items
        self.operation_name = operation_name
        self.current_item = 0
        self.current_stage = ""
        self.start_time = datetime.now()
        self.lock = threading.Lock()
        
    def update(self, current: int, stage: str = ""):
        """Update progress with current item count and optional stage"""
        with self.lock:
            self.current_item = current
            self.current_stage = stage
            
    def get_progress(self) -> dict:
        """Get current progress information"""
        with self.lock:
            percentage = (self.current_item / self.total_items * 100) if self.total_items > 0 else 0
            elapsed_time = datetime.now() - self.start_time
            remaining_time = None
            
            if self.current_item > 0:
                avg_time_per_item = elapsed_time.total_seconds() / self.current_item
                remaining_items = self.total_items - self.current_item
                remaining_seconds = avg_time_per_item * remaining_items
                remaining_time = timedelta(seconds=remaining_seconds)
            
            return {
                'current': self.current_item,
                'total': self.total_items,
                'percentage': percentage,
                'stage': self.current_stage,
                'elapsed_time': elapsed_time,
                'remaining_time': remaining_time,
                'operation': self.operation_name
            }
    
    def reset(self):
        """Reset the progress tracker"""
        with self.lock:
            self.current_item = 0
            self.current_stage = ""
            self.start_time = datetime.now()


class BatchProcessor:
    """Manages batch processing operations with progress tracking"""
    
    def __init__(self, max_workers: int = 4, chunk_size: int = 10):
        self.max_workers = max_workers
        self.chunk_size = chunk_size
        self.progress_tracker = None
        
    def process_batch_with_progress(
        self, 
        items: list, 
        process_func: Callable[[Any], Any], 
        progress_callback: Optional[Callable[[int, int, str], None]] = None,
        operation_name: str = "Processing"
    ) -> list:
        """Process a batch of items with progress tracking"""
        from concurrent.futures import ThreadPoolExecutor, as_completed
        import gc
        
        results = [None] * len(items)
        self.progress_tracker = ProgressTracker(len(items), operation_name)
        
        # Process in chunks to manage memory
        for start_idx in range(0, len(items), self.chunk_size):
            end_idx = min(start_idx + self.chunk_size, len(items))
            chunk = items[start_idx:end_idx]
            
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                # Submit tasks for the current chunk
                future_to_idx = {
                    executor.submit(process_func, item): start_idx + i
                    for i, item in enumerate(chunk)
                }
                
                # Collect results as they complete
                completed_count = 0
                for future in as_completed(future_to_idx):
                    idx = future_to_idx[future]
                    try:
                        result = future.result(timeout=120)  # 2-minute timeout per item
                        results[idx] = result
                        completed_count += 1
                        
                        # Update progress tracker
                        with self.progress_tracker.lock:
                            self.progress_tracker.current_item = idx + 1
                            if progress_callback:
                                progress_callback(
                                    idx + 1, 
                                    len(items), 
                                    f"{operation_name} - Item {idx + 1}/{len(items)}"
                                )
                    except Exception as e:
                        print(f"Error processing item at index {idx}: {e}")
                        results[idx] = None
                        completed_count += 1
                        
                        # Still update progress even on error
                        with self.progress_tracker.lock:
                            self.progress_tracker.current_item = idx + 1
                            if progress_callback:
                                progress_callback(
                                    idx + 1, 
                                    len(items), 
                                    f"{operation_name} - Error at item {idx + 1}"
                                )
            
            # Collect garbage between chunks to manage memory
            gc.collect()
        
        return results
    
    def get_current_progress(self) -> dict:
        """Get current progress if tracker exists"""
        if self.progress_tracker:
            return self.progress_tracker.get_progress()
        return {}


class ProgressCallback:
    """Provides a convenient callback for progress updates"""
    
    def __init__(self, total_items: int, operation_name: str = "Processing"):
        self.tracker = ProgressTracker(total_items, operation_name)
        self.last_update_time = datetime.now()
        self.update_interval = 0.1  # Update every 100ms
        
    def callback(self, current: int, total: int, stage: str = ""):
        """Callable that updates progress with rate limiting"""
        now = datetime.now()
        if (now - self.last_update_time).total_seconds() >= self.update_interval:
            self.tracker.update(current, stage)
            self.last_update_time = now
    
    def get_progress_info(self) -> dict:
        """Get current progress information"""
        return self.tracker.get_progress()


def create_progress_callback(total_items: int, operation_name: str = "Processing") -> ProgressCallback:
    """Create a progress callback object"""
    return ProgressCallback(total_items, operation_name)


# Example usage
if __name__ == "__main__":
    def example_process_func(item):
        import time
        time.sleep(0.1)  # Simulate processing
        return f"Processed {item}"
    
    processor = BatchProcessor(max_workers=4, chunk_size=5)
    items = [f"item_{i}" for i in range(20)]
    
    def progress_callback(current, total, stage):
        print(f"Progress: {current}/{total} - {stage}")
    
    results = processor.process_batch_with_progress(
        items, 
        example_process_func,
        progress_callback,
        "Example Processing"
    )
    
    print(f"Completed processing {len(results)} items")
    print(f"Progress info: {processor.get_current_progress()}")