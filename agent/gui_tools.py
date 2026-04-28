"""
GUI Automation Tools for Windows AI Agent.
Handles mouse, keyboard, and window management.
"""
import os
import time
import base64
import json
import logging
import pyautogui
import pygetwindow as gw
import pyperclip
from PIL import ImageGrab
from config import GUI_FAILSAFE, DESKTOP_PATH

# Configure PyAutoGUI
pyautogui.FAILSAFE = GUI_FAILSAFE
pyautogui.PAUSE = 0.5  # Add a small delay between actions

def _resolve_path(file_path: str) -> str:
    if not os.path.dirname(file_path):
        return os.path.join(DESKTOP_PATH, file_path)
    return file_path

# ─── Mouse Tools ──────────────────────────────────────────────

def mouse_click(x: int, y: int, button: str = "left", clicks: int = 1) -> str:
    """Click the mouse at the specified coordinates."""
    try:
        pyautogui.click(x=x, y=y, button=button, clicks=clicks)
        return f"Mouse clicked at ({x}, {y}) with '{button}' button ({clicks} times)."
    except Exception as e:
        return f"Error clicking mouse: {e}"

def mouse_move(x: int, y: int, duration: float = 0.5) -> str:
    """Move the mouse to the specified coordinates."""
    try:
        pyautogui.moveTo(x, y, duration=duration)
        return f"Mouse moved to ({x}, {y})."
    except Exception as e:
        return f"Error moving mouse: {e}"

def mouse_drag(x: int, y: int, duration: float = 0.5) -> str:
    """Drag the mouse to the specified coordinates (holding left click)."""
    try:
        pyautogui.dragTo(x, y, duration=duration)
        return f"Mouse dragged to ({x}, {y})."
    except Exception as e:
        return f"Error dragging mouse: {e}"

def mouse_scroll(clicks: int) -> str:
    """Scroll the mouse wheel. Positive for up, negative for down."""
    try:
        pyautogui.scroll(clicks)
        return f"Mouse scrolled by {clicks} clicks."
    except Exception as e:
        return f"Error scrolling: {e}"

def get_mouse_position() -> str:
    """Get the current mouse coordinates."""
    try:
        x, y = pyautogui.position()
        return json.dumps({"x": x, "y": y})
    except Exception as e:
        return f"Error getting mouse position: {e}"

# ─── Keyboard Tools ────────────────────────────────────────────

def keyboard_type(text: str, interval: float = 0.05) -> str:
    """Type text like a human."""
    try:
        pyautogui.write(text, interval=interval)
        return f"Typed text: '{text}'"
    except Exception as e:
        return f"Error typing text: {e}"

def keyboard_hotkey(keys: str) -> str:
    """Press a combination of keys (e.g., 'ctrl+c', 'alt+tab')."""
    try:
        key_list = [k.strip() for k in keys.split('+')]
        pyautogui.hotkey(*key_list)
        return f"Pressed hotkey: {keys}"
    except Exception as e:
        return f"Error pressing hotkey: {e}"

def keyboard_press(key: str) -> str:
    """Press a single key (e.g., 'enter', 'esc', 'tab')."""
    try:
        pyautogui.press(key)
        return f"Pressed key: '{key}'"
    except Exception as e:
        return f"Error pressing key: {e}"

# ─── Clipboard Tools ───────────────────────────────────────────

def clipboard_copy(text: str) -> str:
    """Copy text to clipboard."""
    try:
        pyperclip.copy(text)
        return "Text copied to clipboard."
    except Exception as e:
        return f"Error copying to clipboard: {e}"

def clipboard_paste() -> str:
    """Get text from clipboard."""
    try:
        text = pyperclip.paste()
        return text[:1000] # Truncate to avoid huge inputs
    except Exception as e:
        return f"Error reading clipboard: {e}"

# ─── Window & Screen Tools ─────────────────────────────────────

def find_window(title: str) -> str:
    """Find windows matching the title. Returns titles and coordinates."""
    try:
        windows = gw.getWindowsWithTitle(title)
        if not windows:
            return f"No windows found matching '{title}'"
        
        result = []
        for w in windows:
            result.append({
                "title": w.title,
                "left": w.left, "top": w.top,
                "width": w.width, "height": w.height,
                "isActive": w.isActive,
                "isMinimized": w.isMinimized
            })
        return json.dumps(result)
    except Exception as e:
        return f"Error finding window: {e}"

def focus_window(title: str) -> str:
    """Bring the window with the given title to the foreground."""
    try:
        windows = gw.getWindowsWithTitle(title)
        if not windows:
            return f"No window found matching '{title}'"
        
        w = windows[0]
        if w.isMinimized:
            w.restore()
        w.activate()
        return f"Window '{w.title}' is now focused."
    except Exception as e:
        return f"Error focusing window: {e}"

def take_screenshot(save_path: str = "screenshot.png") -> str:
    """Take a screenshot of the entire screen and save it."""
    try:
        save_path = _resolve_path(save_path)
        img = ImageGrab.grab()
        img.save(save_path)
        return f"Screenshot saved to {save_path}"
    except Exception as e:
        return f"Error taking screenshot: {e}"

def get_screen_size() -> str:
    """Get the screen resolution."""
    try:
        width, height = pyautogui.size()
        return json.dumps({"width": width, "height": height})
    except Exception as e:
        return f"Error getting screen size: {e}"
