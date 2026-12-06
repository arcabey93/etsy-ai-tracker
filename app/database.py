import sqlite3
import os
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

from app.config import DB_PATH


class Database:
    """SQLite veritabanı katmanı. Tüm Etsy veri toplama ve analiz kayıtlarını tutar."""

    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init_tables()

    def _init_tables(self):
        cur = self.conn.cursor()

        # Ürün kayıtları (Etsy listing'leri)
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                listing_id TEXT UNIQUE,
                title TEXT,
                shop_name TEXT,
                category TEXT,
                price REAL,
                currency TEXT DEFAULT 'USD',
                url TEXT,
                image_url TEXT,
                demand_score REAL DEFAULT 0,
                competition_score REAL DEFAULT 0,
                opportunity_score REAL DEFAULT 0,
                is_pod INTEGER DEFAULT 0,
                is_digital INTEGER DEFAULT 0,
                scraped_at TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        # Kilit kelime kayıtları
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS keywords (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                keyword TEXT UNIQUE,
                search_volume INTEGER DEFAULT 0,
                competition_level TEXT DEFAULT 'medium',
                trend_score REAL DEFAULT 0,
                category TEXT,
                scraped_at TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        # Günlük özet raporlar
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS daily_summary (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT UNIQUE,
                total_products INTEGER DEFAULT 0,
                avg_demand REAL DEFAULT 0,
                top_opportunity TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        # Kullanıcı arama davranışları (ne arıyor, hangi kelime kombinasyonu)
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS search_trends (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                keyword TEXT NOT NULL,
                search_type TEXT DEFAULT 'broad',  -- broad, phrase, exact
                category TEXT,
                search_volume INTEGER DEFAULT 0,
                competition_level TEXT DEFAULT 'medium',
                demand_level TEXT DEFAULT 'medium',
                opportunity_score REAL DEFAULT 0,
                time_period TEXT DEFAULT 'daily',  -- daily, weekly, monthly, yearly
                recorded_at TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        # Zaman serisi trendi (günlük/haftalık/aylık/yıllık)
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS time_series (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                keyword TEXT NOT NULL,
                category TEXT,
                metric_type TEXT DEFAULT 'demand',  -- demand, competition, volume
                value REAL DEFAULT 0,
                time_period TEXT DEFAULT 'daily',  -- daily, weekly, monthly, yearly
                date TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        # Niş bazlı analiz sonuçları
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS niche_analysis (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                niche_name TEXT NOT NULL,
                category TEXT,
                avg_demand REAL DEFAULT 0,
                avg_competition REAL DEFAULT 0,
                avg_opportunity REAL DEFAULT 0,
                product_count INTEGER DEFAULT 0,
                keyword_count INTEGER DEFAULT 0,
                best_opportunity TEXT,
                analyzed_at TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        self.conn.commit()

    # ---------------- Products ----------------

    def upsert_product(self, data: Dict[str, Any]) -> None:
        cur = self.conn.cursor()
        cur.execute(
            """
            INSERT INTO products (
                listing_id, title, shop_name, category, price, currency,
                url, image_url, demand_score, competition_score,
                opportunity_score, is_pod, is_digital, scraped_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(listing_id) DO UPDATE SET
                title=excluded.title,
                shop_name=excluded.shop_name,
                category=excluded.category,
                price=excluded.price,
                currency=excluded.currency,
                url=excluded.url,
                image_url=excluded.image_url,
                demand_score=excluded.demand_score,
                competition_score=excluded.competition_score,
                opportunity_score=excluded.opportunity_score,
                is_pod=excluded.is_pod,
                is_digital=excluded.is_digital,
                scraped_at=excluded.scraped_at
            """,
            (
                data.get("listing_id"),
                data.get("title"),
                data.get("shop_name"),
                data.get("category"),
                data.get("price"),
                data.get("currency", "USD"),
                data.get("url"),
                data.get("image_url"),
                data.get("demand_score", 0),
                data.get("competition_score", 0),
                data.get("opportunity_score", 0),
                int(data.get("is_pod", 0)),
                int(data.get("is_digital", 0)),
                data.get("scraped_at", datetime.utcnow().isoformat()),
            ),
        )
        self.conn.commit()

    def get_products(
        self,
        limit: int = 100,
        category: Optional[str] = None,
        min_opportunity: float = 0,
        days: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        cur = self.conn.cursor()
        query = "SELECT * FROM products WHERE opportunity_score >= ?"
        params: List[Any] = [min_opportunity]

        if category:
            query += " AND category = ?"
            params.append(category)

        if days:
            cutoff = (datetime.utcnow() - timedelta(days=days)).isoformat()
            query += " AND scraped_at >= ?"
            params.append(cutoff)

        query += " ORDER BY opportunity_score DESC LIMIT ?"
        params.append(limit)

        cur.execute(query, params)
        return [dict(row) for row in cur.fetchall()]

    def get_product_count(self, days: Optional[int] = None) -> int:
        cur = self.conn.cursor()
        query = "SELECT COUNT(*) as c FROM products"
        params: List[Any] = []
        if days:
            cutoff = (datetime.utcnow() - timedelta(days=days)).isoformat()
            query += " WHERE scraped_at >= ?"
            params.append(cutoff)
        cur.execute(query, params)
        return cur.fetchone()["c"]

    # ---------------- Keywords ----------------

    def upsert_keyword(self, data: Dict[str, Any]) -> None:
        cur = self.conn.cursor()
        cur.execute(
            """
            INSERT INTO keywords (
                keyword, search_volume, competition_level,
                trend_score, category, scraped_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(keyword) DO UPDATE SET
                search_volume=excluded.search_volume,
                competition_level=excluded.competition_level,
                trend_score=excluded.trend_score,
                category=excluded.category,
                scraped_at=excluded.scraped_at
            """,
            (
                data.get("keyword"),
                data.get("search_volume", 0),
                data.get("competition_level", "medium"),
                data.get("trend_score", 0),
                data.get("category"),
                data.get("scraped_at", datetime.utcnow().isoformat()),
            ),
        )
        self.conn.commit()

    def get_keywords(
        self,
        limit: int = 100,
        min_volume: int = 0,
        category: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        cur = self.conn.cursor()
        query = "SELECT * FROM keywords WHERE search_volume >= ?"
        params: List[Any] = [min_volume]

        if category:
            query += " AND category = ?"
            params.append(category)

        query += " ORDER BY search_volume DESC LIMIT ?"
        params.append(limit)

        cur.execute(query, params)
        return [dict(row) for row in cur.fetchall()]

    # ---------------- Daily Summary ----------------

    def upsert_daily_summary(self, data: Dict[str, Any]) -> None:
        cur = self.conn.cursor()
        cur.execute(
            """
            INSERT INTO daily_summary (date, total_products, avg_demand, top_opportunity)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(date) DO UPDATE SET
                total_products=excluded.total_products,
                avg_demand=excluded.avg_demand,
                top_opportunity=excluded.top_opportunity
            """,
            (
                data.get("date"),
                data.get("total_products", 0),
                data.get("avg_demand", 0),
                data.get("top_opportunity", ""),
            ),
        )
        self.conn.commit()

    def get_daily_summaries(self, days: int = 30) -> List[Dict[str, Any]]:
        cur = self.conn.cursor()
        cur.execute(
            "SELECT * FROM daily_summary ORDER BY date DESC LIMIT ?",
            (days,),
        )
        return [dict(row) for row in cur.fetchall()]

    # ---------------- Stats ----------------

    def get_stats(self) -> Dict[str, Any]:
        cur = self.conn.cursor()

        cur.execute("SELECT COUNT(*) as c FROM products")
        total_products = cur.fetchone()["c"]

        cur.execute("SELECT COUNT(*) as c FROM keywords")
        total_keywords = cur.fetchone()["c"]

        cur.execute("SELECT AVG(demand_score) as avg FROM products")
        avg_demand = cur.fetchone()["avg"] or 0

        cur.execute(
            "SELECT * FROM products ORDER BY opportunity_score DESC LIMIT 5"
        )
        top_opportunities = [dict(r) for r in cur.fetchall()]

        cur.execute(
            "SELECT * FROM keywords ORDER BY search_volume DESC LIMIT 10"
        )
        top_keywords = [dict(r) for r in cur.fetchall()]

        return {
            "total_products": total_products,
            "total_keywords": total_keywords,
            "avg_demand": round(avg_demand, 2),
            "top_opportunities": top_opportunities,
            "top_keywords": top_keywords,
        }

    # ---------------- Search Trends (Kullanıcı Arama Davranışı) ----------------

    def upsert_search_trend(self, data: Dict[str, Any]) -> None:
        cur = self.conn.cursor()
        cur.execute(
            """
            INSERT INTO search_trends (
                keyword, search_type, category, search_volume,
                competition_level, demand_level, opportunity_score,
                time_period, recorded_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data.get("keyword"),
                data.get("search_type", "broad"),
                data.get("category"),
                data.get("search_volume", 0),
                data.get("competition_level", "medium"),
                data.get("demand_level", "medium"),
                data.get("opportunity_score", 0),
                data.get("time_period", "daily"),
                data.get("recorded_at", datetime.utcnow().isoformat()),
            ),
        )
        self.conn.commit()

    def get_search_trends(
        self,
        time_period: str = "daily",
        category: Optional[str] = None,
        min_opportunity: float = 0,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        cur = self.conn.cursor()
        query = (
            "SELECT * FROM search_trends WHERE time_period = ? "
            "AND opportunity_score >= ?"
        )
        params: List[Any] = [time_period, min_opportunity]

        if category:
            query += " AND category = ?"
            params.append(category)

        query += " ORDER BY opportunity_score DESC LIMIT ?"
        params.append(limit)

        cur.execute(query, params)
        return [dict(row) for row in cur.fetchall()]

    # ---------------- Time Series (Günlük/Haftalık/Aylık/Yıllık) ----------------

    def upsert_time_series(self, data: Dict[str, Any]) -> None:
        cur = self.conn.cursor()
        cur.execute(
            """
            INSERT INTO time_series (
                keyword, category, metric_type, value,
                time_period, date
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                data.get("keyword"),
                data.get("category"),
                data.get("metric_type", "demand"),
                data.get("value", 0),
                data.get("time_period", "daily"),
                data.get("date", datetime.utcnow().strftime("%Y-%m-%d")),
            ),
        )
        self.conn.commit()

    def get_time_series(
        self,
        keyword: Optional[str] = None,
        category: Optional[str] = None,
        time_period: str = "daily",
        metric_type: str = "demand",
        days: int = 30,
    ) -> List[Dict[str, Any]]:
        cur = self.conn.cursor()
        query = (
            "SELECT * FROM time_series WHERE time_period = ? "
            "AND metric_type = ? AND date >= date('now', ? || ' days')"
        )
        params: List[Any] = [time_period, metric_type, f"-{days}"]

        if keyword:
            query += " AND keyword = ?"
            params.append(keyword)

        if category:
            query += " AND category = ?"
            params.append(category)

        query += " ORDER BY date ASC"
        cur.execute(query, params)
        return [dict(row) for row in cur.fetchall()]

    # ---------------- Niche Analysis ----------------

    def upsert_niche_analysis(self, data: Dict[str, Any]) -> None:
        cur = self.conn.cursor()
        cur.execute(
            """
            INSERT INTO niche_analysis (
                niche_name, category, avg_demand, avg_competition,
                avg_opportunity, product_count, keyword_count,
                best_opportunity, analyzed_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data.get("niche_name"),
                data.get("category"),
                data.get("avg_demand", 0),
                data.get("avg_competition", 0),
                data.get("avg_opportunity", 0),
                data.get("product_count", 0),
                data.get("keyword_count", 0),
                data.get("best_opportunity", ""),
                data.get("analyzed_at", datetime.utcnow().isoformat()),
            ),
        )
        self.conn.commit()

    def get_niche_analyses(
        self, min_opportunity: float = 0, limit: int = 50
    ) -> List[Dict[str, Any]]:
        cur = self.conn.cursor()
        cur.execute(
            """
            SELECT * FROM niche_analysis
            WHERE avg_opportunity >= ?
            ORDER BY avg_opportunity DESC LIMIT ?
            """,
            (min_opportunity, limit),
        )
        return [dict(row) for row in cur.fetchall()]

    # ---------------- Low Competition + High Demand (Altın Fırsat) ----------------

    def get_low_competition_high_demand(
        self,
        time_period: str = "daily",
        min_demand: float = 60,
        max_competition: float = 50,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Düşük rekabetli ama yüksek talepli ürün/kelimeleri döndürür."""
        cur = self.conn.cursor()

        # Ürünlerden
        cur.execute(
            """
            SELECT *, 'product' as source FROM products
            WHERE demand_score >= ? AND competition_score <= ?
            ORDER BY opportunity_score DESC LIMIT ?
            """,
            (min_demand, max_competition, limit // 2),
        )
        products = [dict(r) for r in cur.fetchall()]

        # Kelimelerden (düşük competition_level, yüksek search_volume)
        cur.execute(
            """
            SELECT *, 'keyword' as source FROM keywords
            WHERE competition_level = 'low' AND search_volume >= ?
            ORDER BY search_volume DESC LIMIT ?
            """,
            (1000, limit // 2),
        )
        keywords = [dict(r) for r in cur.fetchall()]

        return products + keywords

    # ---------------- Stats Genişletilmiş ----------------

    def get_stats(self) -> Dict[str, Any]:
        cur = self.conn.cursor()

        cur.execute("SELECT COUNT(*) as c FROM products")
        total_products = cur.fetchone()["c"]

        cur.execute("SELECT COUNT(*) as c FROM keywords")
        total_keywords = cur.fetchone()["c"]

        cur.execute("SELECT AVG(demand_score) as avg FROM products")
        avg_demand = cur.fetchone()["avg"] or 0

        cur.execute(
            "SELECT * FROM products ORDER BY opportunity_score DESC LIMIT 5"
        )
        top_opportunities = [dict(r) for r in cur.fetchall()]

        cur.execute(
            "SELECT * FROM keywords ORDER BY search_volume DESC LIMIT 10"
        )
        top_keywords = [dict(r) for r in cur.fetchall()]

        # Düşük rekabet + yüksek istek sayısı
        cur.execute(
            """
            SELECT COUNT(*) as c FROM products
            WHERE demand_score >= 60 AND competition_score <= 50
            """
        )
        golden_opportunities = cur.fetchone()["c"]

        return {
            "total_products": total_products,
            "total_keywords": total_keywords,
            "avg_demand": round(avg_demand, 2),
            "golden_opportunities": golden_opportunities,
            "top_opportunities": top_opportunities,
            "top_keywords": top_keywords,
        }

    def close(self):
        self.conn.close()