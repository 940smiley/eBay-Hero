import tkinter as tk
from tkinter import filedialog
from tkinter import ttk
import subprocess
import os
import threading

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

def run_pipeline(folder, progress, status_label):
    try:
        status_label.config(text="Running pipeline...")
        progress.start(10)

        ps_script = os.path.join(SCRIPT_DIR, "enhance.ps1")

        args = [
            "pwsh",
            "-NoProfile",
            "-ExecutionPolicy", "Bypass",
            "-File", ps_script,
            "-Folder", folder
        ]

        result = subprocess.run(args)

        if result.returncode == 0:
            status_label.config(text="Done. Check logs.")
        else:
            status_label.config(text=f"Error (exit {result.returncode}). See logs.")

    except Exception as e:
        status_label.config(text=f"Exception: {e}")

    finally:
        progress.stop()
        on_run.running = False  # release lock


def on_run():
    # Prevent double invocation
    if getattr(on_run, "running", False):
        return
    on_run.running = True

    folder = folder_var.get()
    if not folder:
        status_label.config(text="Select a folder first.")
        on_run.running = False
        return

    # Run pipeline on background thread
    t = threading.Thread(
        target=run_pipeline,
        args=(folder, progress, status_label),
        daemon=True
    )
    t.start()


def browse_folder():
    folder = filedialog.askdirectory()
    if folder:
        folder_var.set(folder)
        status_label.config(text=f"Selected: {folder}")


# Initialize running flag
on_run.running = False

root = tk.Tk()
root.title("AI Auto Photo Enhancer")
root.geometry("420x220")

folder_var = tk.StringVar()

tk.Label(root, text="Source folder:").pack(anchor="w", padx=10, pady=(10, 0))

frame_path = tk.Frame(root)
frame_path.pack(fill="x", padx=10)

entry = tk.Entry(frame_path, textvariable=folder_var)
entry.pack(side="left", fill="x", expand=True)

btn_browse = tk.Button(frame_path, text="Browse", command=browse_folder)
btn_browse.pack(side="left", padx=(5, 0))

tk.Label(root, text="No backups - modifies images in place").pack(anchor="w", padx=10, pady=(10, 0))

progress = ttk.Progressbar(root, mode="indeterminate")
progress.pack(fill="x", padx=10, pady=(15, 5))

status_label = tk.Label(root, text="Select a folder and run.")
status_label.pack(anchor="w", padx=10)

btn_run = tk.Button(root, text="Run", command=on_run)
btn_run.pack(pady=(5, 10))

root.mainloop()