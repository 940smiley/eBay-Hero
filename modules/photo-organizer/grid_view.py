"""
Grid view for the Inventory Image Cleaner
Displays images in a grid layout with batch processing capabilities
"""

import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import threading
from typing import List, Optional
from PIL import Image, ImageTk
import math


class GridView:
    """Grid view for displaying multiple images with batch processing"""
    
    def __init__(self, parent, image_manager):
        self.parent = parent
        self.image_manager = image_manager
        self.image_files = []
        self.display_images = {}
        self.selected_indices = set()
        self.visible_start = 0
        self.visible_end = 0
        self.grid_items = []
        self.current_layout = 10  # Default layout
        
        # Layout options: number of images displayed
        self.layout_options = [10, 15, 25, 50]
        self.thumbnail_size = 150  # Default thumbnail size
        
        # Processing options
        self.processing_options = {
            'rotation': 0,
            'crop': False,
            'bg_remove': False,
            'annotate': False
        }
        
        self.setup_ui()
    
    def setup_ui(self):
        """Setup the grid view UI"""
        # Main frame
        self.main_frame = ttk.Frame(self.parent)
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Top toolbar
        toolbar = ttk.Frame(self.main_frame)
        toolbar.pack(fill=tk.X, pady=(0, 10))
        
        # Layout options
        ttk.Label(toolbar, text="Layout:").pack(side=tk.LEFT, padx=(0, 5))
        self.layout_var = tk.StringVar(value=str(self.current_layout))
        layout_combo = ttk.Combobox(toolbar, textvariable=self.layout_var, 
                                   values=[str(opt) for opt in self.layout_options],
                                   state="readonly", width=5)
        layout_combo.pack(side=tk.LEFT, padx=(0, 10))
        layout_combo.bind("<<ComboboxSelected>>", self.on_layout_changed)
        
        # Grid size adjustment
        ttk.Label(toolbar, text="Size:").pack(side=tk.LEFT, padx=(0, 5))
        self.size_var = tk.IntVar(value=150)
        size_spinbox = tk.Spinbox(toolbar, from_=50, to=300, increment=10, 
                                  textvariable=self.size_var, width=5)
        size_spinbox.pack(side=tk.LEFT, padx=(0, 10))
        size_spinbox.bind("<KeyRelease>", self.on_size_changed)
        size_spinbox.bind("<ButtonRelease-1>", self.on_size_changed)
        
        # Batch processing buttons
        ttk.Button(toolbar, text="Batch Annotate", command=self.batch_annotate).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(toolbar, text="Batch Rotate", command=self.start_batch_rotation).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(toolbar, text="Batch Crop", command=self.batch_crop).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(toolbar, text="Batch BG Remove", command=self.batch_bg_remove).pack(side=tk.LEFT, padx=(0, 5))

        # Batch directory assignment
        ttk.Button(toolbar, text="Assign Directory", command=self.assign_directory).pack(side=tk.LEFT, padx=(0, 5))
        
        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status_bar = ttk.Label(self.main_frame, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(fill=tk.X, pady=(5, 0))
        
        # Grid canvas with scrollbars
        canvas_frame = ttk.Frame(self.main_frame)
        canvas_frame.pack(fill=tk.BOTH, expand=True)
        
        self.canvas = tk.Canvas(canvas_frame, bg='lightgray')
        v_scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        h_scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.HORIZONTAL, command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        self.canvas.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        
        canvas_frame.grid_rowconfigure(0, weight=1)
        canvas_frame.grid_columnconfigure(0, weight=1)
        
        # Bind events
        self.canvas.bind('<Configure>', self.on_canvas_configure)
        self.canvas.bind("<MouseWheel>", self.on_mousewheel)
        
        # Selection and action menu
        self.context_menu = tk.Menu(self.parent, tearoff=0)
        self.context_menu.add_command(label="Annotate Selected", command=self.annotate_selected)
        self.context_menu.add_command(label="Rotate Selected", command=self.rotate_selected)
        self.context_menu.add_command(label="Crop Selected", command=self.crop_selected)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Select All", command=self.select_all)
        self.context_menu.add_command(label="Clear Selection", command=self.clear_selection)
        
        # Bind right-click for context menu
        self.canvas.bind("<Button-3>", self.show_context_menu)
    
    def set_image_files(self, image_files: List[str]):
        """Set the list of image files to display"""
        self.image_files = image_files
        self.selected_indices = set()
        self.display_images.clear()
        self.grid_items.clear()
        self.render_grid()
    
    def render_grid(self):
        """Render the grid of images"""
        self.canvas.delete("all")
        if not self.image_files:
            return
        
        # Calculate layout based on current options
        items_per_row = int(math.sqrt(self.current_layout))
        item_size = self.size_var.get()
        spacing = 10
        
        # Calculate number of rows needed
        total_items = min(len(self.image_files), self.current_layout)
        rows_needed = math.ceil(total_items / items_per_row)
        
        canvas_width = self.canvas.winfo_width() or 800
        canvas_height = self.canvas.winfo_height() or 600
        
        # Calculate offsets to center the grid
        grid_width = items_per_row * (item_size + spacing) - spacing
        grid_height = rows_needed * (item_size + spacing) - spacing
        x_offset = max(10, (canvas_width - grid_width) // 2)
        y_offset = max(10, (canvas_height - grid_height) // 2)
        
        self.grid_items.clear()
        
        # Render each image in the grid
        for i in range(total_items):
            row = i // items_per_row
            col = i % items_per_row
            
            x = x_offset + col * (item_size + spacing)
            y = y_offset + row * (item_size + spacing)
            
            # Load and scale image if not already cached
            img_path = self.image_files[i]
            if img_path not in self.display_images:
                try:
                    img = Image.open(img_path)
                    img.thumbnail((item_size, item_size), Image.Resampling.LANCZOS)
                    self.display_images[img_path] = ImageTk.PhotoImage(img)
                except Exception:
                    # Create placeholder for invalid images
                    img = Image.new('RGB', (item_size, item_size), color='gray')
                    self.display_images[img_path] = ImageTk.PhotoImage(img)
            
            # Create image item
            img_item = self.canvas.create_image(x, y, anchor=tk.NW, 
                                              image=self.display_images[img_path])
            
            # Create selection rectangle
            rect_item = self.canvas.create_rectangle(
                x, y, x + item_size, y + item_size,
                outline='black', width=2,
                tags=f"image_{i}"
            )
            
            # Add filename text below the image
            filename = os.path.basename(img_path)
            text_item = self.canvas.create_text(
                x + item_size//2, y + item_size + 10,
                text=filename, anchor=tk.N, fill='black',
                font=('TkDefaultFont', 8)
            )
            
            # Store the item IDs
            self.grid_items.append({
                'index': i,
                'path': img_path,
                'image_item': img_item,
                'rect_item': rect_item,
                'text_item': text_item,
                'rect_coords': (x, y, x + item_size, y + item_size)
            })
            
            # Bind click events
            self.canvas.tag_bind(f"image_{i}", "<Button-1>", 
                                lambda e, idx=i: self.on_image_click(e, idx))
            self.canvas.tag_bind(f"image_{i}", "<Control-Button-1>", 
                                lambda e, idx=i: self.on_image_ctrl_click(e, idx))
    
    def on_image_click(self, event, index):
        """Handle single image click"""
        if not (event.state & 0x4):  # If Ctrl is not pressed
            self.clear_selection()
        
        self.toggle_selection(index)
    
    def on_image_ctrl_click(self, event, index):
        """Handle Ctrl+click for multi-select"""
        self.toggle_selection(index)
    
    def toggle_selection(self, index):
        """Toggle selection of an image"""
        if index in self.selected_indices:
            self.selected_indices.remove(index)
            self.canvas.itemconfig(f"image_{index}", outline='black')
        else:
            self.selected_indices.add(index)
            self.canvas.itemconfig(f"image_{index}", outline='red', width=3)
    
    def clear_selection(self):
        """Clear all selections"""
        for idx in self.selected_indices:
            self.canvas.itemconfig(f"image_{idx}", outline='black', width=2)
        self.selected_indices.clear()
    
    def select_all(self):
        """Select all images in the current view"""
        self.selected_indices = set(range(len(self.grid_items)))
        for idx in self.selected_indices:
            self.canvas.itemconfig(f"image_{idx}", outline='red', width=3)
    
    def on_layout_changed(self, event=None):
        """Handle layout change"""
        try:
            self.current_layout = int(self.layout_var.get())
            self.render_grid()
            self.status_var.set(f"Layout: {self.current_layout} images")
        except ValueError:
            pass
    
    def on_size_changed(self, event=None):
        """Handle thumbnail size change"""
        self.render_grid()
    
    def on_canvas_configure(self, event):
        """Handle canvas resize"""
        self.render_grid()
    
    def on_mousewheel(self, event):
        """Handle mouse wheel scrolling"""
        self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    
    def show_context_menu(self, event):
        """Show context menu on right-click"""
        self.context_menu.post(event.x_root, event.y_root)
    
    def get_selected_images(self) -> List[str]:
        """Get paths of selected images"""
        return [self.grid_items[idx]['path'] for idx in self.selected_indices]
    
    # Batch processing methods
    def batch_annotate(self):
        """Start batch annotation workflow"""
        selected_images = self.get_selected_images()
        if not selected_images:
            messagebox.showwarning("Batch Annotate", "Please select images first")
            return
        
        self.start_batch_workflow(selected_images, "annotate")
    
    def batch_rotate(self):
        """Start batch rotation workflow"""
        selected_images = self.get_selected_images()
        if not selected_images:
            messagebox.showwarning("Batch Rotate", "Please select images first")
            return
        
        # Ask for rotation angle
        angle = simpledialog.askinteger("Rotate", "Enter rotation angle (0-360):", 
                                       minvalue=0, maxvalue=360, initialvalue=0)
        if angle is not None:
            self.start_batch_workflow(selected_images, "rotate", angle=angle)
    
    def batch_crop(self):
        """Start batch crop workflow"""
        selected_images = self.get_selected_images()
        if not selected_images:
            messagebox.showwarning("Batch Crop", "Please select images first")
            return
        
        self.start_batch_workflow(selected_images, "crop")
    
    def batch_bg_remove(self):
        """Start batch background removal workflow"""
        selected_images = self.get_selected_images()
        if not selected_images:
            messagebox.showwarning("Batch BG Remove", "Please select images first")
            return

        self.start_batch_workflow(selected_images, "bg_remove")

    def start_batch_rotation(self):
        """Start batch rotation workflow with 360-degree tool"""
        selected_images = self.get_selected_images()
        if not selected_images:
            messagebox.showwarning("Batch Rotation", "Please select images first")
            return

        # Open the batch rotation tool (similar to single rotation but for multiple images)
        try:
            from rotation_360_tool import BatchRotationTool
            BatchRotationTool(self.parent, selected_images, self.on_batch_rotation_complete)
        except ImportError:
            messagebox.showerror("Error", "Batch rotation tool not available")

    def on_batch_rotation_complete(self, success, message):
        """Callback when batch rotation completes"""
        if success:
            self.status_var.set(message or "Batch rotation completed")
        else:
            self.status_var.set(f"Batch rotation failed: {message}")

    def assign_directory(self):
        """Assign selected images to a specific directory by tag"""
        selected_images = self.get_selected_images()
        if not selected_images:
            messagebox.showwarning("Assign Directory", "Please select images first")
            return

        # Ask user for tag name instead of selecting directory
        tag_name = simpledialog.askstring("Tag Assignment", "Enter tag name for selected images:",
                                        initialvalue="category_name")
        if not tag_name:
            return  # User cancelled

        # Create target directory in the source directory (or use target_dir if exists)
        source_dir = os.path.dirname(selected_images[0]) if selected_images else ""
        target_dir = os.path.join(source_dir, tag_name)
        os.makedirs(target_dir, exist_ok=True)

        # Copy (not move) selected images to target directory
        copied_count = 0
        for img_path in selected_images:
            try:
                import shutil
                filename = os.path.basename(img_path)
                target_path = os.path.join(target_dir, filename)

                # If file with same name exists, add a number
                counter = 1
                original_target_path = target_path
                while os.path.exists(target_path):
                    name, ext = os.path.splitext(original_target_path)
                    target_path = f"{name}_{counter}{ext}"
                    counter += 1

                shutil.copy2(img_path, target_path)
                copied_count += 1
            except Exception as e:
                print(f"Error copying {img_path}: {e}")

        self.status_var.set(f"Tagged '{tag_name}' assigned to {copied_count}/{len(selected_images)} images (copied to {target_dir})")
        messagebox.showinfo("Success", f"Tag '{tag_name}' assigned to {copied_count} images\nCopied to: {target_dir}")
    
    def start_batch_workflow(self, images, operation, **kwargs):
        """Start batch workflow for specified operation"""
        # This would typically open a new window for the workflow
        # For now, we'll process them sequentially
        self.do_batch_processing(images, operation, **kwargs)
    
    def do_batch_processing(self, images, operation, **kwargs):
        """Process images in batch operation"""
        total = len(images)
        processed = 0
        
        for i, img_path in enumerate(images):
            try:
                # Update status
                self.status_var.set(f"Processing {operation} {i+1}/{total}: {os.path.basename(img_path)}")
                
                # Perform the operation
                if operation == "rotate":
                    angle = kwargs.get('angle', 0)
                    self.rotate_image(img_path, angle)
                elif operation == "annotate":
                    # For annotation, would open annotation tool
                    self.annotate_image(img_path)
                elif operation == "crop":
                    self.crop_image(img_path)
                elif operation == "bg_remove":
                    self.remove_background(img_path)
                
                processed += 1
            except Exception as e:
                print(f"Error processing {img_path} for {operation}: {e}")
                continue
        
        self.status_var.set(f"Batch {operation} completed: {processed}/{total} images")
        
        # Refresh the grid to show updated images
        self.render_grid()
    
    def rotate_image(self, image_path, angle):
        """Rotate a single image"""
        try:
            from PIL import Image
            img = Image.open(image_path)
            rotated = img.rotate(angle, expand=True)
            rotated.save(image_path)
        except Exception as e:
            print(f"Error rotating {image_path}: {e}")
    
    def annotate_image(self, image_path):
        """Open annotation tool for an image"""
        # Would open annotation tool
        print(f"Opening annotation tool for: {image_path}")
    
    def crop_image(self, image_path):
        """Crop an image"""
        print(f"Cropping image: {image_path}")
    
    def remove_background(self, image_path):
        """Remove background from image"""
        print(f"Removing background from: {image_path}")
    
    def get_current_display_info(self):
        """Get information about currently displayed images"""
        return {
            'total_images': len(self.image_files),
            'displayed_count': len(self.grid_items),
            'selected_count': len(self.selected_indices),
            'current_layout': self.current_layout
        }