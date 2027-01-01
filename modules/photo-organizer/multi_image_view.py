"""
Multi-image grid view for the Inventory Image Cleaner
Displays multiple images in a grid with zoom functionality
"""

import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk
import math


class MultiImageView:
    """Grid view for displaying multiple images with zoom functionality"""
    
    def __init__(self, parent, image_paths, callback):
        self.window = tk.Toplevel(parent)
        self.window.title("Multi-Image Grid View")
        self.window.geometry("1200x800")
        self.window.transient(parent)
        self.window.grab_set()
        
        self.image_paths = image_paths
        self.callback = callback
        self.image_objects = {}  # Cache loaded images
        self.display_images = {}  # Cache display images at current zoom
        self.zoom_level = 1.0  # 1.0 = 100%, min 0.2 = 20%, max 1.0 = 100%
        
        # Current selection
        self.selected_image = None
        self.selected_index = -1
        self.selected_path = None
        
        self.setup_ui()
    
    def setup_ui(self):
        """Setup the user interface"""
        main_frame = ttk.Frame(self.window)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Toolbar
        toolbar = ttk.Frame(main_frame)
        toolbar.pack(fill=tk.X, pady=(0, 10))
        
        # Zoom controls
        ttk.Label(toolbar, text="Zoom:").pack(side=tk.LEFT, padx=(0, 5))
        self.zoom_var = tk.DoubleVar(value=100)  # 100% as default
        zoom_scale = ttk.Scale(toolbar, from_=20, to=100, variable=self.zoom_var, 
                               command=self.on_zoom_change, length=150)
        zoom_scale.pack(side=tk.LEFT, padx=(0, 5))
        self.zoom_label = ttk.Label(toolbar, text="100%")
        self.zoom_label.pack(side=tk.LEFT, padx=(0, 20))
        
        # Navigation
        ttk.Button(toolbar, text="Select", command=self.select_image).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(toolbar, text="Refresh", command=self.refresh_grid).pack(side=tk.LEFT, padx=(0, 5))
        
        # Canvas for grid of images
        self.canvas_frame = ttk.Frame(main_frame)
        self.canvas_frame.pack(fill=tk.BOTH, expand=True)
        
        # Create canvas with scrollbars
        self.canvas = tk.Canvas(self.canvas_frame, bg='lightgray', scrollregion=(0, 0, 1000, 1000))
        
        v_scrollbar = ttk.Scrollbar(self.canvas_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        h_scrollbar = ttk.Scrollbar(self.canvas_frame, orient=tk.HORIZONTAL, command=self.canvas.xview)
        
        self.canvas.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Grid canvas and scrollbars
        self.canvas.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        
        self.canvas_frame.grid_rowconfigure(0, weight=1)
        self.canvas_frame.grid_columnconfigure(0, weight=1)
        
        # Bind mousewheel to zoom
        self.canvas.bind("<MouseWheel>", self.on_mousewheel_zoom)
        self.canvas.bind("<Button-4>", self.on_mousewheel_zoom)  # Linux
        self.canvas.bind("<Button-5>", self.on_mousewheel_zoom)  # Linux
        
        # Draw initial grid
        self.draw_grid()
    
    def draw_grid(self):
        """Draw the grid of images based on current zoom level"""
        self.canvas.delete("all")  # Clear previous images
        
        if not self.image_paths:
            return
        
        # Calculate grid dimensions based on window size and zoom
        canvas_width = self.canvas.winfo_width()
        if canvas_width <= 1:
            canvas_width = 800  # Default width
        
        # Calculate image size based on zoom level (20% to 100%)
        base_image_size = 150  # Base size at 100% zoom
        image_size = int(base_image_size * self.zoom_level)
        
        # Calculate number of columns that can fit
        cols = max(1, canvas_width // (image_size + 20))  # 20px padding
        
        # Calculate rows needed
        rows = math.ceil(len(self.image_paths) / cols)
        
        # Calculate offset to center images if there are fewer than fit in a row
        first_row_cols = min(len(self.image_paths), cols)
        total_width = first_row_cols * (image_size + 20) - 20
        x_offset = max(0, (canvas_width - total_width) // 2)
        
        x_start = x_offset
        x, y = x_start, 20
        
        for i, img_path in enumerate(self.image_paths):
            # Load and resize image if not already cached
            if img_path not in self.display_images or self.zoom_level != self.get_cached_zoom(img_path):
                try:
                    # Load original image if not cached
                    if img_path not in self.image_objects:
                        self.image_objects[img_path] = Image.open(img_path)
                    
                    orig_img = self.image_objects[img_path]
                    
                    # Calculate thumbnail size maintaining aspect ratio
                    img_width, img_height = orig_img.size
                    scale = image_size / max(img_width, img_height)
                    new_width = int(img_width * scale)
                    new_height = int(img_height * scale)
                    
                    # Resize image
                    display_img = orig_img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                    
                    # Convert to PhotoImage
                    photo_img = ImageTk.PhotoImage(display_img)
                    self.display_images[img_path] = {
                        'image': photo_img,
                        'size': (new_width, new_height),
                        'zoom': self.zoom_level
                    }
                except Exception as e:
                    print(f"Error loading image {img_path}: {e}")
                    continue
            
            # Get cached display image
            display_info = self.display_images[img_path]
            display_img = display_info['image']
            img_width, img_height = display_info['size']
            
            # Calculate position to center the image in its cell
            cell_center_x = x + (image_size - img_width) // 2
            cell_center_y = y + (image_size - img_height) // 2
            
            # Draw image
            img_id = self.canvas.create_image(cell_center_x, cell_center_y, anchor=tk.NW, image=display_img)
            
            # Create a rectangle around the image for selection highlighting
            rect_id = self.canvas.create_rectangle(
                x, y, x + image_size, y + image_size,
                outline='black', width=2, tags=f"image_{i}"
            )
            
            # Add filename text below the image
            filename = os.path.basename(img_path)
            text_y = y + image_size + 15
            text_id = self.canvas.create_text(x + image_size//2, text_y, 
                                           text=filename, anchor=tk.N, 
                                           font=("TkDefaultFont", 8))
            
            # Bind click event to select this image
            self.canvas.tag_bind(f"image_{i}", "<Button-1>", lambda e, idx=i, path=img_path: self.on_image_click(idx, path))
            
            # Move to next position
            x += image_size + 20
            if (i + 1) % cols == 0:
                x = x_start
                y += image_size + 40  # Extra space for filename
    
    def get_cached_zoom(self, img_path):
        """Get the zoom level of the cached image"""
        if img_path in self.display_images:
            return self.display_images[img_path].get('zoom', 0)
        return 0
    
    def on_image_click(self, index, path):
        """Handle click on an image in the grid"""
        # Deselect previous selection
        if self.selected_index >= 0:
            prev_rect = self.canvas.find_withtag(f"image_{self.selected_index}")
            if prev_rect:
                self.canvas.itemconfig(prev_rect[0], outline='black')
        
        # Select new image
        self.selected_index = index
        self.selected_path = path
        
        # Highlight selected image
        rect = self.canvas.find_withtag(f"image_{index}")
        if rect:
            self.canvas.itemconfig(rect[0], outline='red', width=3)
    
    def on_zoom_change(self, value):
        """Handle zoom level change"""
        self.zoom_level = float(value) / 100.0
        self.zoom_label.config(text=f"{int(float(value))}%")
        
        # Redraw the grid with new zoom
        self.draw_grid()
    
    def on_mousewheel_zoom(self, event):
        """Handle mousewheel zoom"""
        # Only zoom if Ctrl is pressed
        if event.state & 0x4:  # Ctrl key is pressed
            if event.delta > 0 or event.num == 4:  # Scroll up or button 4 (Linux)
                new_zoom = min(1.0, self.zoom_level + 0.1)
            else:  # Scroll down or button 5 (Linux)
                new_zoom = max(0.2, self.zoom_level - 0.1)
            
            self.zoom_var.set(new_zoom * 100)
            self.on_zoom_change(new_zoom * 100)
    
    def select_image(self):
        """Select the currently highlighted image"""
        if self.selected_path:
            self.callback(True, self.selected_path)
            self.window.destroy()
        else:
            messagebox.showinfo("Info", "Please select an image first")
    
    def refresh_grid(self):
        """Refresh the grid of images"""
        # Clear caches to force reload
        self.display_images.clear()
        self.image_objects.clear()
        self.draw_grid()
    
    def get_selected_image(self):
        """Get the currently selected image path"""
        return self.selected_path


class MultiImageGridManager:
    """Manager for multi-image grid functionality"""
    
    def __init__(self, config_manager):
        self.config = config_manager
    
    def show_multi_image_view(self, parent, image_paths, callback):
        """Show the multi-image grid view"""
        MultiImageView(parent, image_paths, callback)