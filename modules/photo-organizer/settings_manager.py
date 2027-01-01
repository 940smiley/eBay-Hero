"""
Settings management for the Inventory Image Cleaner application
Handles loading and saving settings to a configuration file
"""

import json
import os
from typing import Dict, Any

# Default settings
DEFAULT_SETTINGS = {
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
        "model": "u2net",
        "post_process": True
    },
    "cropping": {
        "enabled": True,
        "aspect_ratio": "free",
        "padding": 10
    },
    "ai_identification": {
        "enabled": True,
        "model": "llava",
        "prompt_template": "Describe this image in detail, focusing on the object's category, color, and features."
    },
    "tagging": {
        "enabled": True,
        "method": "similarity",
        "similarity_threshold": 0.7
    },
    "ollama": {
        "host": "http://localhost:11434",
        "timeout": 300
    }
}

CONFIG_FILE = "config.json"


def load_settings() -> Dict[str, Any]:
    """Load settings from the configuration file"""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r') as f:
                loaded_settings = json.load(f)

            # Merge with defaults to ensure all keys exist
            settings = merge_settings(DEFAULT_SETTINGS, loaded_settings)
            return settings
        except Exception as e:
            print(f"Error loading settings: {e}")
            return DEFAULT_SETTINGS
    else:
        # Return defaults and create the config file
        save_settings(DEFAULT_SETTINGS)
        return DEFAULT_SETTINGS


def update_default_settings():
    """Update DEFAULT_SETTINGS to include performance settings"""
    global DEFAULT_SETTINGS
    DEFAULT_SETTINGS = {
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
            "model": "u2net",
            "post_process": True,
            "method": "opencv",
            "max_workers": 4
        },
        "cropping": {
            "enabled": True,
            "aspect_ratio": "free",
            "padding": 10,
            "max_workers": 4
        },
        "ai_identification": {
            "enabled": True,
            "model": "llava",
            "prompt_template": "Describe this image in detail, focusing on the object's category, color, and features."
        },
        "tagging": {
            "enabled": True,
            "method": "similarity",
            "similarity_threshold": 0.7
        },
        "ollama": {
            "host": "http://localhost:11434",
            "timeout": 300
        },
        "performance": {
            "max_workers": 4,
            "chunk_size": 6,
            "memory_limit_percent": 75,
            "cpu_limit_percent": 90,
            "use_memory_optimization": True
        }
    }


def save_settings(settings: Dict[str, Any]) -> None:
    """Save settings to the configuration file"""
    try:
        with open(CONFIG_FILE, 'w') as f:
            json.dump(settings, f, indent=4)
    except Exception as e:
        print(f"Error saving settings: {e}")


def merge_settings(defaults: Dict[str, Any], loaded: Dict[str, Any]) -> Dict[str, Any]:
    """Merge loaded settings with defaults, ensuring all default keys exist"""
    result = defaults.copy()
    
    for key, value in loaded.items():
        if key in result:
            if isinstance(value, dict) and isinstance(result[key], dict):
                result[key] = merge_settings(result[key], value)
            else:
                result[key] = value
        else:
            result[key] = value
    
    return result


def get_setting(category: str, key: str, default=None):
    """Get a specific setting value"""
    settings = load_settings()
    category_settings = settings.get(category, {})
    return category_settings.get(key, default)


def set_setting(category: str, key: str, value) -> None:
    """Set a specific setting value and save it"""
    settings = load_settings()
    
    if category not in settings:
        settings[category] = {}
    
    settings[category][key] = value
    save_settings(settings)