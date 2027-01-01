"""
Settings window for the Inventory Image Cleaner application
Contains all configurable options for the various features
"""

import tkinter as tk
from tkinter import ttk
from settings_manager import load_settings, save_settings


class SettingsWindow:
    def __init__(self, parent):
        self.parent = parent
        self.window = tk.Toplevel(parent)
        self.window.title("Settings")
        self.window.geometry("700x600")

        # Create notebook for different setting categories
        self.notebook = ttk.Notebook(self.window)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Initialize settings variables
        self.init_settings()

        # Create tabs
        self.create_general_tab()
        self.create_deduplication_tab()
        self.create_rotation_tab()
        self.create_background_removal_tab()
        self.create_cropping_tab()
        self.create_ai_identification_tab()
        self.create_tagging_tab()
        self.create_ollama_tab()

        # Buttons frame
        button_frame = ttk.Frame(self.window)
        button_frame.pack(fill=tk.X, padx=10, pady=(0, 10))

        ttk.Button(button_frame, text="Save", command=self.save_settings).pack(side=tk.RIGHT, padx=5)
        ttk.Button(button_frame, text="Cancel", command=self.cancel_settings).pack(side=tk.RIGHT)

        # Load settings to UI
        self.load_settings_to_ui()
    
    def init_settings(self):
        """Initialize setting variables with default values"""
        # General settings
        self.resize_width = tk.IntVar(value=1920)
        self.resize_height = tk.IntVar(value=1080)
        self.quality = tk.IntVar(value=95)
        
        # Deduplication settings
        self.hash_algorithm = tk.StringVar(value="phash")
        self.threshold = tk.DoubleVar(value=0.95)
        
        # Rotation settings
        self.rotation_enabled = tk.BooleanVar(value=True)
        self.rotation_method = tk.StringVar(value="auto")
        
        # Background removal settings
        self.bg_removal_enabled = tk.BooleanVar(value=True)
        self.bg_removal_model = tk.StringVar(value="u2net")
        self.bg_removal_post_process = tk.BooleanVar(value=True)
        
        # Cropping settings
        self.crop_enabled = tk.BooleanVar(value=True)
        self.crop_aspect_ratio = tk.StringVar(value="free")
        self.crop_padding = tk.IntVar(value=10)
        
        # AI identification settings
        self.identification_enabled = tk.BooleanVar(value=True)
        self.ollama_model = tk.StringVar(value="llava")
        self.prompt_template = tk.StringVar(
            value="Describe this image in detail, focusing on the object's category, color, and features."
        )
        
        # Tagging settings
        self.tagging_enabled = tk.BooleanVar(value=True)
        self.tagging_method = tk.StringVar(value="similarity")
        self.tagging_similarity_threshold = tk.DoubleVar(value=0.7)
        
        # Ollama settings
        self.ollama_host = tk.StringVar(value="http://localhost:11434")
        self.ollama_timeout = tk.IntVar(value=300)
        
        # Load any existing settings from file
        self.load_settings()

    def load_settings(self):
        """Load settings from file and update variables"""
        from settings_manager import load_settings as load_app_settings
        settings = load_app_settings()

        # Update all the tk variables with loaded values
        self.resize_width.set(settings['general']['max_width'])
        self.resize_height.set(settings['general']['max_height'])
        self.quality.set(settings['general']['quality'])

        self.hash_algorithm.set(settings['deduplication']['algorithm'])
        self.threshold.set(settings['deduplication']['threshold'])

        self.rotation_enabled.set(settings['rotation']['enabled'])
        self.rotation_method.set(settings['rotation']['method'])

        self.bg_removal_enabled.set(settings['background_removal']['enabled'])
        self.bg_removal_model.set(settings['background_removal']['model'])
        self.bg_removal_post_process.set(settings['background_removal']['post_process'])

        self.crop_enabled.set(settings['cropping']['enabled'])
        self.crop_aspect_ratio.set(settings['cropping']['aspect_ratio'])
        self.crop_padding.set(settings['cropping']['padding'])

        self.identification_enabled.set(settings['ai_identification']['enabled'])
        self.ollama_model.set(settings['ai_identification']['model'])
        self.prompt_template.set(settings['ai_identification']['prompt_template'])

        self.tagging_enabled.set(settings['tagging']['enabled'])
        self.tagging_method.set(settings['tagging']['method'])
        self.tagging_similarity_threshold.set(settings['tagging']['similarity_threshold'])

        self.ollama_host.set(settings['ollama']['host'])
        self.ollama_timeout.set(settings['ollama']['timeout'])

    def load_settings_to_ui(self):
        """Load settings to UI (placeholder - values are already loaded to variables)"""
        # The values are already loaded into tk variables by load_settings
        # The UI automatically reflects the tk variable values
        pass

    def save_settings(self):
        """Save settings to file"""
        from settings_manager import set_setting

        # Save all settings
        set_setting('general', 'max_width', self.resize_width.get())
        set_setting('general', 'max_height', self.resize_height.get())
        set_setting('general', 'quality', self.quality.get())

        set_setting('deduplication', 'algorithm', self.hash_algorithm.get())
        set_setting('deduplication', 'threshold', self.threshold.get())

        set_setting('rotation', 'enabled', self.rotation_enabled.get())
        set_setting('rotation', 'method', self.rotation_method.get())

        set_setting('background_removal', 'enabled', self.bg_removal_enabled.get())
        set_setting('background_removal', 'model', self.bg_removal_model.get())
        set_setting('background_removal', 'post_process', self.bg_removal_post_process.get())

        set_setting('cropping', 'enabled', self.crop_enabled.get())
        set_setting('cropping', 'aspect_ratio', self.crop_aspect_ratio.get())
        set_setting('cropping', 'padding', self.crop_padding.get())

        set_setting('ai_identification', 'enabled', self.identification_enabled.get())
        set_setting('ai_identification', 'model', self.ollama_model.get())
        set_setting('ai_identification', 'prompt_template', self.prompt_template.get())

        set_setting('tagging', 'enabled', self.tagging_enabled.get())
        set_setting('tagging', 'method', self.tagging_method.get())
        set_setting('tagging', 'similarity_threshold', self.tagging_similarity_threshold.get())

        set_setting('ollama', 'host', self.ollama_host.get())
        set_setting('ollama', 'timeout', self.ollama_timeout.get())

        # Close the settings window
        self.window.destroy()

    def create_general_tab(self):
        """Create the general settings tab"""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="General")
        
        # Image processing settings
        processing_frame = ttk.LabelFrame(frame, text="Image Processing", padding=10)
        processing_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Label(processing_frame, text="Max Width:").grid(row=0, column=0, sticky=tk.W)
        width_entry = ttk.Entry(processing_frame, textvariable=self.resize_width, width=10)
        width_entry.grid(row=0, column=1, padx=5, pady=2)

        ttk.Label(processing_frame, text="Max Height:").grid(row=0, column=2, sticky=tk.W)
        height_entry = ttk.Entry(processing_frame, textvariable=self.resize_height, width=10)
        height_entry.grid(row=0, column=3, padx=5, pady=2)

        ttk.Label(processing_frame, text="Quality (1-100):").grid(row=1, column=0, sticky=tk.W)
        quality_entry = ttk.Entry(processing_frame, textvariable=self.quality, width=10)
        quality_entry.grid(row=1, column=1, padx=5, pady=2)
    
    def create_deduplication_tab(self):
        """Create the deduplication settings tab"""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="Deduplication")
        
        # Hash algorithm
        hash_frame = ttk.LabelFrame(frame, text="Hash Algorithm", padding=10)
        hash_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Label(hash_frame, text="Algorithm:").grid(row=0, column=0, sticky=tk.W)
        hash_combo = ttk.Combobox(hash_frame, textvariable=self.hash_algorithm, 
                                 values=["phash", "ahash", "dhash", "chash", "whash"], state="readonly")
        hash_combo.grid(row=0, column=1, padx=5, pady=2)
        
        # Threshold
        ttk.Label(hash_frame, text="Similarity Threshold:").grid(row=1, column=0, sticky=tk.W)
        threshold_entry = ttk.Entry(hash_frame, textvariable=self.threshold, width=10)
        threshold_entry.grid(row=1, column=1, padx=5, pady=2)
    
    def create_rotation_tab(self):
        """Create the rotation settings tab"""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="Rotation")
        
        # Enable rotation
        enable_frame = ttk.LabelFrame(frame, text="Enable", padding=10)
        enable_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Checkbutton(enable_frame, text="Auto Rotate Images", variable=self.rotation_enabled).pack(anchor=tk.W)
        
        # Method
        method_frame = ttk.LabelFrame(frame, text="Method", padding=10)
        method_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Label(method_frame, text="Rotation Method:").pack(anchor=tk.W)
        method_combo = ttk.Combobox(method_frame, textvariable=self.rotation_method, 
                                   values=["auto", "exif", "angle_detection"], state="readonly")
        method_combo.pack(pady=5)
    
    def create_background_removal_tab(self):
        """Create the background removal settings tab"""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="Background Removal")
        
        # Enable background removal
        enable_frame = ttk.LabelFrame(frame, text="Enable", padding=10)
        enable_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Checkbutton(enable_frame, text="Remove Background", variable=self.bg_removal_enabled).pack(anchor=tk.W)
        
        # Model selection
        model_frame = ttk.LabelFrame(frame, text="Model", padding=10)
        model_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Label(model_frame, text="Model:").pack(anchor=tk.W)
        model_combo = ttk.Combobox(model_frame, textvariable=self.bg_removal_model, 
                                  values=["u2net", "u2netp", "u2net_human_seg", "silueta", 
                                         "isnet-general-use", "isnet-anime"], state="readonly")
        model_combo.pack(pady=5)
        
        # Post-processing
        post_frame = ttk.LabelFrame(frame, text="Post Processing", padding=10)
        post_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Checkbutton(post_frame, text="Post-process mask", variable=self.bg_removal_post_process).pack(anchor=tk.W)
    
    def create_cropping_tab(self):
        """Create the cropping settings tab"""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="Cropping")
        
        # Enable cropping
        enable_frame = ttk.LabelFrame(frame, text="Enable", padding=10)
        enable_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Checkbutton(enable_frame, text="Intelligent Crop", variable=self.crop_enabled).pack(anchor=tk.W)
        
        # Aspect ratio
        aspect_frame = ttk.LabelFrame(frame, text="Aspect Ratio", padding=10)
        aspect_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Label(aspect_frame, text="Aspect Ratio:").pack(anchor=tk.W)
        aspect_combo = ttk.Combobox(aspect_frame, textvariable=self.crop_aspect_ratio, 
                                   values=["free", "1:1", "4:3", "16:9", "3:2", "2:3"], state="readonly")
        aspect_combo.pack(pady=5)
        
        # Padding
        padding_frame = ttk.LabelFrame(frame, text="Padding", padding=10)
        padding_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Label(padding_frame, text="Padding (pixels):").pack(anchor=tk.W)
        padding_entry = ttk.Entry(padding_frame, textvariable=self.crop_padding, width=10)
        padding_entry.pack(pady=5)
    
    def create_ai_identification_tab(self):
        """Create the AI identification settings tab"""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="AI Identification")
        
        # Enable identification
        enable_frame = ttk.LabelFrame(frame, text="Enable", padding=10)
        enable_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Checkbutton(enable_frame, text="AI Identify Objects", variable=self.identification_enabled).pack(anchor=tk.W)
        
        # Model selection
        model_frame = ttk.LabelFrame(frame, text="Model", padding=10)
        model_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Label(model_frame, text="Ollama Model:").pack(anchor=tk.W)
        model_combo = ttk.Combobox(model_frame, textvariable=self.ollama_model, 
                                  values=["llava", "bakllava", "moondream", "minicpm-v"], state="readonly")
        model_combo.pack(pady=5)
        
        # Prompt template
        prompt_frame = ttk.LabelFrame(frame, text="Prompt Template", padding=10)
        prompt_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        ttk.Label(prompt_frame, text="Prompt:").pack(anchor=tk.W)
        self.prompt_text = tk.Text(prompt_frame, height=6, wrap=tk.WORD)
        self.prompt_text.pack(fill=tk.BOTH, expand=True, pady=5)
        self.prompt_text.insert(tk.END, self.prompt_template.get())
    
    def create_tagging_tab(self):
        """Create the tagging settings tab"""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="Tagging")
        
        # Enable tagging
        enable_frame = ttk.LabelFrame(frame, text="Enable", padding=10)
        enable_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Checkbutton(enable_frame, text="Auto-tag Images", variable=self.tagging_enabled).pack(anchor=tk.W)
        
        # Method selection
        method_frame = ttk.LabelFrame(frame, text="Method", padding=10)
        method_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Label(method_frame, text="Tagging Method:").pack(anchor=tk.W)
        method_combo = ttk.Combobox(method_frame, textvariable=self.tagging_method, 
                                   values=["similarity", "classification", "clustering"], state="readonly")
        method_combo.pack(pady=5)
        
        # Similarity threshold
        threshold_frame = ttk.LabelFrame(frame, text="Similarity Threshold", padding=10)
        threshold_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Label(threshold_frame, text="Threshold (0.0-1.0):").pack(anchor=tk.W)
        threshold_entry = ttk.Entry(threshold_frame, textvariable=self.tagging_similarity_threshold, width=10)
        threshold_entry.pack(pady=5)
    
    def create_ollama_tab(self):
        """Create the Ollama settings tab"""
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="Ollama")
        
        # Host settings
        host_frame = ttk.LabelFrame(frame, text="Connection", padding=10)
        host_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Label(host_frame, text="Host:").grid(row=0, column=0, sticky=tk.W)
        host_entry = ttk.Entry(host_frame, textvariable=self.ollama_host, width=30)
        host_entry.grid(row=0, column=1, padx=5, pady=2)
        
        ttk.Label(host_frame, text="Timeout (seconds):").grid(row=1, column=0, sticky=tk.W)
        timeout_entry = ttk.Entry(host_frame, textvariable=self.ollama_timeout, width=10)
        timeout_entry.grid(row=1, column=1, padx=5, pady=2)
    
    def save_settings(self):
        """Save settings to file"""
        # Update prompt template from text widget
        self.prompt_template.set(self.prompt_text.get("1.0", tk.END).strip())
        
        # Here you would typically save settings to a config file
        # For now, just close the window
        self.window.destroy()
        
    def cancel_settings(self):
        """Cancel without saving"""
        self.window.destroy()
    
    def load_settings(self):
        """Load settings from file"""
        # Here you would typically load settings from a config file
        # For now, just return
        pass