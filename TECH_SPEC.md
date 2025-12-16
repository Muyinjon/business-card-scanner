# Technical Specification: Business Card Scanner

## 1. Architecture Overview
The application will be built as a local web application using Python.
- **Frontend:** Streamlit. It provides a fast, interactive UI for data scripts.
- **Backend logic:** Python.
- **OCR Engine:** EasyOCR (or Tesseract as fallback). EasyOCR is chosen for its robust PyTorch-based recognition and ease of installation via pip compared to Tesseract binaries on Windows.
- **Data Processing:** Pandas for data structuring and export. Regex and heuristics for text parsing.

## 2. Tech Stack
- **Language:** Python 3.x
- **UI Framework:** Streamlit
- **OCR Library:** `easyocr` (supports multiple languages, good accuracy)
- **Image Processing:** `opencv-python-headless` (for loading/preprocessing), `numpy`
- **Data Handling:** `pandas`

## 3. Detailed Feature Specifications

### 3.1. Image Loading
- Use `pathlib` to scan the directory for `.jpg`, `.jpeg`, `.png` files.
- Streamlit's `st.image` will be used for display.

### 3.2. OCR Pipeline
1. **Load Image:** Read file into numpy array using OpenCV.
2. **Pre-processing:** Convert to grayscale if necessary to improve contrast.
3. **Text Detection & Recognition:**
   - Call `reader.readtext(image)` from EasyOCR.
   - Result is a list of tuples: `(bbox, text, confidence)`.
4. **Confidence Filter:** Discard detections with very low confidence (< 0.3).

### 3.3. Text Parsing (The "Brain")
Raw text from OCR is unstructured. We will use a `BusinessCardParser` class with the following logic:
- **Email:** Regex search for `[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}`.
- **Phone:** Regex search for patterns like `+1-555...`, `(555) ...`, `555-555...`.
- **Website:** Regex for `www.*` or `http.*` or ends with `.com/.org/.net` (excluding emails).
- **Name:** Heuristic:
  - Usually the largest font or at the top (EasyOCR provides bounding box height/position).
  - Look for lines that match common name patterns (2-3 words, capitalized) and are NOT companies/addresses.
  - If `spacy` is feasible, use Named Entity Recognition (NER) for `PERSON`. *Decision: Start with heuristics/Regex to keep dependencies light, add Spacy if accuracy is poor.*
- **Company:** Harder to detect. Often follows the name or is the largest text. We will assume lines containing "Inc", "LLC", "Corp", "Ltd" are companies.
- **Job Title:** Look for a keyword list (Manager, Director, CEO, Engineer, etc.).

### 3.4. Data Export
- Collect parsed dicts into a list.
- Create `pd.DataFrame`.
- Use `df.to_csv()` for export.

## 4. Database Schema
No persistent database required. Data is held in memory during the session.
Output Schema (CSV Columns):
- `Filename`
- `Name`
- `Job Title`
- `Company`
- `Email`
- `Phone`
- `Website`
- `Address`
- `Raw_Text` (for verification)

## 5. Directory Structure
```
project_root/
│
├── images/                 # Source images
├── src/
│   ├── __init__.py
│   ├── app.py              # Streamlit entry point
│   ├── ocr_engine.py       # OCR wrapper
│   └── parser.py           # Text extraction logic
├── requirements.txt
├── README.md
├── PRD.md
├── TECH_SPEC.md
└── TASK_PLAN.md
```

