import pyautogui
import os
import cv2
import numpy as np
from typing import Optional, Tuple, List
from PIL import ImageGrab


def find_icon(icon_name: str, confidence: float = 0.75) -> Optional[Tuple[int, int]]:
    """
    Locate an icon on the screen using PyAutoGUI. Note that we use a less-optimized find_icon because we have many varying icons we need to find.
    Furthermore, initialization has less time-importance than actually detecting the fishing icon.

    Args:
        icon_name (str): The filename of the icon (e.g., 'fishing_rod.png').
        confidence (float): Confidence threshold for image matching (0 to 1). Defaults to 0.75.

    Returns:
        Optional[Tuple[int, int]]: Coordinates (x, y) of the icon's center if found, otherwise None.
    """
    icon_path = os.path.join(os.path.dirname(__file__), '..', 'icons', icon_name)
    try:
        location = pyautogui.locateOnScreen(icon_path, confidence=confidence)
        if location:
            return pyautogui.center(location)
    except pyautogui.ImageNotFoundException:
        return None
    return None

def fast_find_icon_multiscale(icon_name, confidence=0.75, region=None, scales=[0.8, 0.9, 1.0, 1.1, 1.2]):
    icon_path = os.path.join(os.path.dirname(__file__), '..', 'icons', icon_name)
    base_template = cv2.imread(icon_path)
    if base_template is None:
        raise FileNotFoundError(f"Cannot load template image at {icon_path}")

    if region:
        screenshot = np.array(ImageGrab.grab(bbox=region))
    else:
        screenshot = np.array(ImageGrab.grab())

    # Convert PIL ImageGrab to BGR np.uint8 (ensure it’s 3-channel)
    screenshot = np.array(ImageGrab.grab(bbox=region)) if region else np.array(ImageGrab.grab())

    if screenshot.shape[2] == 4:
        screenshot = cv2.cvtColor(screenshot, cv2.COLOR_RGBA2BGR)
    else:
        screenshot = cv2.cvtColor(screenshot, cv2.COLOR_RGB2BGR)


    best_match = None
    best_val = 0

    for scale in scales:
        template = cv2.resize(base_template, (0, 0), fx=scale, fy=scale)
        th, tw = template.shape[:2]

        if th > screenshot.shape[0] or tw > screenshot.shape[1]:
            continue  # Skip if template is too large for the screen

        result = cv2.matchTemplate(screenshot, template, cv2.TM_CCOEFF_NORMED)
        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)

        if max_val > best_val and max_val >= confidence:
            best_val = max_val
            best_match = (max_loc, (tw, th))

    if best_match:
        (x, y), (w, h) = best_match
        return x + w // 2, y + h // 2

    return None

def fast_find_caught_icons_multiscale(icon_names, confidence=0.70, region=None, scales=[0.5, 0.6, 0.7,0.8, 0.9, 1.0, 1.1, 1.2]):
    #Importantly does 2 things:
    #1. identify when one of the 'caught' icons is on screen (Fish/Treasure)
    #2. Identify which one (Fish/Treasure) has been caught

    screenshot = np.array(ImageGrab.grab(bbox=region)) if region else np.array(ImageGrab.grab())

    # Convert PIL RGBA/RGB to BGR (OpenCV format)
    if screenshot.shape[2] == 4:
        screenshot = cv2.cvtColor(screenshot, cv2.COLOR_RGBA2BGR)
    else:
        screenshot = cv2.cvtColor(screenshot, cv2.COLOR_RGB2BGR)

    best_icon = None
    best_val = 0
    best_pos = None

    for icon_name in icon_names:
        icon_path = os.path.join(os.path.dirname(__file__), '..', 'icons', icon_name)
        template = cv2.imread(icon_path)
        if template is None:
            raise FileNotFoundError(f"Cannot load template image at {icon_path}")

        for scale in scales:
            resized_template = cv2.resize(template, (0, 0), fx=scale, fy=scale)
            th, tw = resized_template.shape[:2]

            if th > screenshot.shape[0] or tw > screenshot.shape[1]:
                continue  # Skip if template too big

            result = cv2.matchTemplate(screenshot, resized_template, cv2.TM_CCOEFF_NORMED)
            min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)

            if max_val > best_val and max_val >= confidence:
                best_val = max_val
                best_icon = icon_name
                best_pos = (max_loc, (tw, th))

    if best_icon and best_pos:
        (x, y), (w, h) = best_pos
        return best_icon, (x + w // 2, y + h // 2)

    return None, None
