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
import subprocess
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

# ─── LLM UI Tools ──────────────────────────────────────────────

# Window title patterns to search for each target app
_WINDOW_PATTERNS = {
    "ChatGPT": ["ChatGPT", "chatgpt", "chat.openai", "OpenAI"],
    "Antigravity": ["Antigravity", "antigravity"],
    "Chrome": ["Chrome", "Google Chrome"],
    "Edge": ["Edge", "Microsoft Edge"],
    "Firefox": ["Firefox", "Mozilla Firefox"],
}

def _smart_find_window(target: str) -> object | None:
    """Try multiple title patterns to find a window. Returns the window object or None."""
    # First try exact target
    windows = gw.getWindowsWithTitle(target)
    if windows:
        return windows[0]
    
    # Try known patterns
    patterns = _WINDOW_PATTERNS.get(target, [target])
    for pattern in patterns:
        windows = gw.getWindowsWithTitle(pattern)
        if windows:
            return windows[0]
    
    # If looking for ChatGPT, also try browser windows that might have ChatGPT open
    if target.lower() in ("chatgpt", "chat"):
        for browser in ["Chrome", "Edge", "Firefox"]:
            windows = gw.getWindowsWithTitle(browser)
            for w in windows:
                if "chatgpt" in w.title.lower() or "chat.openai" in w.title.lower():
                    return w
    
    return None

def _smart_focus_window(target: str) -> str:
    """Focus a window using smart pattern matching. Returns status message."""
    # Try the target and its fallbacks
    targets_to_try = [target]
    if target.lower() in ("chatgpt", "chat"):
        targets_to_try.extend(["Antigravity", "Chrome", "Edge"])
    elif target.lower() == "antigravity":
        targets_to_try.extend(["ChatGPT", "Chrome", "Edge"])
    
    for t in targets_to_try:
        w = _smart_find_window(t)
        if w:
            try:
                if w.isMinimized:
                    w.restore()
                w.activate()
                return f"BASARILI: '{w.title}' penceresi odaklandı."
            except Exception as e:
                return f"Pencere bulundu ({w.title}) ama odaklanamadı: {e}"
    
    # List all open windows to help debug
    all_windows = [w.title for w in gw.getAllWindows() if w.title.strip()]
    top_windows = all_windows[:15]
    return f"HATA: '{target}' penceresi bulunamadı. Açık pencereler: {top_windows}"


def copy_image_to_clipboard(image_path: str) -> str:
    """Copy an image file to the Windows clipboard so it can be pasted into any app."""
    try:
        abs_path = os.path.abspath(image_path)
        if not os.path.exists(abs_path):
            abs_path = _resolve_path(image_path)
        if not os.path.exists(abs_path):
            return f"HATA: Görsel bulunamadı: {abs_path}"
        
        # Use PowerShell to copy image to clipboard
        ps_script = f"""
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Windows.Forms
$img = [System.Drawing.Image]::FromFile('{abs_path}')
[System.Windows.Forms.Clipboard]::SetImage($img)
$img.Dispose()
"""
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_script],
            capture_output=True, text=True, timeout=10
        )
        if result.returncode != 0:
            return f"HATA: Clipboard kopyalama başarısız: {result.stderr}"
        return f"BASARILI: Görsel panoya kopyalandı ({abs_path})"
    except Exception as e:
        return f"HATA: Görsel kopyalanamadı: {e}"


def ask_chatgpt_ui(prompt: str, target_window: str = "ChatGPT") -> str:
    """Send a text prompt to ChatGPT/Antigravity through the visible UI.
    Handles window finding, focusing, input field clicking, pasting, and sending automatically.
    Do NOT pass x/y coordinates — this tool finds the input field itself.
    """
    try:
        # Step 1: Find and focus the target window
        focus_res = _smart_focus_window(target_window)
        if "HATA" in focus_res:
            return focus_res
        
        time.sleep(1.0)  # Wait for window to fully come to foreground
        
        # Step 2: Click into the input area
        # Most chat apps have input at the bottom-center of the window
        w = _smart_find_window(target_window)
        if w:
            # Calculate bottom-center of the window (chat input is typically there)
            input_x = w.left + (w.width // 2)
            input_y = w.top + w.height - 80  # ~80px from bottom
            pyautogui.click(input_x, input_y)
            time.sleep(0.3)
        
        # Step 3: Clear any existing text, paste the prompt, and send
        keyboard_hotkey("ctrl+a")  # Select all existing text in input
        time.sleep(0.1)
        
        pyperclip.copy(prompt)
        time.sleep(0.2)
        keyboard_hotkey("ctrl+v")
        time.sleep(0.5)
        keyboard_press("enter")
        
        return f"BASARILI: '{prompt[:50]}...' mesajı {target_window} penceresine gönderildi."
    except Exception as e:
        return f"HATA: Mesaj gönderilemedi: {e}"


def send_screenshot_to_chatgpt(prompt: str = "", target_window: str = "ChatGPT") -> str:
    """Take a screenshot of the CURRENT screen, then switch to ChatGPT/Antigravity,
    paste the screenshot image, add an optional text prompt, and send it.
    The screenshot is taken BEFORE switching windows so it captures the original screen.
    """
    try:
        # Step 1: Take screenshot BEFORE switching windows
        screenshot_path = _resolve_path("temp_ui_screenshot.png")
        img = ImageGrab.grab()
        img.save(screenshot_path)
        logging.info(f"Screenshot saved: {screenshot_path}")
        
        # Step 2: Copy image to clipboard
        copy_res = copy_image_to_clipboard(screenshot_path)
        if "HATA" in copy_res:
            return copy_res
        
        # Step 3: Find and focus the target window
        focus_res = _smart_focus_window(target_window)
        if "HATA" in focus_res:
            return focus_res
        
        time.sleep(1.0)
        
        # Step 4: Click the input area
        w = _smart_find_window(target_window)
        if w:
            input_x = w.left + (w.width // 2)
            input_y = w.top + w.height - 80
            pyautogui.click(input_x, input_y)
            time.sleep(0.3)
        
        # Step 5: Paste the screenshot image
        keyboard_hotkey("ctrl+v")
        time.sleep(2.0)  # Wait for image upload/attachment to process
        
        # Step 6: If there's a text prompt, type it after the image
        if prompt:
            pyperclip.copy(prompt)
            time.sleep(0.2)
            keyboard_hotkey("ctrl+v")
            time.sleep(0.5)
        
        # Step 7: Send
        keyboard_press("enter")
        
        return f"BASARILI: Ekran görüntüsü ve prompt '{target_window}' penceresine gönderildi."
    except Exception as e:
        return f"HATA: Screenshot gönderilemedi: {e}"


def list_open_windows() -> str:
    """List all currently visible/open windows with their titles. Useful for finding the correct window name."""
    try:
        windows = gw.getAllWindows()
        visible = []
        for w in windows:
            if w.title.strip() and w.width > 100 and w.height > 100:
                visible.append({
                    "title": w.title,
                    "left": w.left, "top": w.top,
                    "width": w.width, "height": w.height,
                    "active": w.isActive,
                })
        return json.dumps(visible[:20], ensure_ascii=False)
    except Exception as e:
        return f"HATA: Pencere listesi alınamadı: {e}"


