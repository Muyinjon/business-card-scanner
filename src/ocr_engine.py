import easyocr
import numpy as np
import cv2
import logging
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class OCREngine:
    def __init__(self, languages=['en']):
        """
        Initialize the OCR engine.
        :param languages: List of language codes to support. Default is English ('en').
        """
        logger.info(f"Initializing EasyOCR with languages: {languages}")
        # gpu=True will use CUDA if available, otherwise CPU
        self.reader = easyocr.Reader(languages, gpu=True)

    def process_image(self, image_path_or_array):
        """
        Reads text from an image path or numpy array.
        :param image_path_or_array: File path (str) or image data (numpy array).
        :return: List of dictionaries [{'text': str, 'bbox': list, 'prob': float}]
        """
        try:
            logger.info(f"Processing image...")
            image = None
            
            # 1. Load Image Robustly
            if isinstance(image_path_or_array, str):
                if not os.path.exists(image_path_or_array):
                    logger.error(f"File not found: {image_path_or_array}")
                    return []
                
                try:
                    # Read file as byte stream
                    stream = np.fromfile(image_path_or_array, dtype=np.uint8)
                    image = cv2.imdecode(stream, cv2.IMREAD_COLOR)
                    if image is None:
                        logger.error(f"Failed to decode image: {image_path_or_array}")
                        return []
                except Exception as e:
                    logger.error(f"Error loading image file: {e}")
                    return []
            elif isinstance(image_path_or_array, np.ndarray):
                image = image_path_or_array
            else:
                logger.error("Unsupported input type for image.")
                return []

            # 2. Run OCR
            results = self.reader.readtext(image)
            
            # 3. Extract Text and Bounding Boxes
            extracted_data = []
            for (bbox, text, prob) in results:
                if prob > 0.3: # Confidence threshold
                    # bbox is a list of 4 points [[x,y], [x,y], [x,y], [x,y]]
                    # Convert numpy ints/floats to native python types for JSON serialization later if needed
                    safe_bbox = [[int(p[0]), int(p[1])] for p in bbox]
                    extracted_data.append({
                        'text': text,
                        'bbox': safe_bbox,
                        'prob': float(prob)
                    })
            
            logger.info(f"Extracted {len(extracted_data)} text blocks.")
            return extracted_data

        except Exception as e:
            logger.error(f"Critical error processing image: {e}")
            return []
