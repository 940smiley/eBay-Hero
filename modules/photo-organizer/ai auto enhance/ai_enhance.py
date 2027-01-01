import sys, os
from concurrent.futures import ThreadPoolExecutor, as_completed
from PIL import Image, ImageEnhance
from datetime import datetime
import pillow_heif  # Required for HEIC support

def log(line, log_path):
    ts = datetime.utcnow().isoformat()
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(f"[{ts}] {line}\n")

def enhance_one(path, log_path):
    try:
        log(f"START  AI: {path}", log_path)

        # Register HEIF format
        pillow_heif.register_heif_opener()

        # Handle HEIC to JPG conversion
        if path.lower().endswith('.heic'):
            img = Image.open(path)
            # Convert HEIC to JPG
            new_path = path.rsplit('.', 1)[0] + '.jpg'

            # Check if a .jpg file with the same name already exists to avoid conflicts
            counter = 1
            original_new_path = new_path
            while os.path.exists(new_path):
                name_part = original_new_path.rsplit('.', 1)[0]
                new_path = f"{name_part}_{counter}.jpg"
                counter += 1

            img.save(new_path, 'JPEG', quality=95)

            # Remove the original HEIC file
            os.remove(path)
            log(f"CONVERTED HEIC to JPG: {path} -> {new_path}", log_path)

            # Update path to the new JPG file for further processing
            path = new_path

        # Handle JPEG normalization to JPG extension
        elif path.lower().endswith('.jpeg'):
            # Remove the original JPEG file after renaming to JPG
            new_path = path.rsplit('.', 1)[0] + '.jpg'
            if new_path != path:  # Only rename if extension differs
                # Check if a .jpg file with the same name already exists to avoid conflicts
                counter = 1
                original_new_path = new_path
                while os.path.exists(new_path):
                    name_part = original_new_path.rsplit('.', 1)[0]
                    new_path = f"{name_part}_{counter}.jpg"
                    counter += 1

                os.rename(path, new_path)
                log(f"NORMALIZED JPEG to JPG: {path} -> {new_path}", log_path)
                path = new_path

        # Process the image file (could be original JPG/PNG or converted JPG from HEIC)
        if path.lower().endswith(('.jpg', '.jpeg', '.png', '.heic')):
            img = Image.open(path)

            # Basic "AI-like" enhancement
            img = ImageEnhance.Contrast(img).enhance(1.2)
            img = ImageEnhance.Sharpness(img).enhance(1.3)
            img = ImageEnhance.Color(img).enhance(1.1)

            img.save(path)
            log(f"OK     AI: {path}", log_path)

        # Remove associated metadata files
        remove_metadata_files(path, log_path)

    except Exception as e:
        log(f"ERROR  AI: {path} - {e}", log_path)

def remove_metadata_files(image_path, log_path):
    """Remove associated metadata files like .supplemental-metadata.json"""
    try:
        base_path = os.path.splitext(image_path)[0]
        metadata_path = base_path + ".supplemental-metadata.json"

        if os.path.exists(metadata_path):
            os.remove(metadata_path)
            log(f"REMOVED metadata: {metadata_path}", log_path)
    except Exception as e:
        log(f"ERROR removing metadata for {image_path} - {e}", log_path)

def main():
    if len(sys.argv) < 3:
        print("Usage: ai_enhance.py <folder> <log_file>")
        sys.exit(1)

    folder = sys.argv[1]
    log_path = sys.argv[2]

    if not folder or not os.path.isdir(folder):
        print("ERROR: Invalid or missing folder path:", folder)
        sys.exit(1)

    images = []
    for root, dirs, files in os.walk(folder):
        for name in files:
            if name.lower().endswith((".jpg", ".jpeg", ".png", ".heic")):
                images.append(os.path.join(root, name))

    if not images:
        log("No images found for AI enhancement.", log_path)
        return

    log(f"AI enhancement starting. Files: {len(images)}", log_path)

    max_workers = min(8, len(images))
    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        futures = [ex.submit(enhance_one, p, log_path) for p in images]
        for _ in as_completed(futures):
            pass

    log("AI enhancement completed.", log_path)

if __name__ == "__main__":
    main()
