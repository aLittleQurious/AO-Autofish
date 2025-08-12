# fisher/monitor.py
import os
import time
from datetime import datetime
from PIL import ImageGrab
from .detector import fast_find_icon_multiscale, find_icon, fast_find_caught_icons_multiscale
import pytesseract
import re
import cv2
import numpy as np 

class FishingMonitor:
    def __init__(
        self,
        log_file="fish_log.csv",
        icons=None,
        log_dir=None
    ):
        # Resolve paths relative to fisher/ directory
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        
        if log_dir is None:
            log_dir = os.path.join(base_dir, "logs", "catches")
        self.log_dir = os.path.abspath(log_dir)
        os.makedirs(self.log_dir, exist_ok=True)

        # If log_file is relative, put it inside log_dir
        if not os.path.isabs(log_file):
            self.log_file = os.path.join(self.log_dir, log_file)
        else:
            self.log_file = log_file

        self.icon_positions = icons
        self.TEMPLATES = {
            "fish": "fish_caught.png",
            "treasure": "treasure_caught.png"
        }
        self.dx = self.icon_positions['fishing_rod'][0] - self.icon_positions['claws'][0]

        self.scans_since_last_fish = 0
        self.total_fish_caught = 0
        self.bar_width = 20
        self.last_fish_time = time.time()

        self._init_log()

    def _init_log(self):
        if not os.path.exists(self.log_file):
            with open(self.log_file, 'w') as f:
                f.write("timestamp,event_type,fish_count,time_since_last_catch,scans_since_last,catch_type,catch_name\n")
        else:
            # Load the last known state from the log
            with open(self.log_file, 'r') as f:
                lines = f.readlines()[1:]  # Skip header
                for line in reversed(lines):
                    parts = line.strip().split(',')
                    if len(parts) >= 5 and parts[1] == 'catch':
                        try:
                            self.total_fish_caught = int(parts[2])
                        except ValueError:
                            self.total_fish_caught = 0
                        try:
                            self.last_fish_time = time.mktime(time.strptime(parts[0], "%Y-%m-%d %H:%M:%S"))
                        except Exception:
                            self.last_fish_time = time.time()
                        break

    def _write_log(self, **kwargs):
        with open(self.log_file, 'a') as f:
            line = ",".join(str(kwargs.get(k, "")) for k in [
                "timestamp", "event_type", "fish_count",
                "time_since_last_catch", "scans_since_last",
                "catch_type", "catch_name", "extracted_text"
            ])
            f.write(line + "\n")

    def scanned(self):
        self.scans_since_last_fish += 1
        self._print_progress()

    def _print_progress(self):
        filled = min(self.scans_since_last_fish, self.bar_width)
        bar = "█" * filled + "." * (self.bar_width - filled)
        print(f"\rScan #{self.scans_since_last_fish:03d} |{bar}| Fish Caught: {self.total_fish_caught}", end='')

    """def monitor_during_reel(self, duration=5):
        start_time = time.time()
        while time.time() - start_time < duration:
            for catch_type, icon_name in self.templates.items():
                pos = fast_find_icon_multiscale(icon_name)
                if pos:
                    image_path = self.capture_and_log(catch_type, pos)
                    print(f"[📸] Logged {catch_type} at {pos} → {image_path}")
                    return  # Log only one
            time.sleep(0.2)"""

    def capture_and_log(self, region=None):
        current_time = time.time()
        time_delta = current_time - self.last_fish_time
        self.last_fish_time = current_time
        self.total_fish_caught += 1

        catch_type, item_pos = fast_find_caught_icons_multiscale(icon_names=self.TEMPLATES.values(), region=region)
        catch_type=catch_type.replace(".png", "")

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        image_name = f"{catch_type}_{timestamp}.png"
        image_path = os.path.join(self.log_dir, image_name)
        extracted_text = ""

        if item_pos is not None:
            print("Screenshot")
            screenshot = ImageGrab.grab(bbox=(
                int(item_pos[0]),
                int(item_pos[1] + 0.1 * self.dx),
                int(item_pos[0] + 1 * self.dx),
                int(item_pos[1] + 1 * self.dx)
            ))

            # Save the image
            #screenshot.save(image_path)

            # Convert PIL image to OpenCV format
            cv_image = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)

            # --- Preprocessing ---

            # 1. Convert to grayscale
            gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)

            # 2. Upscale (2x)
            scale_factor = 2.0
            new_size = (int(gray.shape[1] * scale_factor), int(gray.shape[0] * scale_factor))
            upscaled = cv2.resize(gray, new_size, interpolation=cv2.INTER_LINEAR)

            # 3. Threshold (binarization)
            _, thresh = cv2.threshold(upscaled, 150, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

            # 4. Optional: Denoise
            # thresh = cv2.medianBlur(thresh, 3)

            # --- OCR ---
            custom_config = r'--oem 3 --psm 6'
            raw_text = pytesseract.image_to_string(thresh, config=custom_config)

            # --- Normalization ---
            normalized = raw_text.replace("\n", " ").replace("  ", " ").strip().lower().replace(",", "")

            # Fix fused words like "caughta" or "caughtan"
            normalized = re.sub(r"caughta(n?)", r"caught a\1", normalized)

            # Extract phrase after "caught" or "caught a[n]"
            match = re.search(r"caught(?: a[n]?)?\s+(.*?)[.!]?$", normalized)

            # Final result
            extracted_text = match.group(1).strip().title() if match else normalized.title()

        else:
            print("No Screenshot")
            image_path = None  # if no screenshot, don't return an invalid path

        # Log the catch event with image and extracted text
        self._write_log(
            timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            event_type="catch",
            fish_count=self.total_fish_caught,
            time_since_last_catch="",
            scans_since_last=self.scans_since_last_fish,
            catch_type=catch_type,
            extracted_text=extracted_text 
        )

        self.scans_since_last_fish = 0

        return image_path
