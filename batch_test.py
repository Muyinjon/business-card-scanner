import os
import pandas as pd
from src.ocr_engine import OCREngine
from src.parser import BusinessCardParser
import logging

logging.basicConfig(level=logging.INFO)

def main():
    image_dir = "images"
    output_file = "batch_test_results.csv"
    
    if not os.path.exists(image_dir):
        print(f"Directory {image_dir} not found.")
        return

    files = [f for f in os.listdir(image_dir) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
    print(f"Found {len(files)} images to process.")

    engine = OCREngine()
    parser = BusinessCardParser()
    results = []

    for i, filename in enumerate(files):
        print(f"[{i+1}/{len(files)}] Processing {filename}...")
        try:
            filepath = os.path.join(image_dir, filename)
            # New API returns list of dicts with 'text' and 'bbox'
            extracted_data = engine.process_image(filepath)
            
            # New API returns nested dicts {'value':..., 'coords':...}
            parsed_data = parser.parse(extracted_data)
            
            # Flatten for CSV
            row = {'Filename': filename}
            for key, val in parsed_data.items():
                if val and isinstance(val, dict):
                    row[key] = val['value']
                else:
                    row[key] = None
            
            results.append(row)
        except Exception as e:
            print(f"Error processing {filename}: {e}")

    df = pd.DataFrame(results)
    
    # Reorder columns
    cols = ['Filename', 'Name', 'Title', 'Company', 'Email', 'Phone', 'Website']
    cols = [c for c in cols if c in df.columns]
    df = df[cols]
    
    df.to_csv(output_file, index=False)
    print(f"Batch processing complete. Results saved to {output_file}")
    print(df.head())

if __name__ == "__main__":
    main()
