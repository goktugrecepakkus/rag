"""
Trading Tools for MetaTrader 5 Demo.
Uses GUI automation to execute trades.
Requires MetaTrader 5 to be open and focused.
"""
import time
import json
from agent.gui_tools import keyboard_press, keyboard_hotkey, keyboard_type, mouse_click, focus_window, take_screenshot

def execute_trade_gui(symbol: str, action: str, volume: str) -> str:
    """
    Executes a trade in MetaTrader 5 using GUI automation.
    Assumes MT5 is running. Uses the F9 hotkey to open the 'New Order' window.
    action must be 'buy' or 'sell'.
    """
    action = action.lower()
    if action not in ['buy', 'sell']:
        return "Error: Action must be 'buy' or 'sell'."

    try:
        # Focus MT5 (the window title might be long, we try to match "MetaTrader 5")
        focus_res = focus_window("MetaTrader 5")
        if "Error" in focus_res or "No window found" in focus_res:
             return f"Warning: MT5 might not be focused. Proceeding anyway... ({focus_res})"
        
        time.sleep(1) # Wait for focus

        # Open New Order window
        keyboard_press('f9')
        time.sleep(1.5) # Wait for window to open

        # Type symbol (assumes Symbol field is focused by default in some MT5 setups, 
        # or we might need to navigate. Usually, we can just type if we select it, 
        # but MT5 New Order dialog focuses 'Symbol' drop down first).
        # We will press Tab to go to Volume, type volume.
        # This is a basic macro.
        keyboard_press('tab') # Move from Symbol to Type (sometimes)
        time.sleep(0.2)
        keyboard_press('tab') # Move to Volume
        time.sleep(0.2)
        keyboard_type(str(volume))
        time.sleep(0.5)

        # We cannot easily click 'Buy' or 'Sell' without exact coordinates or many tabs.
        # MT5 hotkeys in New Order window:
        # Alt+S for Sell, Alt+B for Buy
        if action == 'sell':
            keyboard_hotkey('alt+s')
        else:
            keyboard_hotkey('alt+b')
        
        time.sleep(2) # Wait for execution

        # Take a screenshot for proof/audit
        screenshot_path = take_screenshot(f"trade_{action}_{symbol}.png")
        
        return f"Trade execution macro completed for {action.upper()} {volume} of {symbol}. Screenshot: {screenshot_path}. Please verify in MT5."
    except Exception as e:
        return f"Error executing trade macro: {e}"
