import json
import logging
from typing import List, Dict, Any, Optional

import requests

from app.config import (
    OPENAI_API_KEY,
    OPENAI_MODEL,
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
)

logger = logging.getLogger(__name__)


class AIEngine:
    """Yapay zeka destekli ürün ve niche öneri motoru.

    Öncelik sırası:
      1. Ollama (yerel, 100% ücretsiz)
      2. OpenAI (API anahtarı gerektirir)
      3. Fallback (kural tabanlı, her zaman çalışır)
    """

    def __init__(
        self,
        openai_api_key: Optional[str] = None,
        ollama_base_url: Optional[str] = None,
        ollama_model: Optional[str] = None,
        openai_model: Optional[str] = None,
    ):
        self.openai_api_key = openai_api_key or OPENAI_API_KEY
        self.openai_model = openai_model or OPENAI_MODEL
        self.ollama_base_url = (ollama_base_url or OLLAMA_BASE_URL).rstrip("/")
        self.ollama_model = ollama_model or OLLAMA_MODEL

        # Hangi motoru kullanacağımı belirle
        self.use_ollama = self._check_ollama()
        self.use_openai = bool(self.openai_api_key) and not self.use_ollama

        logger.info(
            "AI Engine başlatıldı: ollama=%s, openai=%s",
            self.use_ollama,
            self.use_openai,
        )

    def _check_ollama(self) -> bool:
        """Ollama sunucusunun çalışıp çalışmadığını ve modelin varlığını kontrol eder."""
        try:
            resp = requests.get(
                f"{self.ollama_base_url}/api/tags", timeout=5
            )
            if resp.status_code == 200:
                models = [m.get("name", "") for m in resp.json().get("models", [])]
                return any(self.ollama_model in m for m in models)
        except Exception as exc:
            logger.debug("Ollama erişilemiyor: %s", exc)
        return False

    # ------------------------------------------------------------------ #
    # Ürün önerileri
    # ------------------------------------------------------------------ #
    def recommend_products(
        self, opportunities: List[Dict[str, Any]], limit: int = 5
    ) -> List[Dict[str, Any]]:
        top = opportunities[:limit]
        if not top:
            return []

        if self.use_ollama:
            return self._ollama_recommendations(top)
        if self.use_openai:
            return self._openai_recommendations(top)
        return self._fallback_recommendations(top)

    def _ollama_recommendations(
        self, opportunities: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []
        for p in opportunities:
            prompt = self._build_single_prompt(p)
            try:
                resp = requests.post(
                    f"{self.ollama_base_url}/api/generate",
                    json={
                        "model": self.ollama_model,
                        "prompt": prompt,
                        "stream": False,
                        "temperature": 0.7,
                    },
                    timeout=120,
                )
                resp.raise_for_status()
                text = resp.json().get("response", "")
            except Exception as exc:
                logger.error("Ollama istek hatası: %s", exc)
                text = ""

            parsed = self._parse_ai_response(text, p)
            # _parse_ai_response zaten tek öğeli bir liste döndürür
            if parsed:
                results.append(parsed[0])
        return results

    def _openai_recommendations(
        self, opportunities: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        try:
            from openai import OpenAI

            client = OpenAI(api_key=self.openai_api_key)
        except Exception as exc:  # pragma: no cover
            logger.error("OpenAI import hatası: %s", exc)
            return self._fallback_recommendations(opportunities)

        prompt = self._build_prompt(opportunities)
        try:
            resp = client.chat.completions.create(
                model=self.openai_model,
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
        except Exception as exc:
            logger.error("OpenAI öneri hatası: %s", exc)
            return self._fallback_recommendations(opportunities)

        return self._parse_ai_response(text, opportunities)

    def _build_single_prompt(self, p: Dict[str, Any]) -> str:
        return (
            f"Aşağıdaki Etsy ürünü düşük rekabetli, yüksek talepli bir fırsattır. "
            f"Türkçe olarak şunları ver:\n"
            f"1. Çarpıcı ürün başlığı\n"
            f"2. Satış odaklı ürün açıklaması (2-3 cümle)\n"
            f"3. 5-10 Etsy etiketi (virgülle ayrılmış)\n"
            f"4. Kısa neden bu ürün öneriliyor\n\n"
            f"Ürün: {p.get('title','')} | Kategori: {p.get('category','')} | "
            f"Fiyat: {p.get('price',0)} {p.get('currency','USD')} | "
            f"Talep: {p.get('demand_score',0)} | Rekabet: {p.get('competition_score',0)} | "
            f"Fırsat: {p.get('opportunity_score',0)}\n\n"
            f"Cevabını sade ve Türkçe yaz."
        )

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
        self, text: str, opportunities: Any
    ) -> List[Dict[str, Any]]:
        """AI yanıtını ürün verileriyle birleştirir."""
        if isinstance(opportunities, dict):
            opportunities = [opportunities]

        results: List[Dict[str, Any]] = []
        for p in opportunities:
            results.append(
                {
                    **p,
                    "ai_title": p.get("title", ""),
                    "ai_description": text[:400] if text else "AI yanıtı alınamadı.",
                    "ai_tags": "",
                    "ai_reason": text[:200] if text else "Yüksek fırsat skoru, düşük rekabet.",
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

    # ------------------------------------------------------------------ #
    # Niche fikirleri
    # ------------------------------------------------------------------ #
    def niche_ideas(self, count: int = 10) -> List[str]:
        fallback = [
            "Kişiselleştirilmiş evde ofis duvar sanatı",
            "Evcil hayvan portreleri dijital indirme",
            "Düğün davetiye şablonları Canva",
            "Öğretmen planlayıcıları printable",
            "Bebek odası duvar çizimleri SVG",
            "Kişisel öge takip defteri PDF",
            "Sosyal medya şablon seti influencerler için",
            "Ofis masa üstü takvim printable",
            "Ev dekorasyon poster setleri minimal",
            "Kış ayları duvar stickerleri",
        ]

        if self.use_ollama:
            try:
                prompt = (
                    f"Etsy'de 2026 yılında düşük rekabetli, yüksek potansiyell {count} adet "
                    f"yeni niche ürün fikiri Türkçe listele. Her fikiri yeni bir satıra yaz."
                )
                resp = requests.post(
                    f"{self.ollama_base_url}/api/generate",
                    json={
                        "model": self.ollama_model,
                        "prompt": prompt,
                        "stream": False,
                        "temperature": 0.8,
                    },
                    timeout=120,
                )
                resp.raise_for_status()
                text = resp.json().get("response", "")
                ideas = [
                    line.strip("-• ").strip()
                    for line in text.splitlines()
                    if line.strip()
                ]
                if ideas:
                    return ideas[:count]
            except Exception as exc:
                logger.error("Ollama niche idee hatası: %s", exc)

        if self.use_openai:
            try:
                from openai import OpenAI

                client = OpenAI(api_key=self.openai_api_key)
                resp = client.chat.completions.create(
                    model=self.openai_model,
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
                ideas = [
                    line.strip("-• ").strip()
                    for line in text.splitlines()
                    if line.strip()
                ]
                if ideas:
                    return ideas[:count]
            except Exception as exc:
                logger.error("OpenAI niche idee hatası: %s", exc)

        return fallback[:count]