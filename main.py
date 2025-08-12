import time
import pyautogui
from fisher.detector import find_icon, fast_find_icon_multiscale
from fisher.actions import click_fish, click_icon
from fisher.monitor import FishingMonitor


FEED_INTERVAL = 1000  # seconds till we pause and feed our character
FULL_RESET_INTERVAL = 500
RESET_INTERVAL = 90     # if we haven't caught any fish after this many seconds, reset
EXCLAMATION_POINT_PNG = "exclamation_point.png" #This is the icon we are searching for

def log_icon_position(name):
    pos = find_icon(name)
    print(f"[{'+' if pos else '-'}] {'Found' if pos else 'Could not find'} '{name}' at {pos if pos else 'N/A'}")
    return pos

def find_required_icons():
    print("[*] Locating required icons...")
    icon_positions = {
        'roblox': None,
        'patrimony': None,
        'fists': None,
        'fishing_rod': None,
    }

    while not all(icon_positions.values()):
        for key in icon_positions:
            if icon_positions[key] is None:
                icon_positions[key] = log_icon_position(f"{key}.png")
        time.sleep(1)

    return icon_positions

def compute_food_and_action_positions(icon_positions):
    dx = icon_positions['fishing_rod'][0] - icon_positions['fists'][0]
    dy = icon_positions['fishing_rod'][1] - icon_positions['fists'][1]
    food = (icon_positions['fishing_rod'][0] + dx, icon_positions['fishing_rod'][1])
    action = (icon_positions['patrimony'][0], icon_positions['patrimony'][1] - 3 * dx)
    return food, action

def search_and_reel(region, scanner):
    scanner.scanned()
    pos = fast_find_icon_multiscale("exclamation_point.png")
    if pos:
        click_fish(pos)
        return True
    return False

def periodic_resource_reset(food_pos, action_pos):
    for _ in range(10):
        click_icon(food_pos)
        time.sleep(1)
        click_icon(action_pos)
        time.sleep(1)

def perform_fishing_cycle(fists, rod, food, action, last_reset_time):
    time.sleep(1)
    click_icon(fists)
    time.sleep(1)

    if time.time() - last_reset_time > RESET_INTERVAL:
        periodic_resource_reset(food, action)
        last_reset_time = time.time()

    click_icon(rod)
    time.sleep(1)
    click_icon(action)
    time.sleep(1)
    pyautogui.press('space')
    time.sleep(1)

    return last_reset_time

def restart_fishing(fists, rod, action):
    print("\n[*] Resetting fishing session...")
    time.sleep(2)
    click_icon(fists)
    time.sleep(1)

    click_icon(rod)
    time.sleep(2)
    click_icon(action)

def main_loop():
    print("[*] Auto-Fisher Started. Press Ctrl+C to stop.")
    
    last_feed_time = time.time() #keeps track of last time we fed our character
    last_reset_time = time.time() #keeps track of last time we reset our character

    icons = find_required_icons() #get initial icon positions
    #then, we can compute the extra icon positions and add them to the dict
    food_pos, action_pos = compute_food_and_action_positions(icons) 
    icons['food'] = food_pos
    icons['action'] = action_pos
    monitor = FishingMonitor(icons=icons)

    #This is the region we need to scan when looking for our icon. It is reduced from the whole screen to improve detection speed and performance.
    region = (
        icons['roblox'][0],
        icons['roblox'][1],
        icons['patrimony'][0],
        icons['patrimony'][1],
    ) 


    try:
        #Begin the bot
        while True: 
            found_catch = search_and_reel(region, monitor)

            #If we haven't caught any fish within the reset interval, reset our character
            if time.time() - last_reset_time > RESET_INTERVAL:
                restart_fishing(
                    icons['fists'], icons['fishing_rod'], action_pos
                )
                last_reset_time = time.time()
            
            #If we haven't eaten once the feed interval has passed, begin eating
            if time.time() - last_feed_time > FEED_INTERVAL:
                periodic_resource_reset(food_pos, action_pos)
                restart_fishing(
                    icons['fists'], icons['fishing_rod'], action_pos
                )
                last_feed_time = time.time()
            

            #if we did catch a fish within the scan, log the item caught
            if found_catch:

                monitor.capture_and_log()
                restart_fishing(
                    icons['fists'], icons['fishing_rod'], action_pos
                )

            time.sleep(0.025)

    except KeyboardInterrupt:
        print("\n[!] Auto-Fisher Stopped.")
        print(f"[📊] Final Stats — Fish Caught: {monitor.total_fish_caught}, Unused Scans: {monitor.scans_since_last_fish}")

if __name__ == "__main__":
    main_loop()
