import pyautogui
import random
import time

def click_fish(center):
    print(f"[+] Clicking fish at {center}")
    for i in range(40):
        pyautogui.click(center)
        time.sleep(0.08)

def click_icon(center):
    print(f"[+] Clicking icon at {center}")
    pyautogui.click(center)

