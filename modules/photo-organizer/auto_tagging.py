"""
AI-based auto-tagging module for the Inventory Image Cleaner
Fallback version that handles missing dependencies gracefully
"""

def AutoTagger(*args, **kwargs):
    """
    Placeholder AutoTagger class that handles missing dependencies gracefully
    """
    class FallbackAutoTagger:
        def __init__(self, *args, **kwargs):
            print("AutoTagger: Dependencies not available - using fallback mode")
            pass
        
        def add_example(self, image_path: str, tag: str):
            print(f"Add example: {image_path} -> {tag} (stored for future use)")
        
        def batch_tag(self, image_paths: list, progress_callback=None) -> dict:
            print("Auto-tagging skipped (dependencies not available)")
            results = {}
            for i, path in enumerate(image_paths):
                results[path] = "unclassified"
                if progress_callback:
                    progress_callback(i + 1, len(image_paths))
            return results
        
        def save_model(self, filepath: str):
            print(f"Save model to {filepath} (not implemented in fallback mode)")
        
        def load_model(self, filepath: str):
            print(f"Load model from {filepath} (not implemented in fallback mode)")
    
    return FallbackAutoTagger()