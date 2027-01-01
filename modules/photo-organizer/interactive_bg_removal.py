"""
Interactive background removal module for the Inventory Image Cleaner
Provides manual brush tools for precise foreground/background selection
"""

import os
import numpy as np
import cv2
from PIL import Image, ImageTk
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional, List, Tuple


class InteractiveBackgroundRemoval:
    def __init__(self, parent, image_path: str, callback):
        self.window = tk.Toplevel(parent)
        self.window.title("Interactive Background Removal")
        self.window.geometry("1200x800")
        self.window.transient(parent)
        self.window.grab_set()
        
        self.image_path = image_path
        self.callback = callback
        self.original_image = Image.open(image_path)
        self.current_image = self.original_image.copy()
        self.canvas_image = None
        
        # Tool states
        self.current_tool = "brush"  # "brush", "background_brush", "selection"
        self.brush_size = 10
        self.foreground_mask = None
        self.background_mask = None
        self.temp_mask = None
        self.is_drawing = False
        self.last_x, self.last_y = None, None
        
        # Canvas elements
        self.canvas = None
        self.image_on_canvas = None
        self.mask_on_canvas = None
        
        self.setup_ui()
        self.setup_image()
    
    def setup_ui(self):
        """Setup the user interface"""
        # Main container using grid for better layout control
        self.window.grid_rowconfigure(0, weight=1)
        self.window.grid_columnconfigure(0, weight=1)

        main_frame = ttk.Frame(self.window)
        main_frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        main_frame.grid_rowconfigure(1, weight=1)
        main_frame.grid_columnconfigure(0, weight=1)

        # Toolbar
        toolbar = ttk.Frame(main_frame)
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        toolbar.grid_columnconfigure(6, weight=1)  # For spacing

        # Tools
        ttk.Label(toolbar, text="Tools:").grid(row=0, column=0, sticky="w", padx=(0, 5))

        self.tool_var = tk.StringVar(value="brush")
        ttk.Radiobutton(toolbar, text="Foreground Brush", variable=self.tool_var,
                       value="brush", command=self.on_tool_change).grid(row=0, column=1, sticky="w")
        ttk.Radiobutton(toolbar, text="Background Brush", variable=self.tool_var,
                       value="background_brush", command=self.on_tool_change).grid(row=0, column=2, sticky="w", padx=(10, 0))

        # Brush size
        ttk.Label(toolbar, text="Brush Size:").grid(row=0, column=3, sticky="w", padx=(20, 5))
        self.brush_size_var = tk.IntVar(value=10)
        brush_scale = ttk.Scale(toolbar, from_=1, to=50, variable=self.brush_size_var,
                               command=self.on_brush_size_change, length=150)
        brush_scale.grid(row=0, column=4, sticky="w", padx=(0, 5))
        self.brush_size_label = ttk.Label(toolbar, text="10")
        self.brush_size_label.grid(row=0, column=5, sticky="w")

        # Actions
        ttk.Button(toolbar, text="Apply Mask", command=self.apply_mask).grid(row=0, column=7, sticky="e", padx=(0, 5))
        ttk.Button(toolbar, text="Reset", command=self.reset_masks).grid(row=0, column=8, sticky="e", padx=(0, 5))
        ttk.Button(toolbar, text="Preview", command=self.preview_result).grid(row=0, column=9, sticky="e", padx=(0, 5))

        # Canvas frame
        canvas_frame = ttk.Frame(main_frame)
        canvas_frame.grid(row=1, column=0, sticky="nsew")
        canvas_frame.grid_rowconfigure(0, weight=1)
        canvas_frame.grid_columnconfigure(0, weight=1)

        # Create canvas with scrollbars using pack within canvas_frame
        canvas_container = tk.Frame(canvas_frame)
        canvas_container.grid(row=0, column=0, sticky="nsew")

        # Setup canvas and scrollbars
        self.canvas = tk.Canvas(canvas_container, bg='gray')

        h_scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.HORIZONTAL, command=self.canvas.xview)
        v_scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.VERTICAL, command=self.canvas.yview)

        self.canvas.configure(xscrollcommand=h_scrollbar.set, yscrollcommand=v_scrollbar.set)

        # Pack canvas and scrollbars (can't mix grid and pack in the same parent, so using canvas_frame)
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        self.canvas.grid(row=0, column=0, sticky="nsew")

        # Bind canvas events
        self.canvas.bind("<Button-1>", self.on_canvas_click)
        self.canvas.bind("<B1-Motion>", self.on_canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_canvas_release)
        self.canvas.bind("<Button-3>", self.on_right_click)  # For erasing

        # Status bar
        self.status_var = tk.StringVar(value="Select an area or use brushes to mark foreground/background")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.grid(row=2, column=0, sticky="ew", pady=(5, 0))
    
    def setup_image(self):
        """Setup the image on canvas"""
        # Initialize required attributes
        self.working_image = None
        self.canvas_image = None
        self.image_on_canvas = None
        self.scale_x = 1.0
        self.scale_y = 1.0

        # Convert PIL image to display format
        img_array = np.array(self.original_image)
        if len(img_array.shape) == 3:
            # Convert RGB to BGR for OpenCV
            self.working_image = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
        else:
            self.working_image = img_array

        # Initialize masks
        h, w = self.working_image.shape[:2]
        self.foreground_mask = np.zeros((h, w), dtype=np.uint8)
        self.background_mask = np.zeros((h, w), dtype=np.uint8)
        self.temp_mask = np.zeros((h, w), dtype=np.uint8)

        # Display the image
        self.display_image()
    
    def display_image(self):
        """Display the current state of the image with masks"""
        # Create a copy of the original image to work with
        display_img = self.working_image.copy()
        
        # Overlay masks on the image
        overlay = display_img.copy()
        
        # Highlight foreground areas in green
        overlay[self.foreground_mask == 255] = [0, 255, 0]  # Green for foreground
        
        # Highlight background areas in red
        overlay[self.background_mask == 255] = [0, 0, 255]  # Red for background
        
        # Blend overlay with original
        cv2.addWeighted(overlay, 0.3, display_img, 0.7, 0, display_img)
        
        # Convert to PIL and then to PhotoImage
        display_pil = Image.fromarray(cv2.cvtColor(display_img, cv2.COLOR_BGR2RGB))
        
        # Resize to fit canvas while maintaining aspect ratio
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        
        if canvas_width <= 1 or canvas_height <= 1:
            canvas_width, canvas_height = 800, 600  # Default size
        
        img_width, img_height = display_pil.size
        scale = min(canvas_width / img_width, canvas_height / img_height)
        new_width = int(img_width * scale)
        new_height = int(img_height * scale)
        
        display_pil = display_pil.resize((new_width, new_height), Image.Resampling.LANCZOS)
        
        # Store scale for converting canvas coords to image coords
        self.scale_x = img_width / new_width
        self.scale_y = img_height / new_height
        
        # Convert to PhotoImage and display on canvas
        self.canvas_image = ImageTk.PhotoImage(display_pil)
        
        # Clear canvas and add image
        self.canvas.delete("all")
        self.image_on_canvas = self.canvas.create_image(0, 0, anchor=tk.NW, image=self.canvas_image)
        
        # Update scroll region
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
    
    def on_tool_change(self):
        """Handle tool changes"""
        self.current_tool = self.tool_var.get()
        tool_names = {
            "brush": "Foreground Brush",
            "background_brush": "Background Brush",
            "selection": "Selection Tool"
        }
        self.status_var.set(f"Tool: {tool_names[self.current_tool]}. Click and drag to mark areas.")
    
    def on_brush_size_change(self, value):
        """Handle brush size changes"""
        self.brush_size = int(float(value))
        self.brush_size_var.set(self.brush_size)
        self.brush_size_label.config(text=str(self.brush_size))
    
    def on_canvas_click(self, event):
        """Handle mouse click on canvas"""
        self.is_drawing = True
        self.last_x = event.x
        self.last_y = event.y
        
        # Convert canvas coordinates to image coordinates
        img_x = int(event.x * self.scale_x)
        img_y = int(event.y * self.scale_y)
        
        # Draw on the appropriate mask
        if self.current_tool == "brush":  # Foreground brush
            cv2.circle(self.foreground_mask, (img_x, img_y), self.brush_size, 255, -1)
        elif self.current_tool == "background_brush":  # Background brush
            cv2.circle(self.background_mask, (img_x, img_y), self.brush_size, 255, -1)
        
        self.display_image()
    
    def on_canvas_drag(self, event):
        """Handle mouse drag on canvas"""
        if not self.is_drawing:
            return
        
        img_x = int(event.x * self.scale_x)
        img_y = int(event.y * self.scale_y)
        
        # Draw a line from last point to current point
        if self.last_x is not None and self.last_y is not None:
            last_img_x = int(self.last_x * self.scale_x)
            last_img_y = int(self.last_y * self.scale_y)
            
            if self.current_tool == "brush":  # Foreground brush
                cv2.line(self.foreground_mask, (last_img_x, last_img_y), (img_x, img_y), 
                        255, self.brush_size * 2, cv2.LINE_AA)
            elif self.current_tool == "background_brush":  # Background brush
                cv2.line(self.background_mask, (last_img_x, last_img_y), (img_x, img_y), 
                        255, self.brush_size * 2, cv2.LINE_AA)
        
        self.last_x = event.x
        self.last_y = event.y
        self.display_image()
    
    def on_canvas_release(self, event):
        """Handle mouse release on canvas"""
        self.is_drawing = False
        self.last_x = None
        self.last_y = None
    
    def on_right_click(self, event):
        """Handle right-click for erasing"""
        # Convert canvas coordinates to image coordinates
        img_x = int(event.x * self.scale_x)
        img_y = int(event.y * self.scale_y)
        
        # Erase from the appropriate mask based on which one has content at this position
        if self.foreground_mask[img_y, img_x] > 0:
            cv2.circle(self.foreground_mask, (img_x, img_y), self.brush_size, 0, -1)
        elif self.background_mask[img_y, img_x] > 0:
            cv2.circle(self.background_mask, (img_x, img_y), self.brush_size, 0, -1)
        
        self.display_image()
    
    def reset_masks(self):
        """Reset all masks"""
        if self.working_image is not None:
            h, w = self.working_image.shape[:2]
            self.foreground_mask = np.zeros((h, w), dtype=np.uint8)
            self.background_mask = np.zeros((h, w), dtype=np.uint8)
        self.display_image()
        self.status_var.set("Masks reset. Select an area or use brushes to mark foreground/background.")
    
    def apply_mask(self):
        """Apply the masks to perform background removal using GrabCut algorithm"""
        try:
            # Use GrabCut algorithm with the provided masks
            mask = np.zeros(self.working_image.shape[:2], np.uint8)
            
            # Create a temporary mask combining foreground and background
            temp_mask = np.zeros(mask.shape, dtype=np.uint8)
            temp_mask[self.foreground_mask == 255] = cv2.GC_FGD  # Foreground
            temp_mask[self.background_mask == 255] = cv2.GC_BGD  # Background
            
            # For areas that are neither foreground nor background, mark as possible background
            temp_mask[(temp_mask == 0)] = cv2.GC_PR_BGD
            
            # Create foreground and background models
            bgdModel = np.zeros((1, 65), np.float64)
            fgdModel = np.zeros((1, 65), np.float64)
            
            # Apply GrabCut with mask
            mask, bgdModel, fgdModel = cv2.grabCut(
                self.working_image, 
                temp_mask, 
                None,  # No rectangle, using mask only
                bgdModel, 
                fgdModel, 
                5, 
                cv2.GC_INIT_WITH_MASK
            )
            
            # Create final mask where 0 and 2 are background, 1 and 3 are foreground
            final_mask = np.where((mask == 2) | (mask == 0), 0, 255).astype('uint8')
            
            # Apply mask to image
            result = self.working_image.copy()
            result[:, :, 0] = result[:, :, 0] * (final_mask / 255)  # B channel
            result[:, :, 1] = result[:, :, 1] * (final_mask / 255)  # G channel
            result[:, :, 2] = result[:, :, 2] * (final_mask / 255)  # R channel
            
            # Create alpha channel based on mask
            result = np.dstack([result, final_mask])
            
            # Save the result back to the original image path
            output_img = Image.fromarray(result, 'RGBA')
            output_img.save(self.image_path)
            
            # Update original image
            self.original_image = Image.open(self.image_path)
            self.current_image = self.original_image.copy()
            
            self.callback(True, "Background removed successfully using brush selections")
            self.window.destroy()
            
        except Exception as e:
            messagebox.showerror("Error", f"Error applying mask: {str(e)}")
    
    def preview_result(self):
        """Preview the current result without applying"""
        try:
            # Create a temporary mask combining foreground and background
            temp_mask = np.zeros(self.working_image.shape[:2], dtype=np.uint8)
            temp_mask[self.foreground_mask == 255] = cv2.GC_FGD  # Foreground
            temp_mask[self.background_mask == 255] = cv2.GC_BGD  # Background
            
            # For areas that are neither foreground nor background, mark as possible background
            temp_mask[(temp_mask == 0)] = cv2.GC_PR_BGD
            
            # Create foreground and background models
            bgdModel = np.zeros((1, 65), np.float64)
            fgdModel = np.zeros((1, 65), np.float64)
            
            # Apply GrabCut with mask
            mask, bgdModel, fgdModel = cv2.grabCut(
                self.working_image, 
                temp_mask, 
                None,  # No rectangle, using mask only
                bgdModel, 
                fgdModel, 
                5, 
                cv2.GC_INIT_WITH_MASK
            )
            
            # Create final mask where 0 and 2 are background, 1 and 3 are foreground
            final_mask = np.where((mask == 2) | (mask == 0), 0, 255).astype('uint8')
            
            # Apply mask to image
            result = self.working_image.copy()
            result[:, :, 0] = result[:, :, 0] * (final_mask / 255)  # B channel
            result[:, :, 1] = result[:, :, 1] * (final_mask / 255)  # G channel
            result[:, :, 2] = result[:, :, 2] * (final_mask / 255)  # R channel
            
            # Create alpha channel based on mask
            result = np.dstack([result, final_mask])
            
            # Display preview in a new window
            preview_window = tk.Toplevel(self.window)
            preview_window.title("Preview")
            preview_window.geometry("600x400")
            
            # Convert to PIL Image and then to PhotoImage
            preview_img = Image.fromarray(result, 'RGBA')
            
            # Resize for preview
            preview_img.thumbnail((600, 400))
            preview_photo = ImageTk.PhotoImage(preview_img)
            
            # Create label to show preview
            preview_label = ttk.Label(preview_window, image=preview_photo)
            preview_label.image = preview_photo  # Keep reference
            preview_label.pack(padx=10, pady=10)
            
        except Exception as e:
            messagebox.showerror("Error", f"Error creating preview: {str(e)}")


class BrushBasedBackgroundRemoval:
    """Background removal using brush-based manual selection"""
    
    def __init__(self, config_manager):
        self.config = config_manager
        self.bg_removal_enabled = config_manager.get('background_removal.enabled', True)
    
    def process_single(self, image_path: str, output_path: str) -> str:
        """Process single image with brush-based background removal"""
        # For this implementation, we'll open the interactive tool
        # In a real application, you might want to handle this differently
        
        # For now, return the original path as this requires user interaction
        return image_path
    
    def open_interactive_tool(self, parent, image_path: str, callback):
        """Open the interactive brush tool"""
        InteractiveBackgroundRemoval(parent, image_path, callback)