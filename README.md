# 🛍️ Etsy AI Product & Keyword Tracker

Etsy'de günlük / haftalık / aylık bazda **POD (Print on Demand)** ve dijital ürün taleplerini, kilit kelime (keyword) arama hacimlerini analiz eden ve **rekabet az ama talep çok** olan ürün fırsatlarını tespit eden yapay zeka destekli bir entegrasyon sistemidir.

## ✨ Özellikler

| Özellik | Açıklama |
|---------|----------|
| 📊 Ürün Talep Analizi | POD ve dijital ürünlerin günlük/haftalık/aylık talep trendleri |
| 🔑 Kilit Kelime Takibi | İnsanların Etsy'de ne aradığını kelime bazında takip |
| ⚖️ Talep / Rekabet Oranı | Talep yüksek, rekabet düşük olan "altın fırsat" ürünlerin tespiti |
| 🤖 Yapay Zeka Önerileri | GPT tabanlı ürün ve niche öneri motoru |
| ⏰ Zamanlanmış Tarama | Günlük, haftalık, aylık otomatik veri toplama |
| 📈 Web Dashboard | Flask tabanlı görsel analiz paneli |
| 📄 Raporlama | CSV ve PDF rapor export |
| 🔗 GitHub Entegrasyonu | Verilerin GitHub repo üzerinde versiyonlanıp görüntülenmesi |

## 📂 Proje Yapısı

```
etsy-ai-tracker/
├── app/
│   ├── __init__.py
│   ├── config.py          # Ayarlar ve API anahtarları
│   ├── database.py        # SQLite veritabanı katmanı
│   ├── scraper.py         # Etsy scraping + Open API entegrasyonu
│   ├── analyzer.py        # Talep, rekabet ve fırsat analizi
│   ├── ai_engine.py       # Yapay zeka ürün/niche önerileri
│   ├── scheduler.py       # Günlük/haftalık/aylık otomatik tarama
│   └── dashboard.py       # Flask web arayüzü
├── data/                  # SQLite veritabanı ve exports
├── exports/               # CSV / PDF raporları
├── logs/                  # Kayıt dosyaları
├── main.py                # Uygulama giriş noktası
├── requirements.txt       # Python bağımlılıkları
├── .env.example           # Ortam değişkenleri örneği
├── docker-compose.yml     # İsteğe bağlı konteyner
└── README.md
```

## 🚀 Kurulum

### 1. Gereksinimler
Python 3.10+ ve pip kurulu olmalı.

### 2. Bağımlılıkları yükle
```bash
cd D:\etsy-ai-tracker
pip install -r requirements.txt
```

### 3. Ortam değişkenlerini ayarla
`.env.example` dosyasını kopyalayıp `.env` olarak kaydet ve kendi anahtarlarını gir:

```bash
copy .env.example .env
```

Doldurman gerekenler:
- `ETSY_API_KEY` – Etsy Open API v3 anahtarı (opsiyonel, scraping için zorunlu değil)
- `OPENAI_API_KEY` – Yapay zeka önerileri için OpenAI anahtarı (opsiyonel)
- `SECRET_KEY` – Flask session anahtarı

### 4. Çalıştır
```bash
python main.py
```

Dashboard `http://localhost:5000` adresinde açılacaktır.

## 🧠 Yapay Zeka Analiz Mantığı

Sistem her çalıştırmada şu adımları izler:

1. **Veri Toplama**: Etsy'den trend POD/dijital ürün ve kilit kelime verileri çekilir
2. **Talep Skoru**: Her ürün/kelime için günlük/haftalık/aylık talep skoru hesaplanır (0-100)
3. **Rekabet Skoru**: Aynı kategorideki aktif listing sayısı ve inceleme yoğunluğundan rekabet skoru çıkarıldır
4. **Fırsat Oranı** = `Talep Skoru / (Rekabet Skoru + 1)` – Yüksek olanlar "altın fırsat" olarak işaretlenir
5. **AI Önerisi**: GPT, düşük rekabetli yüksek talepli fırsatları değerlendirir ve ürün başlığı, açıklama, etiket önerisi üretir

## 📈 Dashboard Kullanımı

- **Ana Sayfa**: Günlük özet, en çok talep görülen ürünler, en popüler kilit kelimeler
- **Ürün Analizi**: Kategori bazlı talep/rekabet grafikleri, fırsat scoring
- **Kelime Analizi**: Arama hacmi trendi, ilgili kelime önerileri
- **Raporlar**: CSV/PDF export ve otomatik e-posta (isteğe bağlı)

## 🔗 GitHub Entegrasyonu

Veriler SQLite'de tutulur ve istediğin zaman GitHub repo'una commit edilebilir:

```bash
git init
git add .
git commit -m "Etsy tracking data - $(date)"
git remote add origin <repo-url>
git push -u origin main
```

GitHub Actions ile de günde bir kez otomatik tarama kurabilirsin (`.github/workflows/daily.yml`).

## 📄 Lisans

MIT

---

**Not**: Etsy'nin web sitesi scraping koruması içerdiği için üretimde **Etsy Open API v3** anahtarı kullanman önerilir. Scraping modu geliştirme/test amacıyla tutulmuştur.