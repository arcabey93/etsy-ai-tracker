import logging
import time
import threading
from datetime import datetime
from typing import Callable, Optional, List, Dict, Any

from app.config import (
    SCRAPE_INTERVAL_HOURS,
    FOCUS_CATEGORIES,
    GOLDEN_MIN_DEMAND,
    GOLDEN_MAX_COMPETITION,
)
from app.scraper import EtsyScraper
from app.analyzer import Analyzer
from app.ai_engine import AIEngine
from app.database import Database
from app.search_analyzer import SearchAnalyzer
from app.trend_analyzer import TrendAnalyzer
from app.niche_scanner import NicheScanner
from app.new_shop_strategy import NewShopStrategy

logger = logging.getLogger(__name__)


class Scheduler:
    """Günlük/haftalık/aylık otomatik tarama ve analiz döngüsü.

    Yeni mağaza için tüm nişleri, kullanıcı arama davranışını,
    düşük rekabetli yüksek istekli aramaları ve zaman bazlı trendleri tarar.
    """

    def __init__(self, db: Database, scrape_interval_hours: int = SCRAPE_INTERVAL_HOURS):
        self.db = db
        self.scrape_interval_hours = scrape_interval_hours
        self.scraper = EtsyScraper()
        self.analyzer = Analyzer()
        self.ai = AIEngine()
        self.search = SearchAnalyzer(db, self.scraper)
        self.trend = TrendAnalyzer(db)
        self.niche = NicheScanner(db, self.scraper, self.analyzer)
        self.strategy = NewShopStrategy(db, self.search, self.trend, self.niche)
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self.on_update: Optional[Callable[[dict], None]] = None

    # ------------------------------------------------------------------ #
    # Tek seferlik tam çalıştırma
    # ------------------------------------------------------------------ #
    def run_once(self) -> dict:
        logger.info("=== TAM TARAMA BAŞLATILDI: %s ===", datetime.utcnow().isoformat())

        # 1. Etsy scraping (ürün + kelime)
        raw = self.scraper.run_full_scrape(products_per_category=30)
        products = self.analyzer.analyze_products(raw["products"])
        keywords = self.analyzer.analyze_keywords(raw["keywords"])

        # Veritabanına kaydet
        for p in products:
            self.db.upsert_product(p)
        for k in keywords:
            self.db.upsert_keyword(k)

        # 2. Günlük özet
        summary = self.analyzer.summary(products)
        self.db.upsert_daily_summary(
            {
                "date": datetime.utcnow().strftime("%Y-%m-%d"),
                "total_products": summary["total"],
                "avg_demand": summary["avg_demand"],
                "top_opportunity": (
                    summary["top_opportunity"].get("title", "")
                    if summary["top_opportunity"]
                    else ""
                ),
            }
        )

        # 3. Zaman serisi kayıtları (günlük)
        today = datetime.utcnow().strftime("%Y-%m-%d")
        for p in products[:20]:
            self.trend.record_time_series(
                keyword=p.get("title", "")[:50],
                category=p.get("category", "general"),
                metric_type="demand",
                value=p.get("demand_score", 0),
                time_period="daily",
                date=today,
            )
            self.trend.record_time_series(
                keyword=p.get("title", "")[:50],
                category=p.get("category", "general"),
                metric_type="competition",
                value=p.get("competition_score", 0),
                time_period="daily",
                date=today,
            )

        # 4. Kullanıcı arama davranışı analizi
        search_trends = self.search.analyze_search_behavior(time_period="daily")

        # 5. Niş taraması (tüm POD + dijital kategoriler)
        niche_results = self.niche.scan_all_niches(products_per_category=20)

        # 6. Yeni mağaza stratejisi
        shop_strategy = self.strategy.generate_full_strategy()

        # 7. AI önerileri (en iyi ürünler için)
        ai_recs = self.ai.recommend_products(products, limit=5)

        # 8. Altın fırsatlar (düşük rekabet + yüksek istek)
        golden = self.db.get_low_competition_high_demand(
            time_period="daily",
            min_demand=GOLDEN_MIN_DEMAND,
            max_competition=GOLDEN_MAX_COMPETITION,
            limit=20,
        )

        result = {
            "scraped_at": datetime.utcnow().isoformat(),
            "products_count": len(products),
            "keywords_count": len(keywords),
            "search_trends_count": len(search_trends),
            "niches_count": niche_results.get("summary", {}).get("total_niches", 0),
            "golden_opportunities": len(golden),
            "summary": summary,
            "top_products": products[:10],
            "top_keywords": keywords[:10],
            "golden_opportunities": golden[:10],
            "best_niches": niche_results.get("niches", [])[:5],
            "ai_recommendations": ai_recs,
            "shop_strategy": shop_strategy,
            "trends": {
                "daily": self.trend.get_trend_summary(time_period="daily", days=7),
                "weekly": self.trend.get_trend_summary(time_period="weekly", days=30),
                "monthly": self.trend.get_trend_summary(time_period="monthly", days=90),
                "yearly": self.trend.get_trend_summary(time_period="yearly", days=365),
            },
        }

        logger.info(
            "=== TAM TARAMA TAMAMLANDI: %d ürün, %d kelime, %d niş, %d altın fırsat ===",
            len(products),
            len(keywords),
            niche_results.get("summary", {}).get("total_niches", 0),
            len(golden),
        )
        if self.on_update:
            self.on_update(result)
        return result

    # ------------------------------------------------------------------ #
    # Arka planda periyodik çalıştırma
    # ------------------------------------------------------------------ #
    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            logger.warning("Zaten çalışıyor.")
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        logger.info("Scheduler başlatıldı (aralık: %s saat)", self.scrape_interval_hours)

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=5)
        logger.info("Scheduler durduruldu.")

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                self.run_once()
            except Exception as exc:  # pragma: no cover
                logger.error("Scheduler döngü hatası: %s", exc)
            self._stop.wait(self.scrape_interval_hours * 3600)