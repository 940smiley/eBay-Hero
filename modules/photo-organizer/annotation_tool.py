"""
Image annotation tool for creating bounding boxes with labels
"""

import os
import json
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk, ImageDraw
import numpy as np


class AnnotationTool:
    """Interactive tool for creating bounding boxes with labels on images"""
    
    def __init__(self, parent, image_path: str, callback):
        self.window = tk.Toplevel(parent)
        self.window.title("Image Annotation Tool")
        self.window.geometry("1200x800")
        self.window.transient(parent)
        self.window.grab_set()
        
        self.image_path = image_path
        self.callback = callback
        self.original_image = Image.open(image_path)
        self.current_image = self.original_image.copy()
        self.canvas_image = None
        
        # Annotation state
        self.annotations = []  # List of (x, y, x2, y2, label)
        self.current_annotation = None  # (x, y, x2, y2)
        self.current_label = tk.StringVar(value="object")
        self.drawing = False
        self.start_x = 0
        self.start_y = 0
        
        # Scale factors for image resizing
        self.scale_x = 1.0
        self.scale_y = 1.0
        self.status_var = None
        
        self.setup_ui()
        self.load_existing_annotations()
    
    def setup_ui(self):
        """Setup the user interface"""
        main_frame = ttk.Frame(self.window)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Toolbar
        toolbar = ttk.Frame(main_frame)
        toolbar.pack(fill=tk.X, pady=(0, 10))
        
        # Label input
        ttk.Label(toolbar, text="Label:").pack(side=tk.LEFT, padx=(0, 5))
        self.current_label = tk.StringVar(value="object")
        self.label_combo = ttk.Combobox(toolbar, textvariable=self.current_label, width=20, state="normal")
        self.label_combo.pack(side=tk.LEFT, padx=(0, 10))

        # Load available labels from all annotation files in the directory
        all_labels = self._get_all_available_labels()
        self.label_combo['values'] = all_labels
        
        # Control buttons
        ttk.Button(toolbar, text="Add Bounding Box", command=self.start_drawing).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(toolbar, text="Clear All", command=self.clear_annotations).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(toolbar, text="Save Annotations", command=self.save_annotations).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(toolbar, text="Preview", command=self.preview_annotations).pack(side=tk.LEFT, padx=(0, 5))
        
        # Canvas frame
        canvas_frame = ttk.Frame(main_frame)
        canvas_frame.pack(fill=tk.BOTH, expand=True)
        
        # Canvas for drawing
        self.canvas = tk.Canvas(canvas_frame, bg='white', scrollregion=(0, 0, 1000, 1000))
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        h_scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.HORIZONTAL, command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Grid canvas and scrollbars
        self.canvas.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        
        canvas_frame.grid_rowconfigure(0, weight=1)
        canvas_frame.grid_columnconfigure(0, weight=1)
        
        # Bind canvas events
        self.canvas.bind("<Button-1>", self.on_canvas_click)
        self.canvas.bind("<B1-Motion>", self.on_canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_canvas_release)
        
        # Initialize status variable
        self.status_var = tk.StringVar(value=f"Image: {os.path.basename(self.image_path)} | Annotations: {len(self.annotations)}")

        # Load and display image
        self.display_image()

        # Status bar
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(fill=tk.X, pady=(5, 0))
    
    def display_image(self):
        """Display the image with annotations"""
        # Resize image to fit canvas while maintaining aspect ratio
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        
        if canvas_width <= 1 or canvas_height <= 1:
            canvas_width, canvas_height = 800, 600  # Default size
        
        img_width, img_height = self.original_image.size
        scale = min(canvas_width / img_width, canvas_height / img_height)
        new_width = int(img_width * scale)
        new_height = int(img_height * scale)
        
        # Store scale factors for coordinate conversion
        self.scale_x = img_width / new_width
        self.scale_y = img_height / new_height
        
        # Resize the image
        display_img = self.original_image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        
        # Draw annotations on the image
        draw = ImageDraw.Draw(display_img)
        
        for x, y, x2, y2, label in self.annotations:
            # Scale coordinates to display size
            scaled_x = x / self.scale_x
            scaled_y = y / self.scale_y
            scaled_x2 = x2 / self.scale_x
            scaled_y2 = y2 / self.scale_y
            
            # Draw bounding box
            draw.rectangle([scaled_x, scaled_y, scaled_x2, scaled_y2], outline="red", width=2)
            
            # Draw label
            draw.text((scaled_x, scaled_y - 10), label, fill="red")
        
        # Convert to PhotoImage and display
        self.canvas_image = ImageTk.PhotoImage(display_img)
        
        # Clear canvas and add image
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor=tk.NW, image=self.canvas_image)
        
        # Update status
        self.status_var.set(f"Image: {os.path.basename(self.image_path)} | Annotations: {len(self.annotations)}")
    
    def on_canvas_click(self, event):
        """Handle mouse click on canvas"""
        if not self.drawing:
            return
        
        self.start_x = event.x
        self.start_y = event.y
        self.current_annotation = (event.x, event.y, event.x, event.y)
    
    def on_canvas_drag(self, event):
        """Handle mouse drag on canvas"""
        if not self.drawing or self.current_annotation is None:
            return
        
        # Update current annotation
        self.current_annotation = (self.start_x, self.start_y, event.x, event.y)
        
        # Redraw image with temporary annotation
        self.display_image()
        
        # Draw temporary annotation
        self.canvas.create_rectangle(
            self.start_x, self.start_y, event.x, event.y,
            outline="blue", width=2, dash=(4, 2)
        )
    
    def on_canvas_release(self, event):
        """Handle mouse release on canvas"""
        if not self.drawing or self.current_annotation is None:
            return
        
        x, y, x2, y2 = self.current_annotation
        
        # Add annotation to list (convert to original image coordinates)
        orig_x = x * self.scale_x
        orig_y = y * self.scale_y
        orig_x2 = x2 * self.scale_x
        orig_y2 = y2 * self.scale_y
        
        # Ensure coordinates are in correct order
        min_x = min(orig_x, orig_x2)
        min_y = min(orig_y, orig_y2)
        max_x = max(orig_x, orig_x2)
        max_y = max(orig_y, orig_y2)
        
        label = self.current_label.get().strip()
        if label == "":
            label = "object"
        
        self.annotations.append((min_x, min_y, max_x, max_y, label))
        
        # Redraw with new annotation
        self.display_image()
        
        # Reset drawing state
        self.drawing = False
        self.current_annotation = None
        self.label_entry.delete(0, tk.END)
    
    def start_drawing(self):
        """Start drawing mode"""
        self.drawing = True
    
    def clear_annotations(self):
        """Clear all annotations"""
        self.annotations = []
        self.display_image()
    
    def save_annotations(self):
        """Save annotations to JSON file"""
        try:
            # Create annotation filename
            base_name, _ = os.path.splitext(self.image_path)
            annotation_file = f"{base_name}_annotations.json"
            
            # Prepare annotations data
            annotations_data = {
                "image_path": self.image_path,
                "image_size": self.original_image.size,
                "annotations": [
                    {"bbox": [x, y, x2, y2], "label": label}
                    for x, y, x2, y2, label in self.annotations
                ]
            }
            
            # Save to file
            with open(annotation_file, 'w') as f:
                json.dump(annotations_data, f, indent=2)
            
            messagebox.showinfo("Success", f"Annotations saved to {annotation_file}")
            self.callback(True, f"Annotations saved to {annotation_file}")
            self.window.destroy()
        
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save annotations: {str(e)}")
    
    def load_existing_annotations(self):
        """Load existing annotations if they exist"""
        try:
            base_name, _ = os.path.splitext(self.image_path)
            annotation_file = f"{base_name}_annotations.json"
            
            if os.path.exists(annotation_file):
                with open(annotation_file, 'r') as f:
                    data = json.load(f)
                
                self.annotations = [
                    (a["bbox"][0], a["bbox"][1], a["bbox"][2], a["bbox"][3], a["label"])
                    for a in data.get("annotations", [])
                ]
        except Exception as e:
            print(f"Could not load existing annotations: {str(e)}")
    
    def preview_annotations(self):
        """Preview the annotations with bounding boxes"""
        # This method is already implemented in display_image
        self.display_image()


class AnnotationManager:
    """Manages image annotation functionality"""
    
    def __init__(self, config_manager):
        self.config = config_manager
    
    def create_annotation_session(self, parent, image_path: str, callback):
        """Start an annotation session for an image"""
        AnnotationTool(parent, image_path, callback)
    
    def get_annotation_file_path(self, image_path: str) -> str:
        """Get the expected annotation file path for an image"""
        base_name, _ = os.path.splitext(image_path)
        return f"{base_name}_annotations.json"
    
    def has_annotations(self, image_path: str) -> bool:
        """Check if annotations exist for an image"""
        annotation_file = self.get_annotation_file_path(image_path)
        return os.path.exists(annotation_file)
    
    def load_annotations(self, image_path: str) -> dict:
        """Load annotations for an image"""
        annotation_file = self.get_annotation_file_path(image_path)
        
        if os.path.exists(annotation_file):
            with open(annotation_file, 'r') as f:
                return json.load(f)
        
        return {}

    def _get_all_available_labels(self) -> List[str]:
        """Get all available annotation labels from annotation files in the same directory as the image"""
        import glob
        directory = os.path.dirname(self.image_path)
        annotation_files = glob.glob(os.path.join(directory, "*_annotations.json"))

        all_labels = set()

        # Add labels from existing annotation files
        for ann_file in annotation_files:
            try:
                with open(ann_file, 'r') as f:
                    annotation_data = json.load(f)
                    for ann in annotation_data.get("annotations", []):
                        label = ann.get("label", "object")
                        all_labels.add(label)
            except Exception:
                continue  # Skip invalid files

        # Add some common default labels
        default_labels = ["object", "product", "item", "background", "foreground", "part", "component", "text", "logo"]
        all_labels.update(default_labels)

        return sorted(list(all_labels))