# Business Card Scanner

A local, open-source tool to batch process images of business cards, extract contact information using OCR, and export the data to CSV. Now features an interactive "Human-in-the-Loop" review system.

## Features
- **Batch Processing:** Scan an entire folder of images at once.
- **OCR Technology:** Powered by EasyOCR (PyTorch) for robust text recognition.
- **Smart Parsing:** Automatically extracts Name, Email, Phone, Company, and Website.
- **Interactive Review:** 
  - **Visual Feedback:** See exactly where the data was pulled from on the image.
  - **Click-to-Edit:** Click a bounding box on the image to select and edit that field.
  - **Real-time Sync:** Updates to the form highlight the relevant part of the image.
- **Privacy First:** Runs entirely on your local machine. No data is uploaded to the cloud.
- **Export:** Download extracted data as a CSV file.

## Installation

1. **Prerequisites:**
   - Python 3.8 or higher installed.

2. **Setup:**
   Open your terminal in this directory and run:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

1. **Start the Application:**
   Run the following command in your terminal:
   ```bash
   streamlit run src/app.py
   ```

2. **Using the Interface:**
   - **Configuration:** Verify the image folder path (defaults to `images/`).
   - **Process:** Click "Process All Images" to start the batch OCR job.
   - **Export:** Once finished, you can download the raw CSV immediately.
   - **Interactive Review:** 
     - Select a specific card from the dropdown menu.
     - **Left Side:** Shows the image with green bounding boxes around detected text.
     - **Right Side:** Shows the editable form.
     - **Edit by Image:** Click any green box. The form will focus that field, and the box will turn **Red**.
     - **Edit by Form:** Update text in the form. Click "Show on Image" to see where that data came from.
     - Changes are saved automatically to the exportable list.

## Troubleshooting
- **OCR is slow:** EasyOCR runs faster on a GPU (NVIDIA CUDA). On a CPU, it might take 1-3 seconds per image.
- **"Assertion failed" errors:** Usually indicates a corrupted image file or unsupported format.
- **Installation issues:** Ensure you have `cmake` installed if `pip install` fails for some libraries, though binary wheels usually work.

## Project Structure
- `src/`: Source code.
  - `app.py`: Streamlit UI and interaction logic.
  - `ocr_engine.py`: Wrapper for EasyOCR.
  - `parser.py`: Logic for extracting structured fields from raw text.
- `images/`: Default folder for storing business card images.
- `batch_test.py`: Script for headless testing/debugging.
