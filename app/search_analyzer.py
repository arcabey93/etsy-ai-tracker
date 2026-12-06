import re
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional

from app.config import SEED_KEYWORDS, ALL_CATEGORIES
from app.database import Database
from app.scraper import EtsyScraper

logger = logging.getLogger(__name__)


class SearchAnalyzer:
    """Kullanıcının Etsy'deki arama davranışını analiz eder.

    Hangi kelimeleri arıyor, hangi kombinasyonları kullanıyor,
    düşük rekabetli ama yüksek istekli aramaları tespit eder.
    """

    def __init__(self, db: Database, scraper: EtsyScraper):
        self.db = db
        self.scraper = scraper

    # ------------------------------------------------------------------ #
    # Anahtar kelime kombinasyonlarını üret
    # ------------------------------------------------------------------ #
    def generate_keyword_combinations(
        self, base_keywords: Optional[List[str]] = None
    ) -> List[str]:
        """Temel kelimelerden 2-3 kelimelik kombinasyonlar üretir."""
        bases = base_keywords or SEED_KEYWORDS
        modifiers = [
            "printable", "digital", "custom", "personalized",
            "minimal", "modern", "vintage", "cute", "boho",
            "svg", "png", "template", "download",
        ]
        combinations: List[str] = []

        for base in bases:
            combinations.append(base)
            for mod in modifiers[:6]:
                combinations.append(f"{mod} {base}")
                combinations.append(f"{base} {mod}")

        # Benzersizleştir
        return list(dict.fromkeys(combinations))[:200]

    # ------------------------------------------------------------------ #
    # Arama davranışını simüle et / analiz et
    # ------------------------------------------------------------------ #
    def analyze_search_behavior(
        self, time_period: str = "daily"
    ) -> List[Dict[str, Any]]:
        """Kullanıcı arama davranışını analiz eder ve kaydeder."""
        combinations = self.generate_keyword_combinations()
        trends: List[Dict[str, Any]] = []

        for combo in combinations:
            category = self._guess_category(combo)
            volume = self._estimate_search_volume(combo)
            comp_level = self._estimate_competition(combo)
            demand_level = self._estimate_demand(volume, comp_level)
            opp_score = self._calc_opportunity(volume, comp_level)

            trend = {
                "keyword": combo,
                "search_type": "broad",
                "category": category,
                "search_volume": volume,
                "competition_level": comp_level,
                "demand_level": demand_level,
                "opportunity_score": opp_score,
                "time_period": time_period,
                "recorded_at": datetime.utcnow().isoformat(),
            }
            trends.append(trend)
            self.db.upsert_search_trend(trend)

        trends.sort(key=lambda x: x["opportunity_score"], reverse=True)
        logger.info("Arama davranışı analiz edildi: %d kelime", len(trends))
        return trends

    # ------------------------------------------------------------------ #
    # Düşük rekabet + yüksek istekli aramaları bul
    # ------------------------------------------------------------------ #
    def get_golden_keywords(
        self,
        time_period: str = "daily",
        min_volume: int = 500,
        max_competition: str = "medium",
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Düşük rekabetli ama yüksek arama hacmi olan kelimeleri döndürür."""
        comp_order = {"low": 0, "medium": 1, "high": 2}
        max_rank = comp_order.get(max_competition, 1)

        all_trends = self.db.get_search_trends(
            time_period=time_period, min_opportunity=0, limit=500
        )

        filtered = [
            t
            for t in all_trends
            if t.get("search_volume", 0) >= min_volume
            and comp_order.get(t.get("competition_level", "medium"), 1) <= max_rank
        ]

        filtered.sort(key=lambda x: x["opportunity_score"], reverse=True)
        return filtered[:limit]

    # ------------------------------------------------------------------ #
    # Yardımcılar
    # ------------------------------------------------------------------ #
    def _guess_category(self, keyword: str) -> str:
        kw = keyword.lower()
        if any(w in kw for w in ["planner", "calendar", "organizer"]):
            return "digital-planners"
        if any(w in kw for w in ["wall art", "poster", "print"]):
            print("wall-art")
            return "printable-wall-art"
        if any(w in kw for w in ["sticker", "svg", "cut file"]):
            return "digital-stickers"
        if any(w in kw for w in ["resume", "cv", "template"]):
            return "resume-templates"
        if any(w in kw for w in ["invitation", "wedding", "birthday"]):
            return "invitation-templates"
        if any(w in kw for w in ["shirt", "tshirt", "hoodie", "mug"]):
            return "t-shirts"
        if any(w in kw for w in ["baby", "nursery", "kids"]):
            return "wall-art"
        return "general"

    @staticmethod
    def _estimate_search_volume(keyword: str) -> int:
        import random

        # Daha spesifik = daha düşük volume ama daha hedefli
        words = len(keyword.split())
        base = random.randint(100, 50_000)
        return max(10, int(base / (words ** 1.5)))

    @staticmethod
    def _estimate_competition(keyword: str) -> str:
        import random

        kw = keyword.lower()
        high_comp = {"svg", "printable", "planner", "wall art"}
        if any(w in kw for w in high_comp) and len(kw.split()) <= 2:
            return "high"
        if len(kw.split()) >= 3:
            return "low"
        return random.choice(["low", "medium", "high"])

    @staticmethod
    def _estimate_demand(volume: int, competition: str) -> str:
        if volume >= 10_000:
            return "high"
        if volume >= 2_000:
            return "medium"
        return "low"

    @staticmethod
    def _calc_opportunity(volume: int, competition: str) -> float:
        comp_factor = {"low": 1.0, "medium": 0.6, "high": 0.3}.get(competition, 0.6)
        return round(volume * comp_factor / 1000, 2)