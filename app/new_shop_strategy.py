import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

from app.database import Database
from app.search_analyzer import SearchAnalyzer
from app.trend_analyzer import TrendAnalyzer
from app.niche_scanner import NicheScanner

logger = logging.getLogger(__name__)


class NewShopStrategy:
    """Yeni Etsy mağazası için özel niş ve ürün stratejisi üretir."""

    def __init__(
        self,
        db: Database,
        search_analyzer: SearchAnalyzer,
        trend_analyzer: TrendAnalyzer,
        niche_scanner: NicheScanner,
    ):
        self.db = db
        self.search = search_analyzer
        self.trend = trend_analyzer
        self.niche = niche_scanner

    # ------------------------------------------------------------------ #
    # Tam strateji raporu
    # ------------------------------------------------------------------ #
    def generate_full_strategy(self) -> Dict[str, Any]:
        """Yeni mağaza için kapsamlı strateji raporu."""
        now = datetime.utcnow()

        # 1. En iyi nişler
        best_niches = self.niche.get_best_niches(min_opportunity=0.5, limit=10)

        # 2. Altın fırsat kelimeleri (düşük rekabet + yüksek istek)
        golden_keywords = self.search.get_golden_keywords(
            time_period="daily", min_volume=500, limit=20
        )

        # 3. Artan trend kelimeleri
        rising = self.trend.get_rising_keywords(time_period="daily", days=7, limit=10)

        # 4. Zaman bazlı özet
        daily_summary = self.trend.get_trend_summary(time_period="daily", days=7)
        weekly_summary = self.trend.get_trend_summary(time_period="weekly", days=30)
        monthly_summary = self.trend.get_trend_summary(time_period="monthly", days=90)
        yearly_summary = self.trend.get_trend_summary(time_period="yearly", days=365)

        # 5. İlk 30 gün yol haritası
        roadmap = self._build_30_day_roadmap(best_niches, golden_keywords)

        strategy = {
            "generated_at": now.isoformat(),
            "best_niches": best_niches[:5],
            "golden_keywords": golden_keywords[:15],
            "rising_keywords": rising[:10],
            "trends": {
                "daily": daily_summary,
                "weekly": weekly_summary,
                "monthly": monthly_summary,
                "yearly": yearly_summary,
            },
            "thirty_day_roadmap": roadmap,
        }

        logger.info("Yeni mağaza stratejisi üretildi")
        return strategy

    # ------------------------------------------------------------------ #
    # 30 günlük yol haritası
    # ------------------------------------------------------------------ #
    def _build_30_day_roadmap(
        self,
        niches: List[Dict[str, Any]],
        keywords: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        roadmap: List[Dict[str, Any]] = []

        top_niche = niches[0] if niches else None
        top_keywords = [k.get("keyword", "") for k in keywords[:5]]

        weeks = [
            ("Hafta 1", "Kurulum ve İlk Ürün Yükleme", 7),
            ("Hafta 2", "Performans Analizi ve Optimizasyon", 7),
            ("Hafta 3", "Çıkan Ürünleri Genişletme", 8),
            ("Hafta 4", "Reklam ve Ölçekleme", 8),
        ]

        for title, desc, days in weeks:
            roadmap.append(
                {
                    "period": title,
                    "description": desc,
                    "days": days,
                    "focus_niche": top_niche.get("niche_name", "Genel") if top_niche else "Genel",
                    "target_keywords": top_keywords[:3],
                    "actions": self._week_actions(title),
                }
            )

        return roadmap

    @staticmethod
    def _week_actions(week_title: str) -> List[str]:
        actions_map = {
            "Hafta 1": [
                "Seçtiğin nişte 10-15 ürün yükle",
                "AI önerileriyle başlık ve etiketleri optimize et",
                "İlk 5 ürünü farklı alt-kategorilere dağıt",
            ],
            "Hafta 2": [
                "Dashboard'da hangi ürünün daha fazla tıklandığını kontrol et",
                "Düşük performanslıları kaldır, iyi olanları benzerleriyle destekle",
                "En çok aranan kelimeleri listing etiketlerine ekle",
            ],
            "Hafta 3": [
                "Çıkan ürünün varyasyonlarını oluştur (farklı renk, boyut, dil)",
                "Yeni alt-niş kelimelerine yeni listing aç",
                "Müşteri incelemelerini takip et ve ürünü iyileştir",
            ],
            "Hafta 4": [
                "En yüksek fırsat skorlu ürüne küçük Etsy reklam bütçesi aç ($5/gün)",
                "En çok satan ürünün sezon varyantlarını hazırla",
                "Aylık performans raporunu al ve ayı planla",
            ],
        }
        return actions_map.get(week_title, ["Analiz et ve iyileştir"])

    # ------------------------------------------------------------------ #
    # Özet kart
    # ------------------------------------------------------------------ #
    def get_summary_card(self) -> Dict[str, Any]:
        """Dashboard için kısa özet kartı."""
        stats = self.db.get_stats()
        golden = self.db.get_low_competition_high_demand(limit=5)
        niches = self.niche.get_best_niches(limit=3)

        return {
            "total_products": stats.get("total_products", 0),
            "total_keywords": stats.get("total_keywords", 0),
            "golden_opportunities": stats.get("golden_opportunities", 0),
            "top_niche": niches[0] if niches else None,
            "top_golden_products": golden[:5],
        }