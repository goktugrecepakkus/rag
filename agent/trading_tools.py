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
        # Focus MT5 - retry up to 3 times in case window is still loading
        focus_res = "No window found"
        for attempt in range(3):
            focus_res = focus_window("MetaTrader 5")
            if "Error" not in focus_res and "No window found" not in focus_res:
                break
            time.sleep(3)  # Wait and retry
        if "Error" in focus_res or "No window found" in focus_res:
            return f"Error: MT5 penceresi bulunamadi (3 deneme). Detay: {focus_res}"

        time.sleep(1)

        # Open New Order window with F9
        keyboard_press('f9')
        time.sleep(2)  # Wait for dialog to open

        # Symbol field is focused by default when New Order dialog opens.
        # Clear existing symbol and type the new one.
        keyboard_hotkey('ctrl+a')
        time.sleep(0.2)
        keyboard_type(str(symbol))
        time.sleep(1)       # Wait for autocomplete dropdown
        keyboard_press('enter')  # Confirm symbol selection
        time.sleep(0.5)

        # Navigate to Volume field and set it
        keyboard_press('tab')
        time.sleep(0.2)
        keyboard_hotkey('ctrl+a')  # Clear existing volume
        time.sleep(0.1)
        keyboard_type(str(volume))
        time.sleep(0.3)

        # Execute: Alt+S for Sell, Alt+B for Buy
        if action == 'sell':
            keyboard_hotkey('alt+s')
        else:
            keyboard_hotkey('alt+b')

        time.sleep(2)

        screenshot_path = take_screenshot(f"trade_{action}_{symbol}.png")

        return f"İşlem tamamlandı: {action.upper()} {volume} lot {symbol}. Ekran görüntüsü: {screenshot_path}. MT5'ten doğrulayın."
    except Exception as e:
        return f"İşlem hatası ({type(e).__name__}): {e}"
