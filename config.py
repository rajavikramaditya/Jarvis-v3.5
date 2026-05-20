# ==========================================================
# FILE: config.py | JARVIS v3.5
# CENTRAL CONFIGURATION — PATHS, APPS, SETTINGS
# ==========================================================

# ----------------------------------------------------------
# SYSTEM IDENTITY
# ----------------------------------------------------------
APP_NAME = "JARVIS"
VERSION = "3.5"
OWNER_NAME = "Sir"  # Jarvis jis naam se bulaaye

# ----------------------------------------------------------
# DATA PATHS
# ----------------------------------------------------------
MEMORY_DB = "data/memory/jarvis_memory.db"
LOG_FILE = "data/logs/jarvis.log"
RUNTIME_MAP = "data/cache/runtime_map.json"
SCREENSHOT_PATH = "data/cache/screenshot.png"

# ----------------------------------------------------------
# APP REGISTRY
# Nayi apps yahan add karo — system_controller ko touch mat karo
# ----------------------------------------------------------
APP_PATHS = {
    # System
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "paint": "mspaint.exe",
    "cmd": "cmd.exe",
    "powershell": "powershell.exe",
    "task manager": "taskmgr.exe",
    "file explorer": "explorer.exe",
    "settings": "ms-settings:",
    "control panel": "control.exe",
    # Browsers
    "chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "firefox": r"C:\Program Files\Mozilla Firefox\firefox.exe",
    "edge": r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    # Dev Tools
    "vscode": r"C:\Users\vikas\AppData\Local\Programs\Microsoft VS Code\Code.exe",
    "vs code": r"C:\Users\vikas\AppData\Local\Programs\Microsoft VS Code\Code.exe",
    "pycharm": r"C:\Program Files\JetBrains\PyCharm Community Edition 2024.1\bin\pycharm64.exe",
    "git bash": r"C:\Program Files\Git\git-bash.exe",
    "postman": r"C:\Users\vikas\AppData\Local\Postman\Postman.exe",
    # Media & Entertainment
    "spotify": r"C:\Users\vikas\AppData\Roaming\Spotify\Spotify.exe",
    "vlc": r"C:\Program Files\VideoLAN\VLC\vlc.exe",
    "obs": r"C:\Program Files\obs-studio\bin\64bit\obs64.exe",
    # Productivity
    "word": r"C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE",
    "excel": r"C:\Program Files\Microsoft Office\root\Office16\EXCEL.EXE",
    "powerpoint": r"C:\Program Files\Microsoft Office\root\Office16\POWERPNT.EXE",
    "teams": r"C:\Users\vikas\AppData\Local\Microsoft\Teams\current\Teams.exe",
    "discord": r"C:\Users\vikas\AppData\Local\Discord\app-1.0.9177\Discord.exe",
    "whatsapp": r"C:\Users\vikas\AppData\Local\WhatsApp\WhatsApp.exe",
    "telegram": r"C:\Users\vikas\AppData\Roaming\Telegram Desktop\Telegram.exe",
}

# ----------------------------------------------------------
# WEBSITE REGISTRY
# Nayi sites yahan add karo
# ----------------------------------------------------------
WEBSITE_URLS = {
    "youtube": "https://www.youtube.com",
    "google": "https://www.google.com",
    "github": "https://www.github.com",
    "gmail": "https://mail.google.com",
    "facebook": "https://www.facebook.com",
    "instagram": "https://www.instagram.com",
    "twitter": "https://www.twitter.com",
    "whatsapp": "https://web.whatsapp.com",
    "netflix": "https://www.netflix.com",
    "amazon": "https://www.amazon.in",
    "stackoverflow": "https://stackoverflow.com",
    "chatgpt": "https://chat.openai.com",
    "claude": "https://claude.ai",
    "leetcode": "https://www.leetcode.com",
    "kaggle": "https://www.kaggle.com",
}

# ----------------------------------------------------------
# API KEYS  (yahan apni keys daalo)
# ----------------------------------------------------------
WEATHER_API_KEY = ""  # OpenWeatherMap API key
OPENAI_API_KEY = ""  # Optional
NEWS_API_KEY = ""  # Optional

# ----------------------------------------------------------
# SYSTEM SETTINGS
# ----------------------------------------------------------
VOICE_RATE = 175  # TTS speed (words per minute)
VOICE_VOLUME = 0.9  # 0.0 to 1.0
LANGUAGE = "en"  # "en" ya "hi"
BRIGHTNESS_STEP = 10  # Har ek command mein kitna badhaye/ghataaye
VOLUME_STEP = 10  # Har ek command mein kitna badhaye/ghataaye
