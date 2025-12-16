# Product Requirement Document (PRD): Business Card Scanner

## 1. Introduction
The Business Card Scanner is a desktop-based tool designed to automate the process of digitizing business card information. It allows users to process a collection of business card images (JPG format), extracts relevant contact details, and exports the data into a structured format (CSV/Spreadsheet).

## 2. Goals
- **Automation:** Remove the need for manual data entry of business cards.
- **Efficiency:** Process multiple images in bulk.
- **Accessibility:** Provide a simple user interface for users with non-technical backgrounds.
- **Data Portability:** Ensure data can be easily imported into other tools (CRM, Excel, Contacts).

## 3. Target Audience
- Sales professionals, event attendees, or anyone with a physical collection of business cards who wants to digitize their contacts.

## 4. Features
### Core Features
1. **Image Ingestion:**
   - Load images from a local folder (specifically the existing `images` folder).
   - Support for common image formats (primarily JPG as specified).
2. **Optical Character Recognition (OCR):**
   - Automatically detect and read text from images using open-source technology.
3. **Information Extraction:**
   - Parse the raw text to identify key fields:
     - Name
     - Phone Number
     - Email Address
     - Company Name (if detectable)
     - Website (if detectable)
     - Address (if detectable)
4. **Data Export:**
   - Generate a CSV file containing the extracted data for all processed cards.
5. **User Interface:**
   - A simple web-based dashboard (running locally) to view images, trigger processing, and download results.

## 5. User Flow
1. User opens the application.
2. User selects the folder containing business card images (or it defaults to the local `images` folder).
3. User clicks "Process Images".
4. The system displays a progress bar as it reads each card.
5. The system displays a preview table of the extracted data.
6. User clicks "Download CSV" to save the results.

## 6. Non-Functional Requirements
- **Privacy:** All processing happens locally on the user's machine; no data is sent to the cloud.
- **Cost:** Use free, open-source libraries.
- **Performance:** Should process an image within a reasonable time frame (seconds per image).

