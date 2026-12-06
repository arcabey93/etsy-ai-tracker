import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

from app.database import Database

logger = logging.getLogger(__name__)


class TrendAnalyzer:
    """Zaman bazlı trend analizi: günlük, haftalık, aylık, yıllık."""

    def __init__(self, db: Database):
        self.db = db

    # ------------------------------------------------------------------ #
    # Zaman serisi kaydet
    # ------------------------------------------------------------------ #
    def record_time_series(
        self,
        keyword: str,
        category: str,
        metric_type: str,
        value: float,
        time_period: str,
        date: Optional[str] = None,
    ) -> None:
        """Tek bir zaman noktasını kaydeder."""
        if date is None:
            date = datetime.utcnow().strftime("%Y-%m-%d")

        self.db.upsert_time_series(
            {
                "keyword": keyword,
                "category": category,
                "metric_type": metric_type,
                "value": value,
                "time_period": time_period,
                "date": date,
            }
        )

    # ------------------------------------------------------------------ #
    # Trend çek
    # ------------------------------------------------------------------ #
    def get_trend(
        self,
        keyword: Optional[str] = None,
        category: Optional[str] = None,
        time_period: str = "daily",
        metric_type: str = "demand",
        days: int = 30,
    ) -> List[Dict[str, Any]]:
        """Belirli bir kelime/kategori için zaman serisi trendini döndürür."""
        return self.db.get_time_series(
            keyword=keyword,
            category=category,
            time_period=time_period,
            metric_type=metric_type,
            days=days,
        )

    # ------------------------------------------------------------------ #
    # Özet trend raporu
    # ------------------------------------------------------------------ #
    def get_trend_summary(
        self,
        time_period: str = "daily",
        days: int = 30,
    ) -> Dict[str, Any]:
        """Günlük/haftalık/aylık/yıllık özet trend raporu."""
        demand = self.get_time_series(
            time_period=time_period, metric_type="demand", days=days
        )
        competition = self.get_time_series(
            time_period=time_period, metric_type="competition", days=days
        )
        volume = self.get_time_series(
            time_period=time_period, metric_type="volume", days=days
        )

        def avg(values: List[Dict[str, Any]]) -> float:
            if not values:
                return 0
            return round(sum(v.get("value", 0) for v in values) / len(values), 2)

        return {
            "time_period": time_period,
            "days": days,
            "avg_demand": avg(demand),
            "avg_competition": avg(competition),
            "avg_search_volume": avg(volume),
            "demand_points": len(demand),
            "competition_points": len(competition),
            "volume_points": len(volume),
            "trend_direction": self._calc_direction(demand),
        }

    @staticmethod
    def _calc_direction(values: List[Dict[str, Any]]) -> str:
        if len(values) < 2:
            return "stable"
        first = values[0].get("value", 0)
        last = values[-1].get("value", 0)
        diff = last - first
        if diff > 5:
            return "rising"
        if diff < -5:
            return "falling"
        return "stable"

    # ------------------------------------------------------------------ #
    # Günlük / Haftalık / Aylık / Yıllık karşılaştırma
    # ------------------------------------------------------------------ #
    def compare_periods(
        self, keyword: Optional[str] = None, category: Optional[str] = None
    ) -> Dict[str, Any]:
        """Farklı zaman dilimlerindeki trendi karşılaştırır."""
        periods = ["daily", "weekly", "monthly", "yearly"]
        result: Dict[str, Any] = {}

        for period in periods:
            summary = self.get_trend_summary(
                time_period=period, keyword=keyword, category=category, days=30
            )
            result[period] = summary

        return result

    # ------------------------------------------------------------------ #
    # En çok trend gösteren kelimeler
    # ------------------------------------------------------------------ #
    def get_rising_keywords(
        self, time_period: str = "daily", days: int = 7, limit: int = 20
    ) -> List[Dict[str, Any]]:
        """Son N gün içinde değerini artıran kelimeleri döndürür."""
        cur = self.db.conn.cursor()
        cur.execute(
            """
            SELECT keyword, AVG(value) as avg_val, COUNT(*) as cnt
            FROM time_series
            WHERE time_period = ? AND metric_type = 'demand'
              AND date >= date('now', ? || ' days')
            GROUP BY keyword
            HAVING cnt >= 2
            ORDER BY avg_val DESC
            LIMIT ?
            """,
            (time_period, f"-{days}", limit),
        )
        return [dict(r) for r in cur.fetchall()]