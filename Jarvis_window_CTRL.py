from multiprocessing import process
import os
import subprocess
import logging
import sys
import asyncio
import time  
import pyautogui


try:
    import win32gui
    import win32con
except ImportError:
    win32gui = None
    win32con = None

try:
    import pygetwindow as gw
except ImportError:
    gw = None

try:
    import pyautogui
except ImportError:
    pyautogui = None

from langchain.tools import tool

# Setup encoding and logger
sys.stdout.reconfigure(encoding='utf-8')
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# -------------------------
# App Command Map
# -------------------------
APP_MAPPINGS = {
    "notepad": "notepad",
    "calculator": "calc",
    "chrome": "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
    "vlc": "C:\\Program Files\\VideoLAN\\VLC\\vlc.exe",
    "command prompt": "cmd",
    "control panel": "control",
    "settings": "start ms-settings:",
    "paint": "mspaint",
    "vs code": "C:\\Users\\VAIO\\AppData\\Local\\Programs\\Microsoft VS Code\\Code.exe",
    "microsoft edge": "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe"
}

# -------------------------
# Focus Utility
# -------------------------
async def focus_window(title_keyword: str) -> bool:
    """Focus a window containing the keyword."""
    if not gw:
        logger.warning("⚠ pygetwindow not installed.")
        return False

    await asyncio.sleep(1.5)  # Give time for window to appear
    title_keyword = title_keyword.lower().strip()

    for window in gw.getAllWindows():
        if title_keyword in window.title.lower():
            if window.isMinimized:
                window.restore()
            window.activate()
            return True
    return False

# -------------------------
# File & Folder Indexing
# -------------------------
async def index_items(base_dirs):
    item_index = []
    for base_dir in base_dirs:
        for root, dirs, files in os.walk(base_dir):
            for d in dirs:
                item_index.append({"name": d, "path": os.path.join(root, d), "type": "folder"})
            for f in files:
                item_index.append({"name": f, "path": os.path.join(root, f), "type": "file"})
    logger.info(f"✅ Indexed {len(item_index)} items.")
    return item_index

async def search_item(query, index, item_type):
    from fuzzywuzzy import process
    filtered = [item for item in index if item["type"] == item_type]
    choices = [item["name"] for item in filtered]
    if not choices:
        return None
    best_match, score = process.extractOne(query, choices)
    logger.info(f"🔍 Matched '{query}' to '{best_match}' with score {score}")
    if score > 70:
        for item in filtered:
            if item["name"] == best_match:
                return item
    return None

# -------------------------
# File/Folder Operations
# -------------------------
async def open_folder(path):
    try:
        os.startfile(path) if os.name == 'nt' else subprocess.call(['xdg-open', path])
        await focus_window(os.path.basename(path))
    except Exception as e:
        logger.error(f"❌ फ़ाइल open करने में error आया: {e}")

async def play_file(path):
    try:
        os.startfile(path) if os.name == 'nt' else subprocess.call(['xdg-open', path])
        await focus_window(os.path.basename(path))
    except Exception as e:
        logger.error(f"❌ फ़ाइल open करने में error आया: {e}")

async def create_folder(path):
    try:
        os.makedirs(path, exist_ok=True)
        return f"✅ Folder create हो गया: {path}"
    except Exception as e:
        return f"❌ फ़ाइल create करने में error आया: {e}"

async def rename_item(old_path, new_path):
    try:
        os.rename(old_path, new_path)
        return f"✅ नाम बदलकर {new_path} कर दिया गया।"
    except Exception as e:
        return f"❌ नाम बदलना fail हो गया: {e}"

async def delete_item(path):
    try:
        if os.path.isdir(path):
            os.rmdir(path)
        else:
            os.remove(path)
        return f"🗑️ Deleted: {path}"
    except Exception as e:
        return f"❌ Delete नहीं हुआ: {e}"

# -------------------------
# Desktop Controls
# -------------------------
@tool
async def show_desktop() -> str:
    """Minimize all windows and show desktop."""
    try:
        pyautogui.hotkey('winleft', 'd')
        return "🖥️ Desktop दिखा दिया गया।"
    except Exception as e:
        return f"❌ Desktop दिखाने में error आया: {e}"

@tool
async def shutdown_pc() -> str:
    """Shut down the system."""
    try:
        os.system("shutdown /s /t 5")
        return "🛑 System shutdown 5 seconds में होगा।"
    except Exception as e:
        return f"❌ Shutdown command fail: {e}"

@tool
async def restart_pc() -> str:
    """Restart the system."""
    try:
        os.system("shutdown /r /t 5")
        return "🔄 System 5 seconds में restart होगा।"
    except Exception as e:
        return f"❌ Restart fail: {e}"

@tool
async def sleep_pc() -> str:
    """Put the system to sleep."""
    try:
        os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")
        return "😴 System को sleep mode में डाल दिया गया।"
    except Exception as e:
        return f"❌ Sleep command fail: {e}"

@tool
async def lock_pc() -> str:
    """Lock the system."""
    try:
        import ctypes
        ctypes.windll.user32.LockWorkStation()
        return "🔒 System lock कर दिया गया।"
    except Exception as e:
        return f"❌ Lock fail: {e}"

@tool
async def volume_control(action: str) -> str:
    """Increase, decrease, mute system volume, and adjust brightness without SBC."""
    try:
        import pyautogui
        import subprocess

        # ------- VOLUME CONTROL -------
        if "volume up" in action or action == "up":
            pyautogui.press("volumeup")
            return "🔊 Volume बढ़ा दिया गया।"

        elif "volume down" in action or action == "down":
            pyautogui.press("volumedown")
            return "🔉 Volume कम कर दिया गया।"

        elif "mute" in action or "volume mute" in action:
            pyautogui.press("volumemute")
            return "🔇 Volume mute कर दिया गया।"

        # ------- BRIGHTNESS CONTROL -------
        # Brightness Up ( +10% )
        elif "brightness up" in action:
            subprocess.run(
                'powershell.exe "(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1, ((Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightness).CurrentBrightness + 10))"',
                shell=True
            )
            return "🌞 Brightness बढ़ा दिया गया।"

        # Brightness Down ( -10% )
        elif "brightness down" in action:
            subprocess.run(
                'powershell.exe "(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1, ((Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightness).CurrentBrightness - 10))"',
                shell=True
            )
            return "🌙 Brightness कम कर दिया गया।"

        # Brightness Set Command (e.g. brightness set 70)
        elif "brightness set" in action:
            try:
                level = int(action.split()[-1])
                subprocess.run(
                    f'powershell.exe "(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1, {level})"',
                    shell=True
                )
                return f"💡 Brightness अब {level}% कर दिया गया।"
            except:
                return "⚠️ Brightness set करने के लिए नंबर देना पड़ेगा। (0–100)"

        else:
            return "⚙️ Options: volume up/down/mute, brightness up/down/set <0-100>"

    except Exception as e:
        return f"❌ Control fail: {e}"


# -------------------------
# App Control
# -------------------------
async def open_with_win_search(app_name):
    """Opens an app using Windows Search."""
    if not pyautogui:
        return "❌ pyautogui not installed."
    try:
        pyautogui.press('win')
        time.sleep(0.6)
        pyautogui.typewrite(app_name)
        time.sleep(0.7)
        pyautogui.press('enter')
        return f"🔍 Opening {app_name} via Start Menu..."
    except Exception as e:
        return f"❌ Start Menu open करने में error: {e}"

@tool
async def open_app(app_title: str) -> str:
    """Launch desktop apps like Chrome, Notepad, Edge, VS Code, etc."""
    app_title = app_title.lower().strip()
    app_command = APP_MAPPINGS.get(app_title, app_title)

    try:
        result = await open_with_win_search(app_title)
        logger.info(result)
        await asyncio.sleep(2)

        focused = await focus_window(app_title)
        if focused:
            return f"🚀 {app_title} launch हुआ और focus में है।"
        else:
            return f"🚀 {app_title} launch किया गया (search method), focus नहीं हुआ।"

    except Exception:
        try:
            subprocess.Popen(f'start "" "{app_command}"', shell=True)
            return f"🚀 {app_title} Launch किया गया (fallback method)."
        except Exception as e2:
            return f"❌ {app_title} Launch नहीं हो पाया: {e2}"

@tool
async def close_app(window_title: str) -> str:
    """Closes an application window by its title."""
    if not win32gui:
        return "❌ win32gui not installed."

    def enumHandler(hwnd, _):
        if win32gui.IsWindowVisible(hwnd):
            if window_title.lower() in win32gui.GetWindowText(hwnd).lower():
                win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)

    win32gui.EnumWindows(enumHandler, None)
    return f"🧱 Window बंद कर दी गई है: {window_title}"

# -------------------------
# Folder/File Command Logic
# -------------------------
@tool
async def folder_file(command: str) -> str:
    """Handle folder and file actions like open, create, rename, or delete."""
    folders_to_index = ["D:/"]
    index = await index_items(folders_to_index)
    command_lower = command.lower()

    if "create folder" in command_lower:
        folder_name = command.replace("create folder", "").strip()
        path = os.path.join("D:/", folder_name)
        return await create_folder(path)

    if "rename" in command_lower:
        parts = command_lower.replace("rename", "").strip().split("to")
        if len(parts) == 2:
            old_name = parts[0].strip()
            new_name = parts[1].strip()
            item = await search_item(old_name, index, "folder")
            if item:
                new_path = os.path.join(os.path.dirname(item["path"]), new_name)
                return await rename_item(item["path"], new_path)
        return "❌ rename command valid नहीं है।"

    if "delete" in command_lower:
        item = await search_item(command, index, "folder") or await search_item(command, index, "file")
        if item:
            return await delete_item(item["path"])
        return "❌ Delete करने के लिए item नहीं मिला।"

    if "folder" in command_lower or "open folder" in command_lower:
        item = await search_item(command, index, "folder")
        if item:
            await open_folder(item["path"])
            return f"✅ Folder opened: {item['name']}"
        return "❌ Folder नहीं मिला।"

    item = await search_item(command, index, "file")
    if item:
        await play_file(item["path"])
        return f"✅ File opened: {item['name']}"

    return "⚠ कुछ भी match नहीं हुआ।"
