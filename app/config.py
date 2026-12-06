import os
from dotenv import load_dotenv

load_dotenv()

# -------------------- Etsy API --------------------
ETSY_API_KEY = os.getenv("ETSY_API_KEY", "")
ETSY_API_BASE = "https://openapi.etsy.com/v3"

# -------------------- OpenAI (AI önerileri) --------------------
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

# -------------------- Ollama (yerel, ücretsiz AI) --------------------
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")

# -------------------- Flask --------------------
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")
DEBUG = os.getenv("DEBUG", "true").lower() == "true"

# -------------------- Veritabanı --------------------
DB_PATH = os.getenv("DB_PATH", "data/etsy_tracker.db")

# -------------------- Scheduler --------------------
SCRAPE_INTERVAL_HOURS = int(os.getenv("SCRAPE_INTERVAL_HOURS", "24"))

# -------------------- Kategoriler --------------------
# POD ve dijital ürün kategorileri (Etsy category path'leri)
POD_CATEGORIES = [
    "t-shirts",
    "hoodies",
    "posters",
    "stickers",
    "mugs",
    "tote-bags",
    "phone-cases",
    "wall-art",
]

DIGITAL_CATEGORIES = [
    "digital-planners",
    "printable-wall-art",
    "digital-stickers",
    "resume-templates",
    "invitation-templates",
    "ebook-templates",
    "social-media-templates",
]

ALL_CATEGORIES = POD_CATEGORIES + DIGITAL_CATEGORIES

# -------------------- Kilit kelime seed listesi --------------------
SEED_KEYWORDS = [
    "printable planner",
    "digital planner",
    "wall art printable",
    "tshirt design",
    "sublimation design",
    "digital download",
    "print on demand",
    "svg cut file",
    "nursery print",
    "wedding invitation template",
    "business card template",
    "resume template cv",
    "baby shower printable",
    "christmas svg",
    "halloween svg",
]

# -------------------- Scraping ayarları --------------------
REQUEST_TIMEOUT = 30
MAX_RETRIES = 3
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0 Safari/537.36"
)

# -------------------- Yeni Mağaza Modu --------------------
# Odaklanılacak kategoriler (boşsa hepsi taranır)
FOCUS_CATEGORIES = os.getenv("FOCUS_CATEGORIES", "").split(",") if os.getenv("FOCUS_CATEGORIES") else ALL_CATEGORIES
# Yeni mağaza için minimum fırsat eşiği
NEW_SHOP_MIN_OPPORTUNITY = float(os.getenv("NEW_SHOP_MIN_OPPORTUNITY", "0.5"))
# Altın fırsat eşikleri
GOLDEN_MIN_DEMAND = float(os.getenv("GOLDEN_MIN_DEMAND", "60"))
GOLDEN_MAX_COMPETITION = float(os.getenv("GOLDEN_MAX_COMPETITION", "50"))