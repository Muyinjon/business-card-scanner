import re
import logging

logger = logging.getLogger(__name__)

class BusinessCardParser:
    def __init__(self):
        # Compile regex patterns for performance
        self.email_pattern = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')
        self.phone_pattern = re.compile(r'(\+?\d{1,3}[-.\s]?)?(\(?\d{3}\)?[-.\s]?)?\d{3}[-.\s]?\d{4}')
        # Improved URL pattern to catch www. and http but exclude emails
        self.url_pattern = re.compile(r'(https?://)?(www\.)[a-zA-Z0-9-]+\.[a-zA-Z]{2,}(/[a-zA-Z0-9._%+-]*)*')
        
        self.job_titles_keywords = [
            'Manager', 'Director', 'CEO', 'CTO', 'CFO', 'President', 'Vice President', 
            'Engineer', 'Developer', 'Consultant', 'Specialist', 'Coordinator', 
            'Administrator', 'Officer', 'Founder', 'Owner', 'Partner', 'Representative',
            'Analyst', 'Associate', 'Architect', 'Designer', 'Sales', 'Executive'
        ]
        
        self.company_keywords = [
            'Inc', 'LLC', 'Corp', 'Ltd', 'Group', 'Solutions', 'Services', 
            'Technologies', 'Systems', 'Global', 'International', 'Industries', 'Enterprises'
        ]
        
        self.ignore_list = ['email', 'website', 'tel', 'fax', 'mobile', 'phone', 'cell', 'address']

    def _get_bbox_coords(self, bbox):
        """Convert EasyOCR 4-point bbox to (min_x, min_y, max_x, max_y)"""
        xs = [p[0] for p in bbox]
        ys = [p[1] for p in bbox]
        return (min(xs), min(ys), max(xs), max(ys))

    def parse(self, extracted_data):
        """
        Parses a list of text blocks into structured data with bounding boxes.
        :param extracted_data: List of dicts [{'text': str, 'bbox': list, ...}]
        :return: Dictionary where keys are fields. 
                 Email/Phone are lists of dicts. Others are single dict or None.
        """
        # Initialize results
        # Email, Phone, Address are lists. Website is single by default (can be converted to list if user adds more)
        data = {
            "Name": None,
            "Title": None,
            "Company": None,
            "Email": [],
            "Phone": [],
            "Website": None,  # Single value by default
            "Address": []
        }
        
        # Create a working copy to mark used items
        working_items = []
        for i, item in enumerate(extracted_data):
            working_items.append({
                'original_index': i,
                'text': item['text'],
                'bbox': item['bbox'],
                'used': False
            })

        # 1. Extract Emails (Multi-value)
        for item in working_items:
            if item['used'] or not item['text']: continue
            email_match = self.email_pattern.search(item['text'])
            if email_match:
                data["Email"].append({
                    'value': email_match.group(0),
                    'coords': self._get_bbox_coords(item['bbox'])
                })
                # If the line is just the email, mark as used
                if item['text'].strip() == email_match.group(0):
                    item['used'] = True
                # Continue searching for more emails

        # 2. Extract Website (Single value - first match only)
        for item in working_items:
            if item['used'] or not item['text']: continue
            if "@" in item['text']: continue # Skip emails
            url_match = self.url_pattern.search(item['text'])
            if url_match:
                url = url_match.group(0)
                if len(url) > 5: 
                    data["Website"] = {
                        'value': url,
                        'coords': self._get_bbox_coords(item['bbox'])
                    }
                    if item['text'].strip() == url:
                        item['used'] = True
                    break  # Only take first website

        # 3. Extract Phones (Multi-value)
        for item in working_items:
            if item['used'] or not item['text']: continue
            phone_match = self.phone_pattern.search(item['text'])
            if phone_match:
                p = phone_match.group(0)
                digit_count = sum(c.isdigit() for c in p)
                if digit_count >= 7:
                    data["Phone"].append({
                        'value': p,
                        'coords': self._get_bbox_coords(item['bbox'])
                    })
                    item['used'] = True
                    # Continue searching for more phones

        # 4. Job Title
        for item in working_items:
            if item['used'] or not item['text']: continue
            for keyword in self.job_titles_keywords:
                if re.search(r'\b' + re.escape(keyword) + r'\b', item['text'], re.IGNORECASE):
                    data["Title"] = {
                        'value': item['text'].strip(),
                        'coords': self._get_bbox_coords(item['bbox'])
                    }
                    item['used'] = True
                    break
            if data["Title"]: break

        # 5. Company
        for item in working_items:
            if item['used'] or not item['text']: continue
            for keyword in self.company_keywords:
                if re.search(r'\b' + re.escape(keyword) + r'\b', item['text'], re.IGNORECASE):
                    data["Company"] = {
                        'value': item['text'].strip(),
                        'coords': self._get_bbox_coords(item['bbox'])
                    }
                    item['used'] = True
                    break
            if data["Company"]: break

        # 6. Name (Heuristic)
        for item in working_items:
            if item['used']: continue
            text = item['text'].strip()
            if text and len(text) > 2:
                if any(char.isdigit() for char in text): continue
                if len(text.split()) > 4: continue
                
                if any(ignored in text.lower() for ignored in self.ignore_list):
                    continue

                data["Name"] = {
                    'value': text,
                    'coords': self._get_bbox_coords(item['bbox'])
                }
                item['used'] = True
                break
        
        return data
