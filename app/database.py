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

    def close(self):
        self.conn.close()