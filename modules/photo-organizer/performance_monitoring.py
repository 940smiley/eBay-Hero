"""
Performance monitoring for Intel i7-4770 optimization
Tracks CPU, memory usage and processing performance during image operations
"""

import time
import psutil
import threading
from typing import Dict, Callable, Optional
import json
import os
from datetime import datetime


class PerformanceMonitor:
    """Monitors system performance during image processing operations"""
    
    def __init__(self):
        self.monitoring = False
        self.monitor_thread = None
        self.performance_data = {
            'cpu_percent': [],
            'memory_percent': [],
            'disk_io': [],
            'timestamps': []
        }
        self.start_time = None
        self.process_start_time = None
    
    def start_monitoring(self):
        """Start performance monitoring"""
        if not self.monitoring:
            self.monitoring = True
            self.start_time = time.time()
            self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
            self.monitor_thread.start()
    
    def stop_monitoring(self):
        """Stop performance monitoring"""
        self.monitoring = False
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.monitor_thread.join(timeout=1)
    
    def _monitor_loop(self):
        """Internal monitoring loop"""
        while self.monitoring:
            try:
                # Record CPU usage
                cpu_percent = psutil.cpu_percent(interval=1)
                memory_percent = psutil.virtual_memory().percent
                disk_io = psutil.disk_io_counters()
                
                # Store data
                self.performance_data['cpu_percent'].append(cpu_percent)
                self.performance_data['memory_percent'].append(memory_percent)
                self.performance_data['disk_io'].append({
                    'read_count': disk_io.read_count if disk_io else 0,
                    'write_count': disk_io.write_count if disk_io else 0,
                    'read_bytes': disk_io.read_bytes if disk_io else 0,
                    'write_bytes': disk_io.write_bytes if disk_io else 0
                })
                self.performance_data['timestamps'].append(time.time())
                
                # Sleep 1 second between measurements
                time.sleep(1)
            except Exception as e:
                print(f"Error in performance monitoring: {e}")
                break
    
    def get_current_stats(self) -> Dict:
        """Get current system stats"""
        return {
            'cpu_percent': psutil.cpu_percent(),
            'memory_percent': psutil.virtual_memory().percent,
            'memory_available_gb': psutil.virtual_memory().available / (1024**3),
            'process_time': time.time() - self.start_time if self.start_time else 0
        }
    
    def get_average_stats(self) -> Dict:
        """Get average performance stats since monitoring started"""
        if not self.performance_data['cpu_percent']:
            return {}
        
        avg_cpu = sum(self.performance_data['cpu_percent']) / len(self.performance_data['cpu_percent'])
        avg_memory = sum(self.performance_data['memory_percent']) / len(self.performance_data['memory_percent'])
        
        return {
            'avg_cpu_percent': avg_cpu,
            'avg_memory_percent': avg_memory,
            'max_cpu_percent': max(self.performance_data['cpu_percent']),
            'max_memory_percent': max(self.performance_data['memory_percent']),
            'total_duration': time.time() - self.start_time if self.start_time else 0,
            'samples_count': len(self.performance_data['cpu_percent'])
        }
    
    def reset(self):
        """Reset performance data"""
        self.performance_data = {
            'cpu_percent': [],
            'memory_percent': [],
            'disk_io': [],
            'timestamps': []
        }
        self.start_time = None


class ProcessingOptimizer:
    """Optimizes processing parameters based on real-time performance monitoring for i7-4770"""

    def __init__(self):
        self.monitor = PerformanceMonitor()
        self.suggested_workers = 4  # Default for i7-4770 (4 physical cores)
        self.adaptive_chunk_size = 5  # Default chunk size

    def analyze_performance(self) -> Dict[str, int]:
        """Analyze current performance and suggest optimizations specifically for i7-4770"""
        stats = self.monitor.get_current_stats()

        suggested_params = {
            'max_workers': self.suggested_workers,
            'chunk_size': self.adaptive_chunk_size
        }

        if not stats:
            return suggested_params

        # Intel i7-4770 specific optimizations:
        # It has 4 physical cores with hyperthreading, but for image processing tasks
        # which are often memory and I/O intensive, limiting to 4 workers is optimal
        # to avoid overwhelming the system

        # Adjust based on current CPU usage
        if stats['cpu_percent'] > 85:
            # CPU is heavily loaded, reduce workers to prevent throttling
            suggested_params['max_workers'] = max(1, min(4, self.suggested_workers // 2))
        elif stats['cpu_percent'] < 20:
            # CPU has capacity, but don't exceed optimal i7-4770 workers
            suggested_params['max_workers'] = min(4, self.suggested_workers * 2)
        else:
            # Keep at optimal level for i7-4770
            suggested_params['max_workers'] = min(4, self.suggested_workers)

        # Adjust based on memory usage (i7-4770 systems often have limited RAM)
        if stats['memory_percent'] > 75:
            # Memory is tight, reduce chunk size
            suggested_params['chunk_size'] = max(2, self.adaptive_chunk_size // 2)
        elif stats['memory_percent'] < 30 and stats['memory_available_gb'] > 2:
            # Plenty of memory available
            suggested_params['chunk_size'] = min(12, self.adaptive_chunk_size * 2)
        else:
            # Moderate memory usage, keep reasonable chunk size
            suggested_params['chunk_size'] = min(8, self.adaptive_chunk_size)

        return suggested_params
    
    def get_optimal_settings(self) -> Dict[str, int]:
        """Get optimal settings based on current system state"""
        return self.analyze_performance()
    
    def optimize_for_i7_4770(self) -> Dict[str, int]:
        """Get optimized settings specifically for Intel i7-4770"""
        # Intel i7-4770 has 4 physical cores with hyperthreading
        # For image processing tasks (which are memory/I/O intensive), optimal settings:
        return {
            'max_workers': 4,      # Match physical cores (better for memory-intensive tasks)
            'chunk_size': 6,       # Balanced for i7-4770's capabilities
            'memory_limit_percent': 75,  # Keep memory usage under control
            'cpu_limit_percent': 85,     # Prevent thermal throttling
            'io_optimization': True,     # Enable I/O optimizations
            'gc_frequency': 5          # Garbage collect every 5 chunks
        }


class PerformanceOptimizer:
    """Main performance optimization class with i7-4770-specific optimizations"""

    def __init__(self):
        self.optimizer = ProcessingOptimizer()
        self.monitor = self.optimizer.monitor
    
    def get_advice(self, current_workers: int = 4, current_chunk_size: int = 5) -> Dict:
        """Get performance optimization advice"""
        optimal = self.optimizer.get_optimal_settings()
        i7_optimal = self.optimizer.optimize_for_i7_4770()
        
        advice = {
            'recommended_workers': i7_optimal['max_workers'],
            'recommended_chunk_size': i7_optimal['chunk_size'],
            'current_workers': current_workers,
            'current_chunk_size': current_chunk_size,
            'should_adjust': False,
            'adjustment_reason': ''
        }
        
        current_stats = self.monitor.get_current_stats()
        
        if current_stats and current_stats.get('cpu_percent', 0) > 90:
            advice['should_adjust'] = True
            advice['adjustment_reason'] = 'High CPU usage detected'
        elif current_stats and current_stats.get('memory_percent', 0) > 80:
            advice['should_adjust'] = True
            advice['adjustment_reason'] = 'High memory usage detected'
        
        return advice
    
    def auto_optimize(self, current_workers: int = 4, current_chunk_size: int = 5) -> Dict[str, int]:
        """Automatically determine optimal settings"""
        i7_optimal = self.optimizer.optimize_for_i7_4770()
        current_stats = self.monitor.get_current_stats()
        
        # Start with i7-4770 optimal settings
        result = {
            'max_workers': i7_optimal['max_workers'],
            'chunk_size': i7_optimal['chunk_size']
        }
        
        # Fine-tune based on current system state
        if current_stats:
            if current_stats.get('cpu_percent', 0) > 85:
                result['max_workers'] = max(1, result['max_workers'] // 2)
            if current_stats.get('memory_percent', 0) > 75:
                result['chunk_size'] = max(2, result['chunk_size'] // 2)
        
        return result


def detect_processor_type() -> str:
    """Detect if running on an Intel i7-4770 or similar system"""
    try:
        import platform
        import subprocess

        # Get CPU info
        cpu_info = platform.processor()
        if not cpu_info and platform.system() == "Windows":
            # On Windows, try to get more detailed CPU info
            try:
                result = subprocess.run(['wmic', 'cpu', 'get', 'name'],
                                      capture_output=True, text=True, timeout=10)
                cpu_info = result.stdout.lower()
            except:
                pass

        # Check if it contains i7-4770 or similar indicators
        cpu_info_lower = cpu_info.lower() if cpu_info else ""
        if any(keyword in cpu_info_lower for keyword in ['i7-4770', 'core i7', '4770']):
            return 'i7-4770'

        # Check if it's a 4-core system which might be an i7-4770
        import multiprocessing
        cpu_count = multiprocessing.cpu_count()
        if cpu_count <= 4 and 'core' in cpu_info_lower:
            return 'likely_i7_class'

        return 'other'
    except:
        # Fallback to assuming it's a similar system to i7-4770 if we can't detect
        import multiprocessing
        if multiprocessing.cpu_count() <= 4:
            return 'likely_i7_class'
        return 'other'


class SystemAwareOptimizer:
    """Performance optimizer that adapts to the current system"""

    def __init__(self):
        self.processor_type = detect_processor_type()
        self.optimizer = ProcessingOptimizer()
        self.monitor = self.optimizer.monitor

    def get_system_optimal_settings(self) -> Dict[str, int]:
        """Get optimal settings based on detected system"""
        if self.processor_type == 'i7-4770':
            # Use i7-4770 specific optimizations
            return self.optimizer.optimize_for_i7_4770()
        elif self.processor_type == 'likely_i7_class':
            # Similar system - use i7-4770 optimizations
            return self.optimizer.optimize_for_i7_4770()
        else:
            # For other systems, use general optimizations
            return {
                'max_workers': min(8, len(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else os.cpu_count()),
                'chunk_size': 8,
                'memory_limit_percent': 80,
                'cpu_limit_percent': 90,
                'io_optimization': True,
                'gc_frequency': 3
            }


# Global performance optimizer instance
performance_optimizer = SystemAwareOptimizer()


def get_performance_advice(current_workers: int = 4, current_chunk_size: int = 5) -> Dict:
    """Get performance optimization advice for current system state"""
    return performance_optimizer.optimizer.get_advice(current_workers, current_chunk_size)


def get_optimal_settings() -> Dict[str, int]:
    """Get optimal processing settings for current system"""
    return performance_optimizer.get_system_optimal_settings()


def get_current_processor_type() -> str:
    """Get the detected processor type"""
    return performance_optimizer.processor_type


def is_likely_i7_4770_system() -> bool:
    """Check if the system is likely an i7-4770 or similar"""
    return performance_optimizer.processor_type in ['i7-4770', 'likely_i7_class']


def start_performance_monitoring():
    """Start performance monitoring"""
    performance_optimizer.monitor.start_monitoring()


def stop_performance_monitoring():
    """Stop performance monitoring and return stats"""
    stats = performance_optimizer.monitor.get_average_stats()
    performance_optimizer.monitor.stop_monitoring()
    performance_optimizer.monitor.reset()
    return stats


# Example usage functions
def monitor_and_optimize(func: Callable, *args, **kwargs) -> any:
    """Execute a function with performance monitoring and optimization"""
    # Start monitoring
    start_performance_monitoring()
    
    try:
        # Execute the function
        result = func(*args, **kwargs)
        return result
    finally:
        # Stop monitoring and get stats
        stats = stop_performance_monitoring()
        print(f"Performance stats: {stats}")
    
    return None


if __name__ == "__main__":
    # Example usage
    print("Performance Monitoring Module for Intel i7-4770")
    print("Starting performance monitoring...")
    
    optimizer = PerformanceOptimizer()
    print(f"Recommended settings for i7-4770: {optimizer.optimizer.optimize_for_i7_4770()}")
    
    # Start monitoring
    start_performance_monitoring()
    
    # Simulate some work
    time.sleep(3)
    
    # Get stats
    stats = stop_performance_monitoring()
    print(f"Average performance stats: {stats}")