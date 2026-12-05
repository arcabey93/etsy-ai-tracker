import logging
import time
import threading
from datetime import datetime
from typing import Callable, Optional

from app.scraper import EtsyScraper
from app.analyzer import Analyzer
from app.ai_engine import AIEngine
from app.database import Database
from app.config import SCRAPE_INTERVAL_HOURS

logger = logging.getLogger(__name__)


class Scheduler:
    """Günlük/haftalık/aylık otomatik tarama ve analiz döngüsü."""

    def __init__(self, db: Database, scrape_interval_hours: int = SCRAPE_INTERVAL_HOURS):
        self.db = db
        self.scrape_interval_hours = scrape_interval_hours
        self.scraper = EtsyScraper()
        self.analyzer = Analyzer()
        self.ai = AIEngine()
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self.on_update: Optional[Callable[[dict], None]] = None

    # ------------------------------------------------------------------ #
    # Tek seferlik çalıştırma
    # ------------------------------------------------------------------ #
    def run_once(self) -> dict:
        logger.info("Tarama başlatılıyor: %s", datetime.utcnow().isoformat())
        raw = self.scraper.run_full_scrape(products_per_category=30)

        products = self.analyzer.analyze_products(raw["products"])
        keywords = self.analyzer.analyze_keywords(raw["keywords"])

        # Veritabanına kaydet
        for p in products:
            self.db.upsert_product(p)
        for k in keywords:
            self.db.upsert_keyword(k)

        # Günlük özet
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

        # AI önerileri
        ai_recs = self.ai.recommend_products(products, limit=5)

        result = {
            "scraped_at": raw["scraped_at"],
            "products_count": len(products),
            "keywords_count": len(keywords),
            "summary": summary,
            "top_products": products[:10],
            "top_keywords": keywords[:10],
            "ai_recommendations": ai_recs,
        }

        logger.info("Tarama tamamlandı: %d ürün, %d kelime", len(products), len(keywords))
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
            # Bir sonraki tarama kadar bekle
            self._stop.wait(self.scrape_interval_hours * 3600)