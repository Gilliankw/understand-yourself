import os
from dotenv import load_dotenv

load_dotenv()

# DeepSeek API
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

# Kimi (Moonshot) API — 用于通俗化改写
KIMI_API_KEY = os.getenv("KIMI_API_KEY", "")

# Geocoding — Nominatim 免费方案，Google 可选
GOOGLE_GEOCODING_API_KEY = os.getenv("GOOGLE_GEOCODING_API_KEY", "")

# 排盘系统
HOUSE_SYSTEM = b"K"   # Koch House System
ZODIAC_TYPE = "tropical"  # Tropical Zodiac（回归黄道）

# 相位容许度（全部 ≤5°，仅保留较紧相位）
ORB_DEFAULTS = {
    "conjunction": 5.0,
    "opposition": 5.0,
    "trine": 5.0,
    "square": 5.0,
    "sextile": 5.0,
}
