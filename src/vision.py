import cv2
import numpy as np
import easyocr
import re

class VisionSystem:
    def __init__(self, debug=False):
        self.reader = easyocr.Reader(['en'], gpu=False) # GPU false to be safe on generic environment
        self.debug = debug
        self.debug_dir = 'debug_crops'
        if self.debug:
            import os
            os.makedirs(self.debug_dir, exist_ok=True)

    def load_image(self, image_path):
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Could not load image at {image_path}")
        return img

    def crop_relative(self, img, rel_x, rel_y, rel_w, rel_h):
        h, w = img.shape[:2]
        x = int(rel_x * w)
        y = int(rel_y * h)
        cw = int(rel_w * w)
        ch = int(rel_h * h)
        return img[y:y+ch, x:x+cw]

    def extract_features(self, img):
        # 1. Crack the Stat Type first (Question Text)
        text_crop = self.crop_relative(img, 0.05, 0.55, 0.90, 0.15)
        
        if self.debug:
            cv2.imwrite(f"{self.debug_dir}/text_crop.jpg", text_crop)
            
        text_res = self.reader.readtext(text_crop, detail=0)
        full_text = " ".join(text_res).upper()
        stat_type = self._find_stat_type(full_text)
        
        # 2. Crack the Value
        current_value = None
        
        if stat_type == 'RATING' or stat_type is None:
            # Standard OVR (Orange Box)
            val_crop = self.crop_relative(img, 0.10, 0.25, 0.30, 0.15)
            current_value = self._ocr_value(val_crop, "ovr")
        else:
            # Specific Stat (PAC, SHO, etc.) - Located on card body
            stats_crop = self.crop_relative(img, 0.10, 0.35, 0.40, 0.25)
            if self.debug:
                cv2.imwrite(f"{self.debug_dir}/stats_crop.jpg", stats_crop)
            
            # OCR with detailed output for coordinates
            stat_res = self.reader.readtext(stats_crop, detail=1)
            # print(f"DEBUG: Stats OCR (Raw): {[[t, b] for b, t, c in stat_res]}")
            
            current_value = self._find_stat_value_with_coords(stat_res, stat_type)
            
            # Fallback
            if current_value is None:
                print(f"Warning: Could not find '{stat_type}'. Checking OVR as fallback.")
                val_crop = self.crop_relative(img, 0.10, 0.25, 0.30, 0.15)
                current_value = self._ocr_value(val_crop, "ovr_fallback")

        # 3. Crack the Position Hint
        pos_crop_wide = self.crop_relative(img, 0.80, 0.30, 0.18, 0.25)
        if self.debug:
            cv2.imwrite(f"{self.debug_dir}/pos_crop_wide.jpg", pos_crop_wide)
            
        pos_res = self.reader.readtext(pos_crop_wide, detail=0)
        next_position = self._find_position(pos_res)
        
        return {
            "current_value": current_value,
            "next_position": next_position,
            "stat_type": stat_type,
            "debug_text": full_text
        }

    def _ocr_value(self, crop, debug_name):
        val_gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
        _, val_thresh = cv2.threshold(val_gray, 150, 255, cv2.THRESH_BINARY)
        val_inv = cv2.bitwise_not(val_thresh)
        
        variants = [("inv", val_inv), ("gray", val_gray), ("raw", crop)]
        
        if self.debug:
            for name, v in variants:
                cv2.imwrite(f"{self.debug_dir}/{debug_name}_{name}.jpg", v)

        for name, v_img in variants:
            res = self.reader.readtext(v_img, detail=0)
            for r in res:
                 digits = "".join(filter(str.isdigit, r))
                 if digits and len(digits) >= 1:
                     return int(digits)
        return None

    def _find_position(self, text_list):
        valid_positions = {'GK', 'RB', 'LB', 'RWB', 'LWB', 'CB', 'CDM', 'CM', 'CAM', 'RM', 'LM', 'RW', 'LW', 'CF', 'ST'}
        for t in text_list:
            clean = t.upper().replace('0', 'O').strip()
            if clean in valid_positions:
                return clean
        return None

    def _find_stat_type(self, text):
        stats = ['RATING', 'PAC', 'SHO', 'PAS', 'DRI', 'DEF', 'PHY']
        for s in stats:
            if s in text:
                return s
        return None

    def _find_stat_value_with_coords(self, results, target_stat):
        # results structure: [ (bbox, text, prob), ... ]
        # bbox = [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
        
        target_box = None
        # 1. Find the target stat label
        for bbox, text, conf in results:
            clean = text.upper().strip()
            if target_stat in clean:
                target_box = bbox
                break
        
        if not target_box:
            return None
            
        # 2. Find a number that is "aligned" with this box
        # Layout: Label is usually ABOVE value.
        # "SHO" (y~400) -> "46" (y~450)
        
        t_y1 = min(p[1] for p in target_box)
        t_y2 = max(p[1] for p in target_box)
        t_x1 = min(p[0] for p in target_box)
        t_x2 = max(p[0] for p in target_box)
        
        t_center_x = (t_x1 + t_x2) / 2
        t_center_y = (t_y1 + t_y2) / 2
        
        best_val = None
        min_dist_y = float('inf')
        
        for bbox, text, conf in results:
            # Skip non-digits
            digits = "".join(filter(str.isdigit, text))
            if not digits:
                continue
            
            val = int(digits)
            # if val > 99: continue # Maybe, or maybe 100+ stats exist? Unlikely < 99, but okay.
            
            x1 = min(p[0] for p in bbox)
            x2 = max(p[0] for p in bbox)
            y1 = min(p[1] for p in bbox)
            y2 = max(p[1] for p in bbox)
            
            center_x = (x1 + x2) / 2
            center_y = (y1 + y2) / 2
            
            # Check X alignment (should be close)
            # Allow some wiggle room, say 30px
            if abs(center_x - t_center_x) < 40:
                # Check Y alignment (must be BELOW)
                # And reasonably close (e.g. within 100px)
                if center_y > t_center_y and (center_y - t_center_y) < 150:
                    dist = center_y - t_center_y
                    if dist < min_dist_y:
                        min_dist_y = dist
                        best_val = val
        
        return best_val
