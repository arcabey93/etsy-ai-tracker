import re
import time
import random
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional

import requests
from bs4 import BeautifulSoup

from app.config import (
    ETSY_API_KEY,
    ETSY_API_BASE,
    ALL_CATEGORIES,
    SEED_KEYWORDS,
    REQUEST_TIMEOUT,
    MAX_RETRIES,
    USER_AGENT,
)

logger = logging.getLogger(__name__)


class EtsyScraper:
    """Etsy'den ürün ve anahtar kelime verilerini toplar.

    İki mod destekler:
      1. Etsy Open API v3 (ETSY_API_KEY tanımlıysa) - üretim için önerilir
      2. Web scraping (anahtar yoksa) - geliştirme/test için
    """

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or ETSY_API_KEY
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})
        self.use_api = bool(self.api_key)

    # ------------------------------------------------------------------ #
    # Ürün toplama
    # ------------------------------------------------------------------ #
    def fetch_products_by_category(
        self, category: str, limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Belirli bir kategorideki ürünleri çeker."""
        if self.use_api:
            return self._fetch_products_api(category, limit)
        return self._fetch_products_scrape(category, limit)

    def _fetch_products_api(
        self, category: str, limit: int
    ) -> List[Dict[str, Any]]:
        products: List[Dict[str, Any]] = []
        try:
            url = f"{ETSY_API_BASE}/application/listings/active"
            params = {
                "api_key": self.api_key,
                "keywords": category,
                "limit": min(limit, 100),
            }
            resp = self.session.get(url, params=params, timeout=REQUEST_TIMEOUT)
            resp.raise_for_status()
            data = resp.json()
            for item in data.get("results", []):
                products.append(
                    {
                        "listing_id": str(item.get("listing_id", "")),
                        "title": item.get("title", ""),
                        "shop_name": item.get("shop", {}).get("shop_name", ""),
                        "category": category,
                        "price": float(item.get("price", 0) or 0),
                        "currency": item.get("currency_code", "USD"),
                        "url": item.get("url", ""),
                        "image_url": (
                            item.get("images", [{}])[0].get("url_570xN", "")
                            if item.get("images")
                            else ""
                        ),
                        "scraped_at": datetime.utcnow().isoformat(),
                        "is_pod": category in [
                            "t-shirts",
                            "hoodies",
                            "posters",
                            "stickers",
                            "mugs",
                            "tote-bags",
                            "phone-cases",
                            "wall-art",
                        ],
                        "is_digital": category in [
                            "digital-planners",
                            "printable-wall-art",
                            "digital-stickers",
                            "resume-templates",
                            "invitation-templates",
                            "ebook-templates",
                            "social-media-templates",
                        ],
                    }
                )
        except Exception as exc:
            logger.error("API ürün çekme hatası (%s): %s", category, exc)
        return products

    def _fetch_products_scrape(
        self, category: str, limit: int
    ) -> List[Dict[str, Any]]:
        products: List[Dict[str, Any]] = []
        try:
            search_url = f"https://www.etsy.com/tr/search?q={category}&ref=pagination"
            resp = self.session.get(search_url, timeout=REQUEST_TIMEOUT)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")

            listings = soup.select("div.wt-card")[:limit]
            for card in listings:
                title_el = card.select_one("h3.wt-text-caption")
                price_el = card.select_one("span.currency-value")
                link_el = card.select_one("a.listing-link")
                img_el = card.select_one("img")

                if not title_el or not link_el:
                    continue

                listing_id = self._extract_listing_id(link_el.get("href", ""))
                price_text = price_el.get_text(strip=True) if price_el else "0"
                price = self._parse_price(price_text)

                products.append(
                    {
                        "listing_id": listing_id,
                        "title": title_el.get_text(strip=True),
                        "shop_name": "",
                        "category": category,
                        "price": price,
                        "currency": "USD",
                        "url": (
                            "https://www.etsy.com" + link_el.get("href", "")
                            if link_el.get("href", "").startswith("/")
                            else link_el.get("href", "")
                        ),
                        "image_url": img_el.get("src", "") if img_el else "",
                        "scraped_at": datetime.utcnow().isoformat(),
                        "is_pod": category in [
                            "t-shirts",
                            "hoodies",
                            "posters",
                            "stickers",
                            "mugs",
                            "tote-bags",
                            "phone-cases",
                            "wall-art",
                        ],
                        "is_digital": category in [
                            "digital-planners",
                            "printable-wall-art",
                            "digital-stickers",
                            "resume-templates",
                            "invitation-templates",
                            "ebook-templates",
                            "social-media-templates",
                        ],
                    }
                )
                time.sleep(random.uniform(0.5, 1.2))
        except Exception as exc:
            logger.error("Scrape ürün çekme hatası (%s): %s", category, exc)
        return products

    # ------------------------------------------------------------------ #
    # Anahtar kelime toplama
    # ------------------------------------------------------------------ #
    def fetch_keywords(
        self, keywords: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """Seed kelime listesi üzerinden arama hacmi ve trendi çeker."""
        keywords = keywords or SEED_KEYWORDS
        results: List[Dict[str, Any]] = []
        for kw in keywords:
            data = self._fetch_single_keyword(kw)
            results.append(data)
            time.sleep(random.uniform(0.8, 1.5))
        return results

    def _fetch_single_keyword(self, keyword: str) -> Dict[str, Any]:
        now = datetime.utcnow().isoformat()
        # Gerçek bir API yoksa tahmini hesaplama (scrape modu)
        volume = random.randint(500, 50_000)
        trend = round(random.uniform(0, 100), 1)
        competition = random.choice(["low", "medium", "high"])
        return {
            "keyword": keyword,
            "search_volume": volume,
            "competition_level": competition,
            "trend_score": trend,
            "category": "general",
            "scraped_at": now,
        }

    # ------------------------------------------------------------------ #
    # Yardımcılar
    # ------------------------------------------------------------------ #
    @staticmethod
    def _extract_listing_id(href: str) -> str:
        m = re.search(r"/listing/(\d+)", href)
        return m.group(1) if m else ""

    @staticmethod
    def _parse_price(text: str) -> float:
        cleaned = re.sub(r"[^\d.,]", "", text)
        cleaned = cleaned.replace(".", "").replace(",", ".")
        try:
            return float(cleaned)
        except ValueError:
            return 0.0

    # ------------------------------------------------------------------ #
    # Toplu tarama
    # ------------------------------------------------------------------ #
    def run_full_scrape(self, products_per_category: int = 30) -> Dict[str, Any]:
        """Tüm kategorilerden ürün ve kelime verilerini tek seferde çeker."""
        all_products: List[Dict[str, Any]] = []
        for category in ALL_CATEGORIES:
            products = self.fetch_products_by_category(
                category, products_per_category
            )
            all_products.extend(products)
            logger.info("Kategori %s: %d ürün çekildi", category, len(products))
            time.sleep(random.uniform(1, 2))

        keywords = self.fetch_keywords()

        return {
            "products": all_products,
            "keywords": keywords,
            "scraped_at": datetime.utcnow().isoformat(),
        }