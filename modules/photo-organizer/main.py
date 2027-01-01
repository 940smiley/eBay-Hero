#!/usr/bin/env python3
"""
Image Cleaning Application for Inventory Photos
Features:
- Deduplication (100% matches)
- Automatic image rotation
- Background removal
- Intelligent cropping
- AI identification
- Reverse image search
- AI-based auto-tagging
- Settings page
"""
import os
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import PIL.Image
import PIL.ImageTk
from pathlib import Path


class ImageCleaningApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Inventory Image Cleaner")
        self.root.geometry("1400x800")

        # Variables
        self.source_dir = tk.StringVar()
        self.target_dir = tk.StringVar()
        self.selected_subdir = tk.StringVar()
        self.image_files = []
        self.current_image_index = 0

        # Initialize settings from file
        self.load_app_settings()

    def load_app_settings(self):
        """Load application settings from config file"""
        # Initialize default values first
        try:
            from settings_manager import load_settings
            settings = load_settings()

            # Apply settings to the application's UI variables
            # Processing options
            self.rotation_var = tk.BooleanVar(value=settings['rotation'].get('enabled', True))
            self.crop_var = tk.BooleanVar(value=settings['cropping'].get('enabled', True))
            self.identify_var = tk.BooleanVar(value=settings['ai_identification'].get('enabled', True))
            self.tagging_var = tk.BooleanVar(value=settings['tagging'].get('enabled', True))

            print("Application settings loaded from config")
        except ImportError:
            print("Settings manager not available, using defaults")

            # Initialize variables with default values if settings manager is not available
            self.rotation_var = tk.BooleanVar(value=True)
            self.crop_var = tk.BooleanVar(value=True)
            self.identify_var = tk.BooleanVar(value=True)
            self.tagging_var = tk.BooleanVar(value=True)
        except Exception as e:
            print(f"Error loading settings: {e}")

            # Initialize with defaults in case of error
            self.rotation_var = tk.BooleanVar(value=True)
            self.crop_var = tk.BooleanVar(value=True)
            self.identify_var = tk.BooleanVar(value=True)
            self.tagging_var = tk.BooleanVar(value=True)

        # Create UI after settings are loaded
        self.create_widgets()

    def create_widgets(self):
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # Configuration frame
        config_frame = ttk.LabelFrame(main_frame, text="Configuration", padding="10")
        config_frame.grid(row=0, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)

        # Source directory
        ttk.Label(config_frame, text="Source Directory:").grid(row=0, column=0, sticky=tk.W, padx=5)
        ttk.Entry(config_frame, textvariable=self.source_dir, width=50).grid(row=0, column=1, padx=5)
        ttk.Button(config_frame, text="Browse", command=self.browse_source).grid(row=0, column=2, padx=5)

        # Subdirectory selection
        ttk.Label(config_frame, text="Subdirectory:").grid(row=1, column=0, sticky=tk.W, padx=5)
        self.subdir_combo = ttk.Combobox(config_frame, textvariable=self.selected_subdir, width=47, state="readonly")
        self.subdir_combo.grid(row=1, column=1, padx=5, pady=5)
        ttk.Button(config_frame, text="Refresh", command=self.refresh_subdirs).grid(row=1, column=2, padx=5)

        # Target directory
        ttk.Label(config_frame, text="Target Directory:").grid(row=2, column=0, sticky=tk.W, padx=5)
        ttk.Entry(config_frame, textvariable=self.target_dir, width=50).grid(row=2, column=1, padx=5)
        ttk.Button(config_frame, text="Browse", command=self.browse_target).grid(row=2, column=2, padx=5)

        # Control buttons
        controls_frame = ttk.Frame(main_frame)
        controls_frame.grid(row=1, column=0, columnspan=3, pady=10)

        ttk.Button(controls_frame, text="Load Images", command=self.load_images).pack(side=tk.LEFT, padx=5)
        ttk.Button(controls_frame, text="Deduplicate", command=self.deduplicate).pack(side=tk.LEFT, padx=5)
        ttk.Button(controls_frame, text="Process All", command=self.process_all).pack(side=tk.LEFT, padx=5)
        ttk.Button(controls_frame, text="Settings", command=self.open_settings).pack(side=tk.LEFT, padx=5)

        # Image display area
        image_frame = ttk.LabelFrame(main_frame, text="Image Preview", padding="10")
        image_frame.grid(row=2, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=5, pady=5)

        self.image_label = ttk.Label(image_frame)
        self.image_label.pack(expand=True)

        # Image navigation
        nav_frame = ttk.Frame(image_frame)
        nav_frame.pack(pady=5)

        ttk.Button(nav_frame, text="Previous", command=self.prev_image).pack(side=tk.LEFT, padx=5)
        self.image_counter = ttk.Label(nav_frame, text="0/0")
        self.image_counter.pack(side=tk.LEFT, padx=5)
        ttk.Button(nav_frame, text="Next", command=self.next_image).pack(side=tk.LEFT, padx=5)

        # Manual editing tools
        edit_frame = ttk.LabelFrame(image_frame, text="Manual Editing", padding="5")
        edit_frame.pack(pady=5)

        # Rotation buttons
        rotation_frame = ttk.Frame(edit_frame)
        rotation_frame.pack(side=tk.LEFT, padx=5)
        ttk.Label(rotation_frame, text="Rotation:").pack()
        ttk.Button(rotation_frame, text="90°", command=lambda: self.manual_rotate(90)).pack(pady=2)
        ttk.Button(rotation_frame, text="180°", command=lambda: self.manual_rotate(180)).pack(pady=2)
        ttk.Button(rotation_frame, text="270°", command=lambda: self.manual_rotate(270)).pack(pady=2)

        # Crop button
        crop_frame = ttk.Frame(edit_frame)
        crop_frame.pack(side=tk.LEFT, padx=5)
        ttk.Button(crop_frame, text="Crop Tool", command=self.open_crop_tool).pack(pady=2)

        # Process options
        options_frame = ttk.LabelFrame(main_frame, text="Processing Options", padding="10")
        options_frame.grid(row=2, column=1, sticky=(tk.W, tk.E, tk.N, tk.S), padx=5, pady=5)


        # Checkbuttons for other processing options
        self.rotation_var = tk.BooleanVar(value=True)
        self.crop_var = tk.BooleanVar(value=True)
        self.identify_var = tk.BooleanVar(value=True)
        self.tagging_var = tk.BooleanVar(value=True)

        ttk.Checkbutton(options_frame, text="Auto Rotate", variable=self.rotation_var).pack(anchor=tk.W, pady=2)
        ttk.Checkbutton(options_frame, text="Intelligent Crop", variable=self.crop_var).pack(anchor=tk.W, pady=2)
        ttk.Checkbutton(options_frame, text="AI Identify", variable=self.identify_var).pack(anchor=tk.W, pady=2)
        ttk.Checkbutton(options_frame, text="Auto Tag", variable=self.tagging_var).pack(anchor=tk.W, pady=2)

        # Process single image button
        ttk.Button(options_frame, text="Process Current Image", command=self.process_current).pack(pady=10)

        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(10, 0))

        # Configure grid weights for resizing
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=2)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(2, weight=1)
    
    def browse_source(self):
        directory = filedialog.askdirectory()
        if directory:
            self.source_dir.set(directory)
            self.refresh_subdirs()  # Refresh subdirectories after selecting source

    def browse_target(self):
        directory = filedialog.askdirectory()
        if directory:
            self.target_dir.set(directory)

    def refresh_subdirs(self):
        """Refresh the list of subdirectories in the source directory"""
        source_path = self.source_dir.get()
        if not source_path or not os.path.isdir(source_path):
            return

        # Get all subdirectories
        subdirs = []
        for item in os.listdir(source_path):
            item_path = os.path.join(source_path, item)
            if os.path.isdir(item_path):
                subdirs.append(item)

        # Update the combobox
        self.subdir_combo['values'] = ['(All)'] + subdirs
        if subdirs:
            self.selected_subdir.set(subdirs[0])  # Select first subdirectory by default
        else:
            self.selected_subdir.set('(All)')  # Or show all if no subdirs

    def load_images(self):
        source_path = self.source_dir.get()
        if not source_path:
            messagebox.showerror("Error", "Please select a source directory")
            return

        # Determine which directory to load from
        if self.selected_subdir.get() and self.selected_subdir.get() != '(All)':
            load_path = os.path.join(source_path, self.selected_subdir.get())
        else:
            load_path = source_path

        # Find all image files
        image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp', '.gif'}
        self.image_files = []

        if os.path.isdir(load_path):
            for root, dirs, files in os.walk(load_path):
                for file in files:
                    if Path(file).suffix.lower() in image_extensions:
                        self.image_files.append(os.path.join(root, file))
        else:
            messagebox.showwarning("Warning", f"Directory does not exist: {load_path}")

        self.current_image_index = 0
        self.update_image_display()
        self.status_var.set(f"Loaded {len(self.image_files)} images from {os.path.basename(load_path)}")

    def update_image_display(self):
        if not self.image_files or self.current_image_index >= len(self.image_files):
            self.image_label.configure(image='')
            self.image_counter.config(text="0/0")
            return

        image_path = self.image_files[self.current_image_index]
        try:
            # Load and resize image for display
            img = PIL.Image.open(image_path)
            img.thumbnail((400, 400))  # Resize for display
            photo = PIL.ImageTk.PhotoImage(img)
            self.image_label.configure(image=photo)
            self.image_label.image = photo  # Keep a reference
            self.image_counter.config(text=f"{self.current_image_index + 1}/{len(self.image_files)}")
        except Exception as e:
            self.status_var.set(f"Error loading image: {str(e)}")

    def prev_image(self):
        if self.image_files and self.current_image_index > 0:
            self.current_image_index -= 1
            self.update_image_display()

    def next_image(self):
        if self.image_files and self.current_image_index < len(self.image_files) - 1:
            self.current_image_index += 1
            self.update_image_display()

    def manual_rotate(self, angle):
        """Manually rotate the current image by a specified angle"""
        if not self.image_files or self.current_image_index >= len(self.image_files):
            messagebox.showerror("Error", "No image selected")
            return

        image_path = self.image_files[self.current_image_index]

        try:
            # Load the image
            img = PIL.Image.open(image_path)
            # Rotate the image
            rotated_img = img.rotate(angle, expand=True)
            # Save the rotated image back to the same file
            rotated_img.save(image_path)

            # Update the display
            self.update_image_display()
            self.status_var.set(f"Image rotated by {angle} degrees")
        except Exception as e:
            messagebox.showerror("Error", f"Error rotating image: {str(e)}")

    def open_crop_tool(self):
        """Open a simple crop tool window"""
        # This is a placeholder for a more advanced crop tool
        # For now, let's just show a message
        messagebox.showinfo("Crop Tool", "Crop tool would open here. This would allow manual cropping of the current image.")

    def deduplicate(self):
        try:
            from deduplication import ImageDeduplicator
        except ImportError as e:
            messagebox.showerror("Import Error", f"Could not import deduplication module: {str(e)}")
            return

        source_path = self.source_dir.get()
        if not source_path:
            messagebox.showerror("Error", "Please select a source directory")
            return

        try:
            # Create deduplicator with settings from GUI
            dedup = ImageDeduplicator()
            deleted_files, duplicate_groups = dedup.deduplicate_directory(source_path)

            self.status_var.set(f"Deduplication complete. Deleted {len(deleted_files)} files.")
            messagebox.showinfo("Deduplication Complete",
                              f"Found and removed {len(deleted_files)} duplicate images.")
        except Exception as e:
            messagebox.showerror("Error", f"Error during deduplication: {str(e)}")
    
    def process_current(self):
        try:
            from rotation import ImageRotator
            from cropping import ImageCropper
        except ImportError as e:
            messagebox.showerror("Import Error", f"Could not import required modules: {str(e)}")
            return

        if not self.image_files or self.current_image_index >= len(self.image_files):
            messagebox.showerror("Error", "No image selected")
            return

        image_path = self.image_files[self.current_image_index]
        self.status_var.set(f"Processing current image: {os.path.basename(image_path)}")

        try:
            # Apply rotation if enabled
            if self.rotation_var.get():
                rotator = ImageRotator(rotation_enabled=True)
                rotator.rotate_image(image_path)

            # Apply intelligent cropping if enabled
            if self.crop_var.get():
                cropper = ImageCropper()
                cropper.process_image(image_path, image_path)  # Process in place

            # Update display to show processed image
            self.update_image_display()
            self.status_var.set("Current image processed successfully")
        except Exception as e:
            messagebox.showerror("Error", f"Error processing image: {str(e)}")

    def process_all(self):
        try:
            from rotation import ImageRotator
            from cropping import ImageCropper
        except ImportError as e:
            messagebox.showerror("Import Error", f"Could not import required modules: {str(e)}")
            return

        if not self.image_files:
            messagebox.showerror("Error", "No images loaded")
            return

        self.status_var.set("Processing all images...")

        try:
            # Apply rotation if enabled
            if self.rotation_var.get():
                rotator = ImageRotator(rotation_enabled=True)
                rotator.batch_rotate(self.image_files,
                                    progress_callback=lambda i, total:
                                    self.status_var.set(f"Rotating: {i}/{total}"))

            # Apply intelligent cropping if enabled
            if self.crop_var.get():
                cropper = ImageCropper()
                for i, path in enumerate(self.image_files):
                    cropper.process_image(path, path)  # Process in place
                    self.status_var.set(f"Cropping: {i+1}/{len(self.image_files)}")

            self.status_var.set(f"Processing complete. Processed {len(self.image_files)} images.")
        except Exception as e:
            messagebox.showerror("Error", f"Error processing images: {str(e)}")
        
    def open_settings(self):
        # Open settings window
        try:
            from settings import SettingsWindow
            SettingsWindow(self.root)
        except ImportError as e:
            messagebox.showerror("Import Error", f"Could not load settings window: {str(e)}")


def main():
    root = tk.Tk()
    app = ImageCleaningApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()