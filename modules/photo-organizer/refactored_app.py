#!/usr/bin/env python3
"""
Entry point for the refactored Inventory Image Cleaner
"""

import sys
import os

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from new_main import main

if __name__ == "__main__":
    main()