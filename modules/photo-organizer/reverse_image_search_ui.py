"""
UI component for reverse image search functionality
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import webbrowser
from typing import Dict
import os
import urllib.parse


class ReverseImageSearchUI:
    """UI component for reverse image search"""

    def __init__(self, parent, image_path: str, search_module):
        self.window = tk.Toplevel(parent)
        self.window.title("Reverse Image Search")
        self.window.geometry("700x600")
        self.window.transient(parent)
        self.window.grab_set()

        self.image_path = image_path
        self.search_module = search_module

        self.setup_ui()
        self.populate_platforms()

    def setup_ui(self):
        """Setup the user interface"""
        main_frame = ttk.Frame(self.window, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Title
        ttk.Label(main_frame, text=f"Reverse Image Search for: {os.path.basename(self.image_path)}",
                  font=("TkDefaultFont", 10, "bold")).pack(anchor=tk.W, pady=(0, 10))

        # Instructions
        instructions = (
            "To perform reverse image search:\n"
            "1. Click 'Search' next to each platform\n"
            "2. The browser will open to the search page\n"
            "3. Upload this image manually on the website\n"
            "4. For automatic upload, use platforms like Google Lens or TinEye"
        )
        ttk.Label(main_frame, text=instructions, wraplength=650, justify=tk.LEFT).pack(anchor=tk.W, pady=(0, 10))

        # Platforms list
        platforms_frame = ttk.LabelFrame(main_frame, text="Search Platforms", padding="5")
        platforms_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        # Create a canvas and scrollbar for the platform list
        canvas_frame = ttk.Frame(platforms_frame)
        canvas_frame.pack(fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(canvas_frame, borderwidth=0)
        scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        self.scrollable_frame = ttk.Frame(self.canvas)

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Buttons frame
        buttons_frame = ttk.Frame(main_frame)
        buttons_frame.pack(fill=tk.X, pady=(10, 0))

        ttk.Button(buttons_frame, text="Search All Platforms", command=self.search_all_platforms).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(buttons_frame, text="Close", command=self.window.destroy).pack(side=tk.RIGHT)

        # Platform buttons will be added dynamically in populate_platforms()

    def populate_platforms(self):
        """Populate the list of search platforms"""
        # Get all available platforms
        results = self.search_module.search_all_platforms(self.image_path)

        self.platform_buttons = {}

        for platform, url in results.items():
            frame = ttk.Frame(self.scrollable_frame)
            frame.pack(fill=tk.X, pady=2)

            # Platform name and description
            platform_info = ttk.Frame(frame)
            platform_info.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))

            ttk.Label(platform_info, text=platform, font=("TkDefaultFont", 9, "bold")).pack(anchor=tk.W)

            # Add description for each platform
            descriptions = {
                "Google Lens": "Direct upload functionality (may work automatically)",
                "TinEye": "Direct upload functionality (may work automatically)",
                "Yandex": "Upload image on the website after opening",
                "Bing": "Upload image on the website after opening",
                "DuckDuckGo": "Upload image on the website after opening",
                "eBay": "Find similar products on eBay"
            }

            description = descriptions.get(platform, f"Search for {os.path.basename(self.image_path)}")
            ttk.Label(platform_info, text=description, font=("TkDefaultFont", 8)).pack(anchor=tk.W)

            search_btn = ttk.Button(
                frame,
                text="Search",
                command=lambda p=platform: self.search_platform(p)
            )
            search_btn.pack(side=tk.RIGHT)

            self.platform_buttons[platform] = (search_btn, url)

    def search_platform(self, platform: str):
        """Open the search in browser for the selected platform"""
        success = self.search_module.open_search_in_browser(platform, self.image_path)
        if success:
            messagebox.showinfo(
                "Search Initiated",
                f"{platform} search opened in browser.\n"
                f"Upload '{os.path.basename(self.image_path)}' on the website."
            )
        else:
            messagebox.showerror(
                "Error",
                f"Failed to open {platform} search in browser."
            )

    def search_all_platforms(self):
        """Open all platforms in browser"""
        for platform in self.platform_buttons:
            self.search_module.open_search_in_browser(platform, self.image_path)

        messagebox.showinfo(
            "Search",
            "All search platforms opened in browser.\n"
            "Upload the image manually on each website."
        )


class AdvancedReverseSearchUI:
    """Advanced reverse image search with more options"""

    def __init__(self, parent, image_path: str, advanced_search_module):
        self.window = tk.Toplevel(parent)
        self.window.title("Advanced Reverse Image Search")
        self.window.geometry("800x700")
        self.window.transient(parent)
        self.window.grab_set()

        self.image_path = image_path
        self.advanced_search_module = advanced_search_module

        self.setup_ui()

    def setup_ui(self):
        """Setup the advanced UI"""
        main_frame = ttk.Frame(self.window, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Title
        ttk.Label(main_frame, text=f"Advanced Reverse Image Search for: {os.path.basename(self.image_path)}",
                  font=("TkDefaultFont", 10, "bold")).pack(anchor=tk.W, pady=(0, 10))

        # Instructions
        instructions = (
            "To perform reverse image search:\n"
            "1. For automatic search: Platforms like Google Lens and TinEye may upload directly\n"
            "2. For manual upload: Platforms like Google Images, Yandex, Bing require manual upload\n"
            "3. Click 'Search' next to each platform to begin search\n"
            "4. Select multiple platforms and click 'Search Selected' or 'Search All'"
        )
        ttk.Label(main_frame, text=instructions, wraplength=750, justify=tk.LEFT).pack(anchor=tk.W, pady=(0, 10))

        # Platforms list
        platforms_frame = ttk.LabelFrame(main_frame, text="Search Platforms", padding="5")
        platforms_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        # Create a canvas and scrollbar for the platform list
        canvas_frame = ttk.Frame(platforms_frame)
        canvas_frame.pack(fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(canvas_frame, borderwidth=0)
        scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        self.scrollable_frame = ttk.Frame(self.canvas)

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Buttons frame
        buttons_frame = ttk.Frame(main_frame)
        buttons_frame.pack(fill=tk.X, pady=(10, 0))

        ttk.Button(buttons_frame, text="Search Selected", command=self.search_selected).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(buttons_frame, text="Search All", command=self.search_all).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(buttons_frame, text="Close", command=self.window.destroy).pack(side=tk.RIGHT)

        # Populate platforms
        self.populate_platforms()

    def populate_platforms(self):
        """Populate the list of search platforms"""
        # Get all available platforms
        results = self.advanced_search_module.search_module.search_all_platforms(self.image_path)

        self.platform_vars = {}
        self.platform_urls = {}

        for platform, url in results.items():
            frame = ttk.Frame(self.scrollable_frame)
            frame.pack(fill=tk.X, pady=2)

            # Checkbutton to select platform
            var = tk.BooleanVar(value=True)  # Default to selected
            chk = ttk.Checkbutton(frame, text=platform, variable=var)
            chk.pack(side=tk.LEFT, padx=(0, 10))

            # Platform description
            descriptions = {
                "Google Lens": "Direct upload functionality (may work automatically)",
                "TinEye": "Direct upload functionality (may work automatically)",
                "Yandex": "Upload image on the website after opening",
                "Bing": "Upload image on the website after opening",
                "DuckDuckGo": "Upload image on the website after opening",
                "eBay": "Find similar products on eBay"
            }

            description = descriptions.get(platform, f"Search for {os.path.basename(self.image_path)}")
            desc_label = ttk.Label(frame, text=description, font=("TkDefaultFont", 8))
            desc_label.pack(side=tk.LEFT, fill=tk.X, expand=True)

            search_btn = ttk.Button(
                frame,
                text="Search",
                command=lambda p=platform: self.search_single_platform(p)
            )
            search_btn.pack(side=tk.RIGHT)

            self.platform_vars[platform] = var
            self.platform_urls[platform] = url

    def search_single_platform(self, platform: str):
        """Search a single platform"""
        success = self.advanced_search_module.search_module.open_search_in_browser(platform, self.image_path)
        if success:
            messagebox.showinfo(
                "Search Initiated",
                f"{platform} search opened in browser.\n"
                f"Upload '{os.path.basename(self.image_path)}' on the website."
            )
        else:
            messagebox.showerror(
                "Error",
                f"Failed to open {platform} search in browser."
            )

    def search_selected(self):
        """Search only selected platforms"""
        searched = []
        for platform, var in self.platform_vars.items():
            if var.get():
                success = self.advanced_search_module.search_module.open_search_in_browser(platform, self.image_path)
                if success:
                    searched.append(platform)

        if searched:
            messagebox.showinfo(
                "Search",
                f"Search opened for: {', '.join(searched)}\n"
                f"Upload the image manually on each website."
            )
        else:
            messagebox.showwarning("Search", "No platforms were successfully opened.")

    def search_all(self):
        """Search all platforms"""
        searched = []
        for platform in self.platform_vars:
            success = self.advanced_search_module.search_module.open_search_in_browser(platform, self.image_path)
            if success:
                searched.append(platform)

        if searched:
            messagebox.showinfo(
                "Search",
                f"Search opened for: {', '.join(searched)}\n"
                f"Upload the image manually on each website."
            )
        else:
            messagebox.showwarning("Search", "No platforms were successfully opened.")