import os
from src.ocr_engine import OCREngine

def main():
    image_dir = "images"
    # Pick the first image found
    try:
        files = os.listdir(image_dir)
        image_files = [f for f in files if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
        
        if not image_files:
            print("No images found in 'images' directory.")
            return

        test_image = os.path.join(image_dir, image_files[0])
        print(f"Testing OCR on: {test_image}")

        engine = OCREngine()
        text_lines = engine.process_image(test_image)

        print("\n--- Extracted Text ---")
        for line in text_lines:
            print(line)
        print("----------------------")

    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    main()

