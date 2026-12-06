import logging
from typing import List, Dict, Any, Optional

from app.config import ALL_CATEGORIES, POD_CATEGORIES, DIGITAL_CATEGORIES
from app.database import Database
from app.scraper import EtsyScraper
from app.analyzer import Analyzer

logger = logging.getLogger(__name__)


class NicheScanner:
    """Tüm POD ve dijital nişleri tarar ve analiz eder."""

    def __init__(self, db: Database, scraper: EtsyScraper, analyzer: Analyzer):
        self.db = db
        self.scraper = scraper
        self.analyzer = analyzer

    # ------------------------------------------------------------------ #
    # Tüm nişleri tara
    # ------------------------------------------------------------------ #
    def scan_all_niches(
        self, products_per_category: int = 30
    ) -> Dict[str, Any]:
        """Her kategori için ürünleri çeker, analiz eder, niş raporu üretir."""
        results: Dict[str, Any] = {
            "niches": [],
            "summary": {},
            "scanned_at": None,
        }

        from datetime import datetime

        results["scanned_at"] = datetime.utcnow().isoformat()

        for category in ALL_CATEGORIES:
            logger.info("Niş taranıyor: %s", category)
            products = self.scraper.fetch_products_by_category(
                category, products_per_category
            )

            if not products:
                continue

            analyzed = self.analyzer.analyze_products(products)

            # Niş özeti
            niche_report = {
                "niche_name": category,
                "category": "POD" if category in POD_CATEGORIES else "Digital",
                "product_count": len(analyzed),
                "avg_demand": round(
                    sum(p.get("demand_score", 0) for p in analyzed)
                    / len(analyzed),
                    2,
                ),
                "avg_competition": round(
                    sum(p.get("competition_score", 0) for p in analyzed)
                    / len(analyzed),
                    2,
                ),
                "avg_opportunity": round(
                    sum(p.get("opportunity_score", 0) for p in analyzed)
                    / len(analyzed),
                    2,
                ),
                "best_product": (
                    analyzed[0] if analyzed else None
                ),
                "golden_count": sum(
                    1
                    for p in analyzed
                    if p.get("demand_score", 0) >= 60
                    and p.get("competition_score", 0) <= 50
                ),
            }

            results["niches"].append(niche_report)

            # Veritabanına kaydet
            self.db.upsert_niche_analysis(
                {
                    "niche_name": category,
                    "category": niche_report["category"],
                    "avg_demand": niche_report["avg_demand"],
                    "avg_competition": niche_report["avg_competition"],
                    "avg_opportunity": niche_report["avg_opportunity"],
                    "product_count": niche_report["product_count"],
                    "keyword_count": 0,
                    "best_opportunity": (
                        niche_report["best_product"].get("title", "")
                        if niche_report["best_product"]
                        else ""
                    ),
                    "analyzed_at": datetime.utcnow().isoformat(),
                }
            )

        # Genel özet
        all_opps = [n["avg_opportunity"] for n in results["niches"]]
        results["summary"] = {
            "total_niches": len(results["niches"]),
            "avg_opportunity_all": round(sum(all_opps) / len(all_opps), 2) if all_opps else 0,
            "best_niche": max(results["niches"], key=lambda x: x["avg_opportunity"]) if results["niches"] else None,
            "total_golden": sum(n["golden_count"] for n in results["niches"]),
        }

        # Sırala: en yüksek fırsatlı nişte başta
        results["niches"].sort(key=lambda x: x["avg_opportunity"], reverse=True)

        logger.info(
            "Tüm nişler tarandı: %d niş, %d altın fırsat",
            results["summary"]["total_niches"],
            results["summary"]["total_golden"],
        )
        return results

    # ------------------------------------------------------------------ #
    # En iyi nişleri getir
    # ------------------------------------------------------------------ #
    def get_best_niches(
        self, min_opportunity: float = 1.0, limit: int = 10
    ) -> List[Dict[str, Any]]:
        return self.db.get_niche_analyses(
            min_opportunity=min_opportunity, limit=limit
        )