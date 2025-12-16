import streamlit as st
import pandas as pd
import os
import cv2
import numpy as np
from PIL import Image
from streamlit_image_coordinates import streamlit_image_coordinates
from streamlit_drawable_canvas import st_canvas
import base64
from io import BytesIO
import phonenumbers
from phonenumbers import NumberParseException
import re

# Monkeypatch for streamlit-drawable-canvas compatibility
import streamlit.elements.image
if not hasattr(streamlit.elements.image, "image_to_url"):
    def local_image_to_url(image, width=None, clamp=False, channels="RGB", output_format="auto", image_id=None, allow_unsafe_urls=False):
        if isinstance(image, np.ndarray):
            image = Image.fromarray(image)
        buffered = BytesIO()
        image.save(buffered, format="PNG")
        img_str = base64.b64encode(buffered.getvalue()).decode()
        return f"data:image/png;base64,{img_str}"

    streamlit.elements.image.image_to_url = local_image_to_url

from ocr_engine import OCREngine
from parser import BusinessCardParser

# Set page config
st.set_page_config(page_title="Business Card Scanner", layout="wide")

# --- Utilities ---

def load_image(path):
    if not os.path.exists(path): return None
    try:
        stream = np.fromfile(path, dtype=np.uint8)
        img = cv2.imdecode(stream, cv2.IMREAD_COLOR)
        if img is None: return None
        return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    except Exception: return None

def resize_image_for_display(image, max_width=700):
    h, w = image.shape[:2]
    if w > max_width:
        scale_factor = max_width / w
        new_w = max_width
        new_h = int(h * scale_factor)
        resized = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)
        return resized, scale_factor
    return image, 1.0

def format_phone_number(phone_str):
    if not phone_str or not phone_str.strip(): return phone_str
    cleaned = phone_str.replace(" ", "").replace("-", "").replace("(", "").replace(")", "").replace(".", "")
    try:
        if cleaned.startswith("+"): parsed = phonenumbers.parse(cleaned, None)
        else: parsed = phonenumbers.parse(cleaned, "US")
        return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.INTERNATIONAL)
    except (NumberParseException, Exception): return phone_str

def is_email(text):
    email_pattern = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    return bool(email_pattern.match(text.strip()))

def is_website(text):
    text = text.strip().lower()
    if text.startswith('www.') or text.startswith('http://') or text.startswith('https://'): return True
    tlds = ['.com', '.org', '.net', '.edu', '.gov', '.io', '.co', '.uk', '.ca', '.au']
    if any(text.endswith(tld) for tld in tlds):
        parts = text.split('.')
        if len(parts) >= 2 and len(parts[0]) > 0: return True
    return False

def flatten_data(full_results):
    flat_list = []
    for filename, data in full_results.items():
        row = {'Filename': filename}
        row['Review Status'] = data.get('Review Status', 'Pending')
        for key, val in data.items():
            if key in ['Filename', 'Review Status', 'All_Raw_Text']: continue
            if isinstance(val, list):
                values = [v['value'] for v in val if v and 'value' in v]
                row[key] = "; ".join(values)
            elif val and isinstance(val, dict) and 'value' in val:
                row[key] = val['value']
            else:
                row[key] = None
        raw_tokens = data.get('All_Raw_Text', [])
        row['Raw Data'] = " | ".join(raw_tokens)
        flat_list.append(row)
    return flat_list

def draw_annotations(image, data, active_field_info=None):
    annotated_img = image.copy()
    active_field, active_idx = active_field_info if active_field_info else (None, None)

    def draw_box(field_name, info, is_active):
        if not info or not isinstance(info, dict): return
        coords = info.get('coords')
        if coords:
            x1, y1, x2, y2 = map(int, coords)
            color = (255, 0, 0) if is_active else (0, 255, 0)
            thickness = 3 if is_active else 2
            cv2.rectangle(annotated_img, (x1, y1), (x2, y2), color, thickness)
            cv2.putText(annotated_img, field_name, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

    for field, content in data.items():
        if field in ['Filename', 'Review Status', 'All_Raw_Text']: continue
        if isinstance(content, list):
            for idx, item in enumerate(content):
                is_item_active = (field == active_field and idx == active_idx)
                draw_box(field, item, is_item_active)
        else:
            is_active = (field == active_field)
            draw_box(field, content, is_active)
    return annotated_img

def get_clicked_field(coords, data, scale_factor=1.0):
    if not coords: return None, None, None
    click_x = coords['x'] / scale_factor
    click_y = coords['y'] / scale_factor
    best_match = (None, None, None)
    min_area = float('inf')
    
    def check_box(field, idx, info):
        nonlocal min_area, best_match
        if not info or 'coords' not in info or not info['coords']: return
        x1, y1, x2, y2 = info['coords']
        if x1 <= click_x <= x2 and y1 <= click_y <= y2:
            area = (x2 - x1) * (y2 - y1)
            if area < min_area:
                min_area = area
                best_match = (field, idx, info)

    for field, content in data.items():
        if field in ['Filename', 'Review Status', 'All_Raw_Text']: continue
        if isinstance(content, list):
            for idx, item in enumerate(content):
                check_box(field, idx, item)
        else:
            check_box(field, None, content)
    return best_match

# --- Callback Functions ---

def apply_suggestion(field, idx, value, current_data, input_key):
    """Callback to update data and session state widget value immediately."""
    # Update database
    if idx is not None:
        current_data[field][idx]['value'] = value
    else:
        if field == "Website":
            # Special handle for website structure
            if isinstance(current_data.get("Website"), list):
                 if len(current_data["Website"]) > 0: current_data["Website"][0]['value'] = value
                 else: current_data["Website"] = [{'value': value, 'coords': None}]
            else:
                 current_data["Website"] = {'value': value, 'coords': None}
        else:
            if not current_data[field]:
                current_data[field] = {'value': value, 'coords': None}
            else:
                current_data[field]['value'] = value
    
    # Crucial: Update the widget's session state value directly
    # This overrides whatever text was in the box
    st.session_state[input_key] = value

def add_item(field, current_data):
    if field == "Website":
        if not isinstance(current_data.get("Website"), list):
            current_data["Website"] = [current_data.get("Website")] if current_data.get("Website") else []
        current_data["Website"].append({'value': '', 'coords': None})
    else:
        current_data[field].append({'value': '', 'coords': None})

def delete_item(field, idx, current_data):
    current_data[field].pop(idx)

# --- Main App ---

def main():
    st.title("📇 Smart Business Card Scanner")
    
    # --- Sidebar ---
    st.sidebar.header("Configuration")
    default_path = os.path.join(os.getcwd(), "images")
    folder_path = st.sidebar.text_input("Image Folder Path", value=default_path)
    
    if 'full_results' not in st.session_state: st.session_state.full_results = {} 
    if 'active_file' not in st.session_state: st.session_state.active_file = None
    if 'active_selection' not in st.session_state: st.session_state.active_selection = None
    if 'interaction_mode' not in st.session_state: st.session_state.interaction_mode = "Edit Fields"
    if 'last_saved_file' not in st.session_state: st.session_state.last_saved_file = None

    # --- Scan Button ---
    with st.container():
        if st.button("Process All Images", type="primary"):
            if not os.path.exists(folder_path):
                st.error("Invalid folder path")
            else:
                image_files = [f for f in os.listdir(folder_path) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
                if not image_files:
                    st.warning("No images found.")
                else:
                    with st.spinner("Initializing AI Engine..."):
                        ocr = OCREngine()
                        parser = BusinessCardParser()
                    
                    results_dict = {}
                    progress = st.progress(0)
                    status = st.empty()
                    for i, fname in enumerate(image_files):
                        status.text(f"Scanning {fname}...")
                        fpath = os.path.join(folder_path, fname)
                        raw_data = ocr.process_image(fpath)
                        parsed = parser.parse(raw_data)
                        parsed['All_Raw_Text'] = [item['text'] for item in raw_data]
                        parsed['Filename'] = fname
                        parsed['Review Status'] = 'Pending'
                        results_dict[fname] = parsed
                        progress.progress((i + 1) / len(image_files))
                    
                    st.session_state.full_results = results_dict
                    st.session_state.active_file = image_files[0] if image_files else None
                    status.success("Processing Complete!")

    # --- Export ---
    if st.session_state.full_results:
        flat_data = flatten_data(st.session_state.full_results)
        df = pd.DataFrame(flat_data)
        cols = ['Filename', 'Review Status', 'Name', 'Title', 'Company', 'Email', 'Phone', 'Website', 'Address', 'Raw Data']
        cols = [c for c in cols if c in df.columns]
        df = df[cols]
        with st.expander("View All Data / Export", expanded=False):
            st.dataframe(df, use_container_width=True)
            st.download_button("Download CSV", df.to_csv(index=False).encode('utf-8'), "cards_export.csv", "text/csv")

    # --- Editor ---
    if st.session_state.full_results and st.session_state.active_file:
        st.divider()
        st.subheader("🔍 Interactive Review")
        
        file_list = list(st.session_state.full_results.keys())
        if st.session_state.active_file not in file_list:
            st.session_state.active_file = file_list[0]
            
        display_list = [f"{f} ({st.session_state.full_results[f].get('Review Status', 'Pending')})" for f in file_list]
        current_idx = file_list.index(st.session_state.active_file)
        selected_display = st.selectbox("Select Card to Review", display_list, index=current_idx)
        selected_file = file_list[display_list.index(selected_display)]
        
        # File Switch Logic
        if selected_file != st.session_state.active_file:
            st.session_state.active_file = selected_file
            st.session_state.active_selection = None
            st.rerun()

        current_data = st.session_state.full_results[selected_file]
        img_path = os.path.join(folder_path, selected_file)
        original_img = load_image(img_path)
        
        if original_img is not None:
            col_img, col_form = st.columns([1.5, 1])
            
            # --- Left Column: Image ---
            with col_img:
                mode = st.radio("Interaction Mode:", ["Edit Fields", "Manual Extract"], horizontal=True)
                st.session_state.interaction_mode = mode
                resized_img, scale_factor = resize_image_for_display(original_img, max_width=700)
                
                # Prepare scaled bounding boxes
                scaled_data = {}
                for k, v in current_data.items():
                    if k in ['Filename', 'Review Status', 'All_Raw_Text']: continue
                    if isinstance(v, list):
                        scaled_list = []
                        for item in v:
                            new_item = item.copy()
                            if item.get('coords'): new_item['coords'] = [c * scale_factor for c in item['coords']]
                            scaled_list.append(new_item)
                        scaled_data[k] = scaled_list
                    elif isinstance(v, dict) and v.get('coords'):
                        new_item = v.copy()
                        new_item['coords'] = [c * scale_factor for c in v['coords']]
                        scaled_data[k] = new_item
                    else:
                        scaled_data[k] = v

                annotated_img = draw_annotations(resized_img, scaled_data, st.session_state.active_selection)
                pil_img = Image.fromarray(annotated_img)
                
                if mode == "Edit Fields":
                    st.caption("Click on a box to select/edit the field.")
                    value = streamlit_image_coordinates(pil_img, key=f"img_{selected_file}")
                    if value:
                        clicked_field, clicked_idx, _ = get_clicked_field(value, current_data, scale_factor)
                        new_selection = (clicked_field, clicked_idx) if clicked_field else None
                        if new_selection != st.session_state.active_selection:
                            st.session_state.active_selection = new_selection
                            st.rerun()
                            
                else: # Manual Extract Mode
                    st.caption("Draw a box around text to extract.")
                    canvas_result = st_canvas(
                        fill_color="rgba(255, 165, 0, 0.3)",
                        stroke_width=2, stroke_color="#FFA500",
                        background_image=pil_img,
                        update_streamlit=True,
                        height=pil_img.height, width=pil_img.width,
                        drawing_mode="rect",
                        key=f"canvas_{selected_file}",
                    )
                    
                    if canvas_result.json_data and canvas_result.json_data["objects"]:
                        obj = canvas_result.json_data["objects"][-1]
                        if obj["type"] == "rect":
                            left, top, width, height = int(obj["left"]), int(obj["top"]), int(obj["width"]), int(obj["height"])
                            orig_x1 = int(left / scale_factor)
                            orig_y1 = int(top / scale_factor)
                            orig_x2 = int((left + width) / scale_factor)
                            orig_y2 = int((top + height) / scale_factor)
                            
                            h, w = original_img.shape[:2]
                            orig_x1, orig_y1 = max(0, min(orig_x1, w)), max(0, min(orig_y1, h))
                            orig_x2, orig_y2 = max(0, min(orig_x2, w)), max(0, min(orig_y2, h))
                            
                            if orig_x2 > orig_x1 and orig_y2 > orig_y1:
                                cropped = original_img[orig_y1:orig_y2, orig_x1:orig_x2]
                                @st.cache_resource
                                def get_ocr_engine(): return OCREngine()
                                crop_results = get_ocr_engine().process_image(cropped)
                                extracted_text = " ".join([b['text'] for b in crop_results])
                                st.info(f"Extracted: **{extracted_text}**")
                                
                                suggested_field = "Email" if is_email(extracted_text) else "Website" if is_website(extracted_text) else None
                                with st.form("manual_add_form"):
                                    st.write("Add extracted text to:")
                                    opts = ["Name", "Title", "Company", "Email", "Phone", "Website", "Address"]
                                    idx = opts.index(suggested_field) if suggested_field else 0
                                    target_field = st.selectbox("Field", opts, index=idx)
                                    edited_text = st.text_input("Edit Text if needed", value=extracted_text)
                                    
                                    if st.form_submit_button("Add to Record"):
                                        new_item = {'value': edited_text, 'coords': (orig_x1, orig_y1, orig_x2, orig_y2)}
                                        if target_field in ["Email", "Phone", "Address"]:
                                            current_data[target_field].append(new_item)
                                        elif target_field == "Website":
                                            if not isinstance(current_data.get("Website"), list):
                                                current_data["Website"] = [current_data.get("Website")] if current_data.get("Website") else []
                                            current_data["Website"].append(new_item)
                                        else:
                                            current_data[target_field] = new_item
                                        st.success("Added!")
                                        st.rerun()

            # --- Right Column: Form ---
            with col_form:
                # Status & Save
                c_stat, c_btn = st.columns([2, 1])
                with c_stat:
                    curr_status = current_data.get('Review Status', 'Pending')
                    color = "green" if curr_status in ["Reviewed"] else "red"
                    st.markdown(f"Status: **:{color}[{curr_status}]**")
                with c_btn:
                    if st.button("💾 Save", type="primary"):
                        current_data['Review Status'] = 'Reviewed'
                        st.toast("Changes Saved!", icon="💾")
                        st.rerun()

                st.subheader("Edit Details")
                raw_tokens = current_data.get('All_Raw_Text', [])
                
                # Helper to update data without session state manipulation (for normal input)
                def update_data_only(field, idx, new_val):
                    if idx is not None:
                        current_data[field][idx]['value'] = new_val
                    else:
                        if field == "Website":
                             if isinstance(current_data.get("Website"), list):
                                 if len(current_data["Website"]) > 0: current_data["Website"][0]['value'] = new_val
                                 else: current_data["Website"] = [{'value': new_val, 'coords': None}]
                             else:
                                 current_data["Website"] = {'value': new_val, 'coords': None}
                        else:
                            if not current_data[field]:
                                current_data[field] = {'value': new_val, 'coords': None}
                            else:
                                current_data[field]['value'] = new_val

                # --- Single Value Fields ---
                for field in ["Name", "Title", "Company"]:
                    val_struct = current_data.get(field)
                    val_str = val_struct['value'] if val_struct else ""
                    st.markdown(f"**{field}**")
                    
                    input_key = f"input_{field}_{selected_file}"
                    
                    # Standard text input. value is tied to data.
                    new_val = st.text_input(field, value=val_str, key=input_key, label_visibility="collapsed")
                    
                    if new_val != val_str:
                        update_data_only(field, None, new_val)
                    
                    if new_val:
                        matches = [t for t in raw_tokens if new_val.lower() in t.lower() and t != new_val]
                        if matches:
                            cols = st.columns(min(len(matches), 3))
                            for i, match in enumerate(matches[:3]):
                                # Callback updates session state widget value AND data
                                cols[i].button(match, key=f"btn_{field}_{match}_{selected_file}", 
                                             on_click=apply_suggestion, args=(field, None, match, current_data, input_key))
                
                st.divider()

                # --- Website ---
                st.markdown("**Website**")
                website_data = current_data.get("Website")
                if isinstance(website_data, list):
                    website_str = website_data[0]['value'] if len(website_data) > 0 else ""
                elif isinstance(website_data, dict):
                    website_str = website_data.get('value', "")
                else:
                    website_str = ""

                input_key_web = f"input_Website_{selected_file}"
                new_website = st.text_input("Website", value=website_str, key=input_key_web, label_visibility="collapsed")

                if new_website != website_str:
                    update_data_only("Website", None, new_website)

                if new_website:
                    matches = [t for t in raw_tokens if new_website.lower() in t.lower() and t != new_website]
                    matches.sort(key=lambda x: (not is_website(x), x))
                    if matches:
                        cols = st.columns(min(len(matches), 3))
                        for i, match in enumerate(matches[:3]):
                            cols[i].button(match, key=f"btn_web_{match}_{selected_file}",
                                         on_click=apply_suggestion, args=("Website", None, match, current_data, input_key_web))

                if st.button("➕ Add Website", key=f"add_web_{selected_file}", on_click=add_item, args=("Website", current_data)):
                    pass

                st.divider()

                # --- Multi-Value Fields ---
                for field in ["Email", "Phone", "Address"]:
                    st.markdown(f"**{field}s**")
                    items = current_data.get(field, [])
                    while len(items) < 3: items.append({'value': '', 'coords': None})
                    
                    num_cols = min(len(items), 3)
                    cols = st.columns(num_cols)
                    
                    for idx in range(num_cols):
                        with cols[idx]:
                            st.caption(f"Form {idx + 1}")
                            val_str = items[idx]['value']
                            
                            if field == "Phone" and val_str: display_val = format_phone_number(val_str)
                            else: display_val = val_str

                            input_key = f"input_{field}_{idx}_{selected_file}"
                            new_val = st.text_input(f"{field} #{idx+1}", value=display_val, key=input_key, label_visibility="collapsed")

                            if field == "Phone" and new_val:
                                formatted = format_phone_number(new_val)
                                if formatted != new_val: new_val = formatted

                            if new_val != items[idx].get('value', ''):
                                update_data_only(field, idx, new_val)

                            if new_val:
                                matches = [t for t in raw_tokens if new_val.lower() in t.lower() and t != new_val]
                                if field == "Email": matches.sort(key=lambda x: (not is_email(x), x))
                                if matches:
                                    for i, match in enumerate(matches[:2]):
                                        cols[i].button(match, key=f"btn_{field}_{idx}_{match}_{selected_file}",
                                                     on_click=apply_suggestion, args=(field, idx, match, current_data, input_key))
                            
                            if idx < len(items) and items[idx].get('value'):
                                if st.button("🗑️", key=f"del_{field}_{idx}_{selected_file}", on_click=delete_item, args=(field, idx, current_data)):
                                    pass
                    
                    if st.button(f"➕ Add {field}", key=f"add_{field}_{selected_file}", on_click=add_item, args=(field, current_data)):
                        pass

        else:
            st.error("Failed to load image.")

if __name__ == "__main__":
    main()
