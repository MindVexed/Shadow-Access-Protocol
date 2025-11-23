import pyautogui
import asyncio
import time
from datetime import datetime
from typing import List
from livekit.agents import function_tool
from langchain.tools import tool
import codecs
from pynput.keyboard import Key, Controller as KeyboardController
from pynput.mouse import Button, Controller as MouseController


# ---------------------
# SafeController Class
# ---------------------
class SafeController:
    def __init__(self):
        self.active = False
        self.activation_time = None
        self.keyboard = KeyboardController()
        self.mouse = MouseController()
        self.valid_keys = set("abcdefghijklmnopqrstuvwxyz1234567890")
        self.special_keys = {
            "enter": Key.enter, "space": Key.space, "tab": Key.tab,
            "shift": Key.shift, "ctrl": Key.ctrl, "alt": Key.alt,
            "esc": Key.esc, "backspace": Key.backspace, "delete": Key.delete,
            "up": Key.up, "down": Key.down, "left": Key.left, "right": Key.right,
            "caps_lock": Key.caps_lock, "cmd": Key.cmd, "win": Key.cmd,
            "home": Key.home, "end": Key.end,
            "page_up": Key.page_up, "page_down": Key.page_down
        }

    def resolve_key(self, key):
        return self.special_keys.get(key.lower(), key)

    def log(self, action: str):
        with open("control_log.txt", "a", encoding="utf-8") as f:
            f.write(f"{datetime.now()}: {action}\n")

    def activate(self, token=None):
        if token != "my_secret_token":
            self.log("Activation attempt failed.")
            return
        self.active = True
        self.activation_time = time.time()
        self.log("Controller auto-activated.")

    def deactivate(self):
        self.active = False
        self.log("Controller auto-deactivated.")

    def is_active(self):
        return self.active

    async def move_cursor(self, direction: str, distance: int = 100):
        if not self.is_active(): 
            return "🛑 Controller is inactive."
        x, y = self.mouse.position
        if direction == "left": self.mouse.position = (x - distance, y)
        elif direction == "right": self.mouse.position = (x + distance, y)
        elif direction == "up": self.mouse.position = (x, y - distance)
        elif direction == "down": self.mouse.position = (x, y + distance)
        await asyncio.sleep(0.2)
        self.log(f"Mouse moved {direction}")
        return f"🖱️ Moved mouse {direction}."

    async def mouse_click(self, button: str = "left"):
        if not self.is_active(): 
            return "🛑 Controller is inactive."
        try:
            if button == "left": self.mouse.click(Button.left, 1)
            elif button == "right": self.mouse.click(Button.right, 1)
            elif button == "double": 
                self.mouse.click(Button.left, 2)
            else:
                return "❌ Invalid button type."
        except Exception as e:
            return f"❌ Mouse click failed: {e}"
        await asyncio.sleep(0.2)
        self.log(f"Mouse clicked: {button}")
        return f"🖱️ {button.capitalize()} click."

    async def scroll_cursor(self, direction: str, amount: int = 10):
        if not self.is_active(): 
            return "🛑 Controller is inactive."
        try:
            if direction == "up": self.mouse.scroll(0, amount)
            elif direction == "down": self.mouse.scroll(0, -amount)
            else:
                return "❌ Invalid scroll direction."
        except Exception:
            pyautogui.scroll(amount * 100)
        await asyncio.sleep(0.2)
        self.log(f"Mouse scrolled {direction}")
        return f"🖱️ Scrolled {direction}"

    async def type_text(self, text: str):
        if not self.is_active():
            return "🛑 Controller is inactive."

        text = codecs.decode(text, "unicode_escape")

        for char in text:
            try:
                if char == "\n":
                    self.keyboard.press(Key.enter)
                    self.keyboard.release(Key.enter)
                elif char == "\t":
                    self.keyboard.press(Key.tab)
                    self.keyboard.release(Key.tab)
                elif char.isprintable():
                    self.keyboard.press(char)
                    self.keyboard.release(char)
                await asyncio.sleep(0.05)
            except Exception:
                continue

        self.log(f"Typed text: {text}")
        return f"⌨️ Typed: {text}"

    async def press_key(self, key: str):
        if not self.is_active(): 
            return "🛑 Controller is inactive."
        if key.lower() not in self.special_keys and key.lower() not in self.valid_keys:
            return f"❌ Invalid key: {key}"
        k = self.resolve_key(key)
        try:
            self.keyboard.press(k)
            self.keyboard.release(k)
        except Exception as e:
            return f"❌ Failed key: {key} — {e}"
        await asyncio.sleep(0.2)
        self.log(f"Pressed key: {key}")
        return f"⌨️ Key '{key}' pressed."

    async def press_hotkey(self, keys: List[str]):
        if not self.is_active(): 
            return "🛑 Controller is inactive."
        resolved = []
        for k in keys:
            if k.lower() not in self.special_keys and k.lower() not in self.valid_keys:
                return f"❌ Invalid key in hotkey: {k}"
            resolved.append(self.resolve_key(k))

        for k in resolved:
            self.keyboard.press(k)
        for k in reversed(resolved):
            self.keyboard.release(k)
        await asyncio.sleep(0.3)
        self.log(f"Pressed hotkey: {' + '.join(keys)}")
        return f"⌨️ Hotkey {' + '.join(keys)} pressed."

    async def control_volume(self, action: str):
        if not self.is_active(): 
            return "🛑 Controller is inactive."
        if action == "up": pyautogui.press("volumeup")
        elif action == "down": pyautogui.press("volumedown")
        elif action == "mute": pyautogui.press("volumemute")
        else: 
            return "❌ Invalid volume action."
        await asyncio.sleep(0.2)
        self.log(f"Volume control: {action}")
        return f"🔊 Volume {action}."

    async def swipe_gesture(self, direction: str):
        if not self.is_active(): 
            return "🛑 Controller is inactive."
        screen_width, screen_height = pyautogui.size()
        x, y = screen_width // 2, screen_height // 2
        try:
            if direction == "up": pyautogui.moveTo(x, y + 200); pyautogui.dragTo(x, y - 200, duration=0.5)
            elif direction == "down": pyautogui.moveTo(x, y - 200); pyautogui.dragTo(x, y + 200, duration=0.5)
            elif direction == "left": pyautogui.moveTo(x + 200, y); pyautogui.dragTo(x - 200, y, duration=0.5)
            elif direction == "right": pyautogui.moveTo(x - 200, y); pyautogui.dragTo(x + 200, y, duration=0.5)
            else:
                return "❌ Invalid swipe direction."
        except Exception:
            pass
        await asyncio.sleep(0.5)
        self.log(f"Swipe gesture: {direction}")
        return f"🖱️ Swipe {direction} done."


# ✅ Initialize
controller = SafeController()


# ------------------------------
# Helper: Temporary Activation
# ------------------------------
async def with_temporary_activation(fn, *args, **kwargs):
    print(f"🔍 TEMP ACTIVATION: {fn.__name__} | args: {args}")
    controller.activate("my_secret_token")
    result = await fn(*args, **kwargs)
    await asyncio.sleep(2)
    controller.deactivate()
    return result


# ------------------------------
# Tools (for LiveKit Agent use)
# ------------------------------

@tool
async def move_cursor_tool(direction: str, distance: int = 100):
    """Move the mouse cursor in a given direction by a certain distance."""
    return await with_temporary_activation(controller.move_cursor, direction, distance)


@tool
async def mouse_click_tool(button: str = "left"):
    """Perform a mouse click (left, right, or double)."""
    return await with_temporary_activation(controller.mouse_click, button)


@tool
async def scroll_cursor_tool(direction: str, amount: int = 10):
    """Scroll the mouse cursor up or down by a given amount."""
    return await with_temporary_activation(controller.scroll_cursor, direction, amount)


@tool
async def type_text_tool(text: str):
    """Type the specified text using the keyboard."""
    return await with_temporary_activation(controller.type_text, text)


@tool
async def press_key_tool(key: str):
    """Press a single key on the keyboard (like 'a', 'enter', 'ctrl', etc.)."""
    return await with_temporary_activation(controller.press_key, key)


@tool
async def press_hotkey_tool(keys: List[str]):
    """Press a combination of keys (like ['ctrl', 's'] or ['alt', 'tab'])."""
    return await with_temporary_activation(controller.press_hotkey, keys)


@tool
async def control_volume_tool(action: str):
    """Control the system volume (options: up, down, mute)."""
    return await with_temporary_activation(controller.control_volume, action)


@tool
async def swipe_gesture_tool(direction: str):
    """Perform a swipe gesture on the screen (up, down, left, right)."""
    return await with_temporary_activation(controller.swipe_gesture, direction)


@tool
async def go_to_desktop_tool():
    """Minimize all windows and go to desktop using Win + D shortcut."""
    return await with_temporary_activation(controller.press_hotkey, ["win", "d"])
