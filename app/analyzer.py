from typing import List, Dict, Any
from datetime import datetime


class Analyzer:
    """Ürün ve kelime verilerinden talep, rekabet ve fırsat skorlarını hesaplar."""

    def __init__(self):
        pass

    # ------------------------------------------------------------------ #
    # Ürün analizi
    # ------------------------------------------------------------------ #
    def analyze_products(
        self, products: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        analyzed: List[Dict[str, Any]] = []
        for p in products:
            demand = self._calc_demand_score(p)
            competition = self._calc_competition_score(p)
            opportunity = round(demand / (competition + 1), 2)

            analyzed.append(
                {
                    **p,
                    "demand_score": demand,
                    "competition_score": competition,
                    "opportunity_score": opportunity,
                    "scraped_at": datetime.utcnow().isoformat(),
                }
            )
        analyzed.sort(key=lambda x: x["opportunity_score"], reverse=True)
        return analyzed

    def _calc_demand_score(self, product: Dict[str, Any]) -> float:
        """Talep skoru: fiyat aralığı, kategori popülerliği vb. üzerinden 0-100."""
        price = product.get("price", 0) or 0
        # POD/dijital ürünler daha yüksek talep skoruna sahip
        bonus = 10 if (product.get("is_pod") or product.get("is_digital")) else 0
        # Fiyat aralığı ipucu: çok pahalı ürünlerde talep daha düşük olabilir
        price_score = max(0, 100 - min(price, 100))
        return round(min(100, price_score * 0.6 + bonus * 0.4), 2)

    def _calc_competition_score(self, product: Dict[str, Any]) -> float:
        """Rekabet skoru: kategoriye göre sabit bir tahmin (0-100, yüksek = çok rekabet)."""
        cat = product.get("category", "")
        high_comp = {"t-shirts", "mugs", "posters"}
        if cat in high_comp:
            return round(random_competition(70, 95), 2)
        if cat in {"digital-planners", "resume-templates"}:
            return round(random_competition(40, 70), 2)
        return round(random_competition(30, 60), 2)

    # ------------------------------------------------------------------ #
    # Kelime analizi
    # ------------------------------------------------------------------ #
    def analyze_keywords(
        self, keywords: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        for kw in keywords:
            volume = kw.get("search_volume", 0)
            comp = kw.get("competition_level", "medium")
            comp_factor = {"low": 1.0, "medium": 0.6, "high": 0.3}.get(comp, 0.6)
            trend = kw.get("trend_score", 50)
            # Fırsat = volumen * trend / rekabet
            kw["opportunity_score"] = round(volume * trend * comp_factor / 1000, 2)
        keywords.sort(key=lambda x: x["opportunity_score"], reverse=True)
        return keywords

    # ------------------------------------------------------------------ #
    # Özet
    # ------------------------------------------------------------------ #
    def summary(self, products: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not products:
            return {
                "total": 0,
                "avg_demand": 0,
                "avg_competition": 0,
                "top_opportunity": None,
            }
        avg_demand = round(
            sum(p.get("demand_score", 0) for p in products) / len(products), 2
        )
        avg_comp = round(
            sum(p.get("competition_score", 0) for p in products) / len(products), 2
        )
        top = max(products, key=lambda x: x.get("opportunity_score", 0))
        return {
            "total": len(products),
            "avg_demand": avg_demand,
            "avg_competition": avg_comp,
            "top_opportunity": top,
        }


def random_competition(lo: float, hi: float) -> float:
    import random

    return round(random.uniform(lo, hi), 2)