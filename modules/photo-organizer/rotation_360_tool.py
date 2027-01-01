"""
360-degree rotation tool for precise image rotation
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import math
from PIL import Image, ImageTk
import os


class Rotation360Tool:
    """360-degree rotation tool with circular angle selector"""
    
    def __init__(self, parent, image_path, callback):
        self.window = tk.Toplevel(parent)
        self.window.title("360° Rotation Tool")
        self.window.geometry("800x700")
        self.window.transient(parent)
        self.window.grab_set()
        
        self.image_path = image_path
        self.callback = callback
        self.angle = 0.0
        self.original_image = None
        self.display_image = None
        self.canvas_image = None
        
        # Load original image
        self.load_image()
        
        self.setup_ui()
        self.update_display()
    
    def load_image(self):
        """Load the original image"""
        try:
            self.original_image = Image.open(self.image_path)
        except Exception as e:
            messagebox.showerror("Error", f"Could not load image: {e}")
            self.window.destroy()
    
    def setup_ui(self):
        """Setup the user interface"""
        main_frame = ttk.Frame(self.window)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Control panel
        control_frame = ttk.Frame(main_frame)
        control_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Angle display
        ttk.Label(control_frame, text="Angle:").pack(side=tk.LEFT)
        self.angle_var = tk.StringVar(value="0.0°")
        ttk.Label(control_frame, textvariable=self.angle_var).pack(side=tk.LEFT, padx=(5, 20))
        
        # Circular rotation widget
        self.rotation_frame = ttk.Frame(main_frame)
        self.rotation_frame.pack(expand=True, fill=tk.BOTH)
        
        # Create rotation canvas
        self.rotation_canvas = tk.Canvas(self.rotation_frame, 
                                         width=400, height=400, 
                                         bg='white', highlightthickness=1)
        self.rotation_canvas.pack(pady=20)
        
        # Draw the initial rotation circle
        self.draw_rotation_circle()
        
        # Bind events to the rotation canvas
        self.rotation_canvas.bind("<Button-1>", self.on_rotation_click)
        self.rotation_canvas.bind("<B1-Motion>", self.on_rotation_drag)
        
        # Preview frame
        self.preview_frame = ttk.LabelFrame(main_frame, text="Preview", padding=10)
        self.preview_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))
        
        # Preview canvas
        self.preview_canvas = tk.Canvas(self.preview_frame, bg='gray')
        self.preview_canvas.pack(fill=tk.BOTH, expand=True)
        
        # Action buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Button(button_frame, text="Apply", command=self.apply_rotation).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(button_frame, text="Reset", command=self.reset_angle).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(button_frame, text="Cancel", command=self.window.destroy).pack(side=tk.RIGHT)
        
        # Keyboard shortcuts
        self.window.bind('<Left>', lambda e: self.adjust_angle(-1))
        self.window.bind('<Right>', lambda e: self.adjust_angle(1))
        self.window.bind('<KeyPress>', self.on_key_press)
        self.window.focus_set()
    
    def draw_rotation_circle(self):
        """Draw the rotation circle with angle indicator"""
        self.rotation_canvas.delete("all")
        
        # Circle parameters
        center_x, center_y = 200, 200
        radius = 150
        
        # Draw outer circle
        self.rotation_canvas.create_oval(
            center_x - radius, center_y - radius,
            center_x + radius, center_y + radius,
            outline='black', width=2
        )
        
        # Draw angle markers every 45 degrees
        for angle in range(0, 360, 45):
            rad = math.radians(angle)
            x1 = center_x + (radius - 10) * math.cos(rad)
            y1 = center_y + (radius - 10) * math.sin(rad)
            x2 = center_x + radius * math.cos(rad)
            y2 = center_y + radius * math.sin(rad)
            self.rotation_canvas.create_line(x1, y1, x2, y2, fill='gray', width=1)
            
            # Add angle text
            text_x = center_x + (radius - 30) * math.cos(rad)
            text_y = center_y + (radius - 30) * math.sin(rad)
            self.rotation_canvas.create_text(text_x, text_y, text=f"{angle}°", 
                                           fill='darkgray', font=('Arial', 8))
        
        # Draw center point
        self.rotation_canvas.create_oval(
            center_x - 5, center_y - 5,
            center_x + 5, center_y + 5,
            fill='red', outline='black'
        )
        
        # Draw angle indicator
        rad = math.radians(self.angle)
        indicator_x = center_x + radius * math.cos(rad)
        indicator_y = center_y + radius * math.sin(rad)
        
        # Draw line from center to indicator
        self.rotation_canvas.create_line(center_x, center_y, indicator_x, indicator_y,
                                       fill='red', width=3)
        
        # Draw indicator point
        self.rotation_canvas.create_oval(
            indicator_x - 8, indicator_y - 8,
            indicator_x + 8, indicator_y + 8,
            fill='red', outline='black', width=2
        )
    
    def update_display(self):
        """Update the preview with rotated image"""
        if self.original_image:
            # Rotate the image
            rotated_img = self.original_image.rotate(-self.angle, expand=True)
            
            # Resize for preview
            preview_size = min(300, 300)  # Fit in preview area
            img_width, img_height = rotated_img.size
            
            # Calculate scaling factor to fit in preview while maintaining aspect ratio
            scale = min(preview_size / img_width, preview_size / img_height)
            new_width = int(img_width * scale)
            new_height = int(img_height * scale)
            
            if new_width > 0 and new_height > 0:
                resized_img = rotated_img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                
                # Convert to PhotoImage
                self.display_image = ImageTk.PhotoImage(resized_img)
                
                # Update preview canvas
                self.preview_canvas.delete("all")
                self.preview_canvas.create_image(
                    self.preview_canvas.winfo_width() // 2,
                    self.preview_canvas.winfo_height() // 2,
                    anchor=tk.CENTER, image=self.display_image
                )
        
        # Update angle display
        self.angle_var.set(f"{self.angle:.1f}°")
        
        # Redraw rotation circle
        self.draw_rotation_circle()
    
    def on_rotation_click(self, event):
        """Handle click on rotation circle"""
        center_x, center_y = 200, 200
        dx = event.x - center_x
        dy = event.y - center_y
        
        # Calculate distance from center
        distance = math.sqrt(dx*dx + dy*dy)
        
        # Only process if click is near the circle (within a reasonable range)
        if 130 < distance < 170:  # Allow some tolerance
            # Calculate angle in radians
            angle_rad = math.atan2(dy, dx)
            
            # Convert to degrees and normalize to 0-360 range
            angle_deg = math.degrees(angle_rad)
            if angle_deg < 0:
                angle_deg += 360
            
            self.angle = angle_deg
            self.update_display()
    
    def on_rotation_drag(self, event):
        """Handle dragging on rotation circle"""
        self.on_rotation_click(event)  # Same logic as click
    
    def reset_angle(self):
        """Reset angle to 0"""
        self.angle = 0.0
        self.update_display()
    
    def apply_rotation(self):
        """Apply the rotation to the image file"""
        try:
            # Rotate the original image
            rotated_img = self.original_image.rotate(-self.angle, expand=True)
            
            # Save back to the same file
            rotated_img.save(self.image_path)
            
            # Call the callback
            self.callback(True, f"Rotation applied: {self.angle:.1f}°")
            
            # Close the tool
            self.window.destroy()
            
        except Exception as e:
            messagebox.showerror("Error", f"Could not save rotated image: {e}")
    
    def adjust_angle(self, delta):
        """Adjust angle by delta degrees"""
        self.angle = (self.angle + delta) % 360
        self.update_display()
    
    def on_key_press(self, event):
        """Handle keyboard input"""
        if event.keysym in ['Up', 'Right']:
            self.adjust_angle(1)
        elif event.keysym in ['Down', 'Left']:
            self.adjust_angle(-1)
        elif event.keysym == 'Return':
            self.apply_rotation()
        elif event.keysym == 'Escape':
            self.window.destroy()


class BatchRotationTool:
    """Batch rotation tool for multiple images"""
    
    def __init__(self, parent, image_paths, callback):
        self.window = tk.Toplevel(parent)
        self.window.title("Batch Rotation Tool")
        self.window.geometry("600x500")
        self.window.transient(parent)
        self.window.grab_set()
        
        self.image_paths = image_paths
        self.callback = callback
        self.current_index = 0
        
        self.setup_ui()
        self.load_current_image()
    
    def setup_ui(self):
        """Setup the batch rotation UI"""
        main_frame = ttk.Frame(self.window)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Header
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.status_var = tk.StringVar()
        ttk.Label(header_frame, textvariable=self.status_var).pack(side=tk.LEFT)
        
        # Rotation tool area
        self.rotation_area = ttk.Frame(main_frame)
        self.rotation_area.pack(fill=tk.BOTH, expand=True)
        
        # Navigation and controls
        control_frame = ttk.Frame(main_frame)
        control_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Button(control_frame, text="Prev", command=self.prev_image).pack(side=tk.LEFT, padx=(0, 5))
        self.position_var = tk.StringVar()
        ttk.Label(control_frame, textvariable=self.position_var).pack(side=tk.LEFT, padx=10)
        ttk.Button(control_frame, text="Next", command=self.next_image).pack(side=tk.LEFT, padx=(5, 0))
        
        ttk.Separator(control_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=20)
        
        ttk.Button(control_frame, text="Apply to All", command=self.apply_to_all).pack(side=tk.LEFT, padx=5)
        ttk.Button(control_frame, text="Apply to Remaining", command=self.apply_to_remaining).pack(side=tk.LEFT, padx=5)
        ttk.Button(control_frame, text="Finish", command=self.finish_batch).pack(side=tk.RIGHT)
    
    def load_current_image(self):
        """Load the current image for rotation"""
        if 0 <= self.current_index < len(self.image_paths):
            image_path = self.image_paths[self.current_index]
            self.status_var.set(f"Rotating: {os.path.basename(image_path)}")
            self.position_var.set(f"{self.current_index + 1} of {len(self.image_paths)}")
            
            # Destroy existing rotation tool if any
            for widget in self.rotation_area.winfo_children():
                widget.destroy()
            
            # Create new rotation tool
            self.rotation_tool = Rotation360Tool(self.rotation_area, image_path, self.on_rotation_complete)
            self.rotation_tool.window.destroy()  # Remove extra window
            self.rotation_tool.rotation_frame.pack(fill=tk.BOTH, expand=True)
        else:
            self.status_var.set("No images to rotate")
    
    def on_rotation_complete(self, success, message):
        """Handle completion of rotation for current image"""
        if success:
            self.next_image()
    
    def prev_image(self):
        """Move to previous image"""
        if self.current_index > 0:
            self.current_index -= 1
            self.load_current_image()
    
    def next_image(self):
        """Move to next image"""
        if self.current_index < len(self.image_paths) - 1:
            self.current_index += 1
            self.load_current_image()
    
    def apply_to_all(self):
        """Apply current rotation to all images"""
        # This would implement applying a uniform rotation to all images
        messagebox.showinfo("Info", "Apply to all functionality would be implemented here")
    
    def apply_to_remaining(self):
        """Apply current rotation to remaining images"""
        messagebox.showinfo("Info", "Apply to remaining functionality would be implemented here")
    
    def finish_batch(self):
        """Finish batch rotation"""
        self.callback(True, "Batch rotation completed")
        self.window.destroy()