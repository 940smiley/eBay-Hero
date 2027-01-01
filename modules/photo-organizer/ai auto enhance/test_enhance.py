import os
import tempfile
from PIL import Image
import pillow_heif

# Test script to verify the new functionality
def test_functionality():
    print("Testing the enhanced ai_enhance.py functionality...")
    
    # Register HEIF opener
    pillow_heif.register_heif_opener()
    
    # Create a temporary directory for testing
    with tempfile.TemporaryDirectory() as temp_dir:
        print(f"Created temp directory: {temp_dir}")
        
        # Create a test HEIC file (simulate by creating a JPG and renaming it)
        test_img = Image.new('RGB', (100, 100), color='red')
        test_heic_path = os.path.join(temp_dir, "test.HEIC")
        test_img.save(test_heic_path, 'JPEG')  # Save as JPEG but with HEIC extension
        
        # Create a test JPEG file
        test_jpeg_path = os.path.join(temp_dir, "test.jpeg")
        test_img.save(test_jpeg_path, 'JPEG')
        
        # Create a test metadata file
        test_metadata_path = os.path.join(temp_dir, "test.supplemental-metadata.json")
        with open(test_metadata_path, 'w') as f:
            f.write('{}')
        
        print(f"Created test files:")
        print(f"- {test_heic_path}")
        print(f"- {test_jpeg_path}")
        print(f"- {test_metadata_path}")
        
        # Verify files exist initially
        print(f"HEIC file exists before processing: {os.path.exists(test_heic_path)}")
        print(f"JPEG file exists before processing: {os.path.exists(test_jpeg_path)}")
        print(f"Metadata file exists before processing: {os.path.exists(test_metadata_path)}")
        
        # Import and test the functions from ai_enhance
        import sys
        sys.path.insert(0, os.path.dirname(__file__))
        import ai_enhance
        
        # Test the remove_metadata_files function
        ai_enhance.remove_metadata_files(os.path.join(temp_dir, "test.jpg"), os.path.join(temp_dir, "test.log"))
        
        print(f"Metadata file exists after calling remove_metadata_files: {os.path.exists(test_metadata_path)}")
        
        # Test the conversion logic manually
        # Convert HEIC to JPG
        if os.path.exists(test_heic_path):
            img = Image.open(test_heic_path)
            new_path = test_heic_path.rsplit('.', 1)[0] + '.jpg'
            img.save(new_path, 'JPEG', quality=95)
            os.remove(test_heic_path)  # Remove original HEIC
            print(f"Converted HEIC to JPG: exists={os.path.exists(new_path)}")
        
        # Normalize JPEG to JPG (with conflict handling like in the main script)
        if os.path.exists(test_jpeg_path):
            new_path = test_jpeg_path.rsplit('.', 1)[0] + '.jpg'
            if new_path != test_jpeg_path:
                # Handle potential conflicts with existing .jpg file (like in main script)
                counter = 1
                original_new_path = new_path
                while os.path.exists(new_path):
                    name_part = original_new_path.rsplit('.', 1)[0]
                    new_path = f"{name_part}_{counter}.jpg"
                    counter += 1

                os.rename(test_jpeg_path, new_path)
                print(f"Normalized JPEG to JPG: exists={os.path.exists(new_path)}")
        
        print("Test completed successfully!")

if __name__ == "__main__":
    test_functionality()