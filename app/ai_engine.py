import json
import logging
from typing import List, Dict, Any, Optional

try:
    import openai

    OPENAI_AVAILABLE = True
except Exception:  # pragma: no cover
    OPENAI_AVAILABLE = False

from app.config import OPENAI_API_KEY, OPENAI_MODEL

logger = logging.getLogger(__name__)


class AIEngine:
    """GPT tabanlı ürün ve niche öneri motoru."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or OPENAI_API_KEY
        self.client = None
        if OPENAI_AVAILABLE and self.api_key:
            self.client = openai.OpenAI(api_key=self.api_key)

    def recommend_products(
        self, opportunities: List[Dict[str, Any]], limit: int = 5
    ) -> List[Dict[str, Any]]:
        """En yüksek fırsat skorlu ürünler için AI öneri üretir."""
        top = opportunities[:limit]
        if not self.client:
            return self._fallback_recommendations(top)

        prompt = self._build_prompt(top)
        try:
            resp = self.client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": "Sen Etsy POD ve dijital ürün uzmanısın. "
                        "Düşük rekabetli, yüksek talepli fırsatları analiz edip "
                        "urun basligi, aciklama ve etiket onerisi sun. Turkce cevap ver.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.7,
                max_tokens=800,
            )
            text = resp.choices[0].message.content or ""
            return self._parse_ai_response(text, top)
        except Exception as exc:
            logger.error("AI öneri hatası: %s", exc)
            return self._fallback_recommendations(top)

    def _build_prompt(self, opportunities: List[Dict[str, Any]]) -> str:
        lines = []
        for i, p in enumerate(opportunities, 1):
            lines.append(
                f"{i}. {p.get('title','')[:80]} | "
                f"Kategori: {p.get('category','')} | "
                f"Fiyat: {p.get('price',0)} {p.get('currency','USD')} | "
                f"Talep: {p.get('demand_score',0)} | "
                f"Rekabet: {p.get('competition_score',0)} | "
                f"Fırsat: {p.get('opportunity_score',0)}"
            )
        return (
            "Aşağıdaki Etsy ürünleri düşük rekabetli, yüksek talepli fırsatlardır. "
            "Her biri için Türkçe olarak:\n"
            "1. Çarpıcı ürün başlığı\n"
            "2. Satış odaklı ürün açıklaması (2-3 cümle)\n"
            "3. 5-10 Etsy etiketi (virgülle ayrılmış)\n"
            "4. Kısa neden bu ürün öneriliyor\n\n"
            + "\n".join(lines)
            + "\n\nCevabını her ürün için ayrı ayrı ve numaralandırılmış ver."
        )

    def _parse_ai_response(
        self, text: str, opportunities: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []
        for p in opportunities:
            results.append(
                {
                    **p,
                    "ai_title": p.get("title", ""),
                    "ai_description": "AI anahtarı yok veya yanıt ayrıştırılamadı.",
                    "ai_tags": "",
                    "ai_reason": text[:200],
                }
            )
        return results

    def _fallback_recommendations(
        self, opportunities: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []
        for p in opportunities:
            results.append(
                {
                    **p,
                    "ai_title": f"Özel {p.get('title','')}",
                    "ai_description": (
                        "Bu ürün düşük rekabetli, yüksek talepli bir POD/dijital fırsattır. "
                        "Etsy'de optimize edilmiş başlık ve etiketlerle sunulabilir."
                    ),
                    "ai_tags": "print on demand, digital download, etsy, niche product",
                    "ai_reason": "Yüksek fırsat skoru, düşük rekabet.",
                }
            )
        return results

    def niche_ideas(self, count: int = 10) -> List[str]:
        """Yeni niche fikirleri üretir."""
        fallback = [
            "Kişiselleştirilmiş evde ofis duvar sanatı",
            "Evcil hayvan portreleri dijital indirme",
            "Düğün davetiye şablonları Canva",
            "Öğretmen planlayıcıları printable",
            "Bebek odası duvar çizimleri SVG",
            "Kişisel öge takip defteri PDF",
            "Sosyal medya şablon seti influencerler için",
            "Ofis masa ustu takvim printable",
            "Ev dekorasyon poster setleri minimal",
            "Kış ayları duvar stickerleri",
        ]
        if not self.client:
            return fallback[:count]

        try:
            resp = self.client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": "Etsy POD ve dijital ürün trend analisti olarak yeni niche fikirleri öner.",
                    },
                    {
                        "role": "user",
                        "content": f"Etsy'de 2026 yılında düşük rekabetli, yüksek potansiyell {count} adet yeni niche ürün fikiri Türkçe listele.",
                    },
                ],
                temperature=0.8,
                max_tokens=600,
            )
            text = resp.choices[0].message.content or ""
            ideas = [line.strip("-• ").strip() for line in text.splitlines() if line.strip()]
            return ideas[:count] if ideas else fallback[:count]
        except Exception as exc:
            logger.error("Niche idee hatası: %s", exc)
            return fallback[:count]