# Task Plan: Business Card Scanner

## Phase 1: Setup & Infrastructure
- [ ] **Task 1.1:** Initialize project structure and Python virtual environment.
- [ ] **Task 1.2:** Create `requirements.txt` with dependencies (`streamlit`, `easyocr`, `pandas`, `opencv-python-headless`).
- [ ] **Task 1.3:** Install dependencies and verify environment.

## Phase 2: Core Logic Implementation
- [ ] **Task 2.1:** Implement `ocr_engine.py`: Function to load image and run EasyOCR.
- [ ] **Task 2.2:** Create a standalone test script to run OCR on one image from the `images/` folder and print raw text.
- [ ] **Task 2.3:** Implement `parser.py`: Class with regex and heuristics to extract structured fields (Email, Phone, URL) from raw text.
- [ ] **Task 2.4:** Enhance `parser.py`: Add logic for Name and Job Title extraction.

## Phase 3: User Interface (Streamlit)
- [ ] **Task 3.1:** Create `src/app.py` basic skeleton.
- [ ] **Task 3.2:** Implement file/folder selector in UI to point to `images/`.
- [ ] **Task 3.3:** Connect OCR engine and Parser to the UI "Process" button.
- [ ] **Task 3.4:** Display results in a Dataframe table within the app.
- [ ] **Task 3.5:** Implement "Download CSV" functionality.

## Phase 4: Refinement & Documentation
- [ ] **Task 4.1:** Run batch test on all provided images.
- [ ] **Task 4.2:** Refine parsing logic based on observed failures.
- [ ] **Task 4.3:** Write `README.md` with usage instructions.
- [ ] **Task 4.4:** Final code cleanup and linting.

