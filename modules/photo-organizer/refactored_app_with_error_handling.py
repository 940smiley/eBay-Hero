#!/usr/bin/env python3
"""
Entry point for the refactored Inventory Image Cleaner with error handling
"""

import sys
import os
import traceback

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from new_main import main
    print("Starting application...")
    main()
except Exception as e:
    print(f"Error starting application: {e}")
    print("Traceback:")
    traceback.print_exc()
    input("Press Enter to exit...")