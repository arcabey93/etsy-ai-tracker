from flask import Flask, render_template_string, jsonify, request
from app.database import Database
from app.scheduler import Scheduler
from app.config import DEBUG, SECRET_KEY

app = Flask(__name__)
app.secret_key = SECRET_KEY

db = Database()
scheduler = Scheduler(db)

# ---------------------------------------------------------------------- #
# HTML Şablonları
# ---------------------------------------------------------------------- #
BASE_CSS = """
<style>
  body{font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial;background:#f5f7fa;color:#111;margin:0;padding:20px}
  .container{max-width:1400px;margin:0 auto}
  h1{font-size:1.5rem;margin-bottom:.5rem;color:#2d3748}
  h2{font-size:1.15rem;margin-top:1.5rem;margin-bottom:.5rem;color:#4a5568}
  .nav{display:flex;gap:8px;margin-bottom:20px;flex-wrap:wrap}
  .nav a{padding:8px 14px;background:#fff;color:#2b6cb0;text-decoration:none;border-radius:6px;border:1px solid #e2e8f0;font-size:.9rem}
  .nav a:hover{background:#ebf4ff}
  .nav a.active{background:#2b6cb0;color:#fff;border-color:#2b6cb0}
  .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px;margin-bottom:24px}
  .card{background:#fff;border-radius:12px;padding:16px;box-shadow:0 2px 6px rgba(0,0,0,.06)}
  .card h2{font-size:.95rem;margin:0 0 10px;color:#4a5568;text-transform:uppercase;letter-spacing:.05em}
  .big{font-size:2rem;font-weight:700;color:#2b6cb0}
  .green{color:#38a169}.red{color:#e53e3e}.yellow{color:#d69e2e}.blue{color:#2b6cb0}
  .muted{color:#718096;font-size:.85rem}
  table{width:100%;border-collapse:collapse;font-size:.9rem}
  th,td{text-align:left;padding:8px 10px;border-bottom:1px solid #e2e8f0}
  th{color:#718096;font-size:.8rem;text-transform:uppercase}
  tr:hover{background:#f8fafc}
  .badge{display:inline-block;padding:2px 8px;border-radius:12px;font-size:.75rem;font-weight:600}
  .badge-low{background:#c6f6d5;color:#2f855a}
  .badge-med{background:#feebc8;color:#c05621}
  .badge-high{background:#fed7d7;color:#c53030}
  .btn{background:#2b6cb0;color:#fff;border:none;padding:8px 14px;border-radius:6px;cursor:pointer}
  .btn:hover{background:#2c5282}
  .btn-secondary{background:#e2e8f0;color:#2d3748;margin-left:8px}
  .row{display:flex;gap:8px;align-items:center;margin-bottom:16px;flex-wrap:wrap}
  input[type=text],select{padding:8px;border:1px solid #cbd5e0;border-radius:6px;width:220px}
  .label{font-size:.8rem;color:#718096;margin-bottom:6px;display:block}
  .chip{display:inline-block;padding:4px 10px;border-radius:16px;font-size:.8rem;background:#edf2f7;color:#4a5568;margin-right:6px;margin-bottom:6px}
  .period-select{margin-bottom:16px}
  .gold-row{background:#f0fff4}
  .trend-up{color:#38a169;font-weight:600}
  .trend-down{color:#e53e3e;font-weight:600}
  .trend-stable{color:#718096;font-weight:600}
</style>
"""

NAV = """
<nav class="nav">
  <a href="/" class="{'active' if page=='index' else ''}">🏠 Ana Sayfa</a>
  <a href="/golden" class="{'active' if page=='golden' else ''}">🥇 Altın Fırsatlar</a>
  <a href="/search" class="{'active' if page=='search' else ''}">🔍 Arama Davranışı</a>
  <a href="/trends" class="{'active' if page=='trends' else ''}">📈 Trendler</a>
  <a href="/niches" class="{'active' if page=='niches' else ''}">🏷️ Nişler</a>
  <a href="/strategy" class="{'active' if page=='strategy' else ''}">🗺️ Yeni Mağaza Stratejisi</a>
</nav>
"""

INDEX_HTML = BASE_CSS + """
<!doctype html><html lang="tr"><head><meta charset="utf-8"><title>Etsy AI Tracker</title><meta name="viewport" content="width=device-width, initial-scale=1">""" + BASE_CSS.split("</style>")[1] if False else BASE_CSS + """
</head><body><div class="container">
""" + NAV + """
<h1>🛍️ Etsy AI Ürün &amp; Kilit Kelime Takip Paneli</h1>
<div class="row">
  <button class="btn" onclick="refresh()">Şimdi Taramayı Çalıştır</button>
  <button class="btn btn-secondary" onclick="loadStats()">İstatistikleri Yükle</button>
  <span class="muted" id="status"></span>
</div>

<div class="grid">
  <div class="card">
    <h2>Toplam Ürün</h2><div class="big" id="stat-products">-</div><div class="muted">Kayıtlı listing sayısı</div>
  </div>
  <div class="card">
    <h2>Toplam Kilit Kelime</h2><div class="big" id="stat-keywords">-</div><div class="muted">Takip edilen arama terimi</div>
  </div>
  <div class="card">
    <h2>Altın Fırsatlar</h2><div class="big green" id="stat-golden">-</div><div class="muted">Düşük rekabet + yüksek talep</div>
  </div>
  <div class="card">
    <h2>Ortalama Talep</h2><div class="big" id="stat-demand">-</div><div class="muted">0-100 arası ortalama</div>
  </div>
</div>

<div class="card">
  <h2>📈 En Yüksek Fırsat Skorlu Ürünler</h2>
  <table id="products-table"><thead><tr><th>Başlık</th><th>Kategori</th><th>Fiyat</th><th>Talep</th><th>Rekabet</th><th>Fırsat</th></tr></thead><tbody></tbody></table>
</div>

<div class="card">
  <h2>🔑 En Çok Aranan Kilit Kelimeler</h2>
  <table id="keywords-table"><thead><tr><th>Kelime</th><th>Hacim</th><th>Rekabet</th><th>Trend</th><th>Fırsat</th></tr></thead><tbody></tbody></table>
</div>

<script>
async function loadStats(){
  try{
    const r=await fetch('/api/stats'); const d=await r.json();
    document.getElementById('stat-products').textContent=d.total_products||0;
    document.getElementById('stat-keywords').textContent=d.total_keywords||0;
    document.getElementById('stat-golden').textContent=d.golden_opportunities||0;
    document.getElementById('stat-demand').textContent=d.avg_demand||0;
    renderProducts(d.top_opportunities||[]);
  }catch(e){console.error(e);}
}
async function renderProducts(list){
  const tb=document.querySelector('#products-table tbody'); tb.innerHTML='';
  (list||[]).forEach(p=>{
    const tr=document.createElement('tr');
    tr.innerHTML=`<td>${p.title||'-'}</td><td>${p.category||'-'}</td><td>${p.price||0} ${p.currency||'USD'}</td><td>${p.demand_score||0}</td><td>${p.competition_score||0}</td><td><span class="badge badge-${p.opportunity_score>50?'low':p.opportunity_score>20?'med':'high'}">${p.opportunity_score||0}</span></td>`;
    tb.appendChild(tr);
  });
}
async function renderKeywords(list){
  const tb=document.querySelector('#keywords-table tbody'); tb.innerHTML='';
  (list||[]).forEach(k=>{
    const tr=document.createElement('tr');
    tr.innerHTML=`<td>${k.keyword||'-'}</td><td>${k.search_volume||0}</td><td><span class="badge badge-${k.competition_level==='low'?'low':k.competition_level==='medium'?'med':'high'}">${k.competition_level||'-'}</span></td><td>${k.trend_score||0}</td><td>${k.opportunity_score||0}</span></td>`;
    tb.appendChild(tr);
  });
}
async function refresh(){
  const st=document.getElementById('status'); st.textContent='Taranıyor...';
  try{
    const r=await fetch('/api/scan',{method:'POST'}); const d=await r.json();
    st.textContent='Tamamlandı: '+d.products_count+' ürün, '+d.keywords_count+' kelime, '+d.golden_opportunities+' altın fırsat';
    st.style.color='#38a169';
    loadStats();
  }catch(e){st.textContent='Hata: '+e;st.style.color='#e53e3e';}
}
async function loadKeywords(){
  try{
    const r=await fetch('/api/keywords?limit=15'); const d=await r.json();
    renderKeywords(d.keywords||[]);
  }catch(e){console.error(e);}
}
loadStats(); loadKeywords();
</script>
</body></html>
"""

# ---------------------------------------------------------------------- #
# Route'lar
# ---------------------------------------------------------------------- #
@app.route("/")
def index():
    return INDEX_HTML.replace("{'active' if page=='index' else ''}", "active")


@app.route("/api/stats")
def api_stats():
    return jsonify(db.get_stats())


@app.route("/api/products")
def api_products():
    limit = int(request.args.get("limit", 50))
    min_opp = float(request.args.get("min_opportunity", 0))
    return jsonify(db.get_products(limit=limit, min_opportunity=min_opp))


@app.route("/api/keywords")
def api_keywords():
    limit = int(request.args.get("limit", 50))
    return jsonify(db.get_keywords(limit=limit))


@app.route("/api/scan", methods=["POST"])
def api_scan():
    result = scheduler.run_once()
    return jsonify(
        {
            "ok": True,
            "products_count": result["products_count"],
            "keywords_count": result["keywords_count"],
            "golden_opportunities": result["golden_opportunities"],
            "summary": result["summary"],
        }
    )


@app.route("/api/ai-recommendations")
def api_ai_recommendations():
    products = db.get_products(limit=50)
    recs = scheduler.ai.recommend_products(products, limit=5)
    return jsonify(recs)


# ---------------------------------------------------------------------- #
# ALTIN FIRSAT SAYFASI
# ---------------------------------------------------------------------- #
GOLDEN_HTML = BASE_CSS + """
</head><body><div class="container">
""" + NAV.replace("{'active' if page=='golden' else ''}", "active") + """
<h1>🥇 Altın Fırsatlar — Düşük Rekabet + Yüksek Talep</h1>
<p class="muted">Talep yüksek (60+) ama rekabet düşük (≤50) olan ürün ve kelimeler. Yeni mağaza için ideal.</p>
<div class="row">
  <label class="label">Min Talep:</label>
  <input type="text" id="minDemand" value="60">
  <label class="label">Max Rekabet:</label>
  <input type="text" id="maxComp" value="50">
  <button class="btn" onclick="loadGolden()">Filtrele</button>
</div>
<div class="card">
  <h2>🛍️ Altın Ürünler</h2>
  <table id="golden-table"><thead><tr><th>Başlık</th><th>Kategori</th><th>Fiyat</th><th>Talep</th><th>Rekabet</th><th>Fırsat</th><th>Tür</th></tr></thead><tbody></tbody></table>
</div>
<div class="card">
  <h2>🔑 Altın Kelimeler</h2>
  <table id="golden-kw-table"><thead><tr><th>Kelime</th><th>Hacim</th><th>Rekabet</th><th>Talep</th><th>Fırsat</th></tr></thead><tbody></tbody></table>
</div>
<script>
async function loadGolden(){
  const md=document.getElementById('minDemand').value;
  const mc=document.getElementById('maxComp').value;
  try{
    const r=await fetch(`/api/golden?min_demand=${md}&max_competition=${mc}&limit=30`);
    const d=await r.json();
    renderGolden(d.products||[], d.keywords||[]);
  }catch(e){console.error(e);}
}
function renderGolden(products, keywords){
  const tb=document.querySelector('#golden-table tbody'); tb.innerHTML='';
  (products||[]).forEach(p=>{
    const tr=document.createElement('tr');
    tr.className='gold-row';
    tr.innerHTML=`<td>${p.title||'-'}</td><td>${p.category||'-'}</td><td>${p.price||0} ${p.currency||'USD'}</td><td class="green">${p.demand_score||0}</td><td class="green">${p.competition_score||0}</td><td class="blue">${p.opportunity_score||0}</td><td>Ürün</td>`;
    tb.appendChild(tr);
  });
  const ktb=document.querySelector('#golden-kw-table tbody'); ktb.innerHTML='';
  (keywords||[]).forEach(k=>{
    const tr=document.createElement('tr');
    tr.innerHTML=`<td>${k.keyword||'-'}</td><td>${k.search_volume||0}</td><td><span class="badge badge-low">${k.competition_level||'-'}</span></td><td>${k.demand_level||'-'}</td><td>${k.opportunity_score||0}</td>`;
    ktb.appendChild(tr);
  });
}
loadGolden();
</script>
</body></html>
"""

@app.route("/golden")
def golden():
    return GOLDEN_HTML


@app.route("/api/golden")
def api_golden():
    min_demand = float(request.args.get("min_demand", 60))
    max_comp = float(request.args.get("max_competition", 50))
    limit = int(request.args.get("limit", 30))
    golden = db.get_low_competition_high_demand(
        time_period="daily",
        min_demand=min_demand,
        max_competition=max_comp,
        limit=limit,
    )
    # Ürün ve kelimeyi ayır
    products = [g for g in golden if g.get("source") == "product"]
    keywords = [g for g in golden if g.get("source") == "keyword"]
    return jsonify({"products": products, "keywords": keywords})


# ---------------------------------------------------------------------- #
# ARAMA DAVRANIŞI SAYFASI
# ---------------------------------------------------------------------- #
SEARCH_HTML = BASE_CSS + """
</head><body><div class="container">
""" + NAV.replace("{'active' if page=='search' else ''}", "active") + """
<h1>🔍 Kullanıcı Arama Davranışı Analizi</h1>
<p class="muted">İnsanlar Etsy'de ne arıyor? Hangi kelime kombinasyonları düşük rekabetli ama yüksek istekli?</p>
<div class="row">
  <label class="label">Zaman Dilimi:</label>
  <select id="timePeriod"><option value="daily">Günlük</option><option value="weekly">Haftalık</option><option value="monthly">Aylık</option><option value="yearly">Yıllık</option></select>
  <label class="label">Min Fırsat:</label>
  <input type="text" id="minOpp" value="0">
  <button class="btn" onclick="loadSearch()">Yükle</button>
</div>
<div class="card">
  <h2>🔥 En İyi Arama Kelimeleri</h2>
  <table id="search-table"><thead><tr><th>Kelime</th><th>Kategori</th><th>Hacim</th><th>Rekabet</th><th>Talep</th><th>Fırsat</th><th>Tür</th></tr></thead><tbody></tbody></table>
</div>
<script>
async function loadSearch(){
  const tp=document.getElementById('timePeriod').value;
  const mo=document.getElementById('minOpp').value;
  try{
    const r=await fetch(`/api/search?time_period=${tp}&min_opportunity=${mo}&limit=50`);
    const d=await r.json();
    renderSearch(d.trends||[]);
  }catch(e){console.error(e);}
}
function renderSearch(list){
  const tb=document.querySelector('#search-table tbody'); tb.innerHTML='';
  (list||[]).forEach(k=>{
    const tr=document.createElement('tr');
    tr.innerHTML=`<td><strong>${k.keyword||'-'}</strong></td><td>${k.category||'-'}</td><td>${k.search_volume||0}</td><td><span class="badge badge-${k.competition_level==='low'?'low':k.competition_level==='medium'?'med':'high'}">${k.competition_level||'-'}</span></td><td>${k.demand_level||'-'}</td><td class="blue">${k.opportunity_score||0}</td><td>Kelime</td>`;
    tb.appendChild(tr);
  });
}
loadSearch();
</script>
</body></html>
"""

@app.route("/search")
def search():
    return SEARCH_HTML


@app.route("/api/search")
def api_search():
    time_period = request.args.get("time_period", "daily")
    min_opp = float(request.args.get("min_opportunity", 0))
    limit = int(request.args.get("limit", 50))
    trends = db.get_search_trends(
        time_period=time_period,
        min_opportunity=min_opp,
        limit=limit,
    )
    return jsonify({"trends": trends})


# ---------------------------------------------------------------------- #
# TREND SAYFASI (Günlük/Haftalık/Aylık/Yıllık)
# ---------------------------------------------------------------------- #
TRENDS_HTML = BASE_CSS + """
</head><body><div class="container">
""" + NAV.replace("{'active' if page=='trends' else ''}", "active") + """
<h1>📈 Zaman Bazlı Trend Analizi</h1>
<p class="muted">Günlük, haftalık, aylık ve yearly bazda talep, rekabet ve arama hacmi trendleri.</p>
<div class="period-select">
  <label class="label">Zaman Dilimi:</label>
  <select id="periodSelect">
    <option value="daily">Günlük</option>
    <option value="weekly">Haftalık</option>
    <option value="monthly">Aylık</option>
    <option value="yearly">Yıllık</option>
  </select>
  <label class="label" style="margin-left:16px">Gün Sayısı:</label>
  <input type="text" id="daysInput" value="30" style="width:80px">
  <button class="btn" onclick="loadTrend()">Yükle</button>
</div>
<div class="grid">
  <div class="card">
    <h2>Ortalama Talep</h2><div class="big" id="trend-demand">-</div><div class="muted" id="trend-demand-dir"></div>
  </div>
  <div class="card">
    <h2>Ortalama Rekabet</h2><div class="big" id="trend-comp">-</div><div class="muted" id="trend-comp-dir"></div>
  </div>
  <div class="card">
    <h2>Ortalama Arama Hacmi</h2><div class="big" id="trend-volume">-</div><div class="muted">Bu dilimde</div>
  </div>
</div>
<div class="card">
  <h2>📊 Tüm Zaman Dilimleri Karşılaştırması</h2>
  <table id="compare-table"><thead><tr><th>Dilim</th><th>Talep</th><th>Rekabet</th><th>Hacim</th><th>Yön</th></tr></thead><tbody></tbody></table>
</div>
<script>
async function loadTrend(){
  const pd=document.getElementById('periodSelect').value;
  const dy=document.getElementById('daysInput').value;
  try{
    const r=await fetch(`/api/trend?time_period=${pd}&days=${dy}`);
    const d=await r.json();
    document.getElementById('trend-demand').textContent=d.avg_demand||0;
    document.getElementById('trend-demand-dir').textContent=d.trend_direction||'stable';
    document.getElementById('trend-demand-dir').className='trend-'+(d.trend_direction||'stable');
    document.getElementById('trend-comp').textContent=d.avg_competition||0;
    document.getElementById('trend-volume').textContent=d.avg_search_volume||0;
    renderCompare(d.all_periods||{});
  }catch(e){console.error(e);}
}
async function renderCompare(all){
  const tb=document.querySelector('#compare-table tbody'); tb.innerHTML='';
  for(const [period, data] of Object.entries(all||{})){
    const tr=document.createElement('tr');
    tr.innerHTML=`<td>${period}</td><td>${data.avg_demand||0}</td><td>${data.avg_competition||0}</td><td>${data.avg_search_volume||0}</td><td class="trend-${data.trend_direction||'stable'}">${data.trend_direction||'stable'}</td>`;
    tb.appendChild(tr);
  }
}
loadTrend();
</script>
</body></html>
"""

@app.route("/trends")
def trends():
    return TRENDS_HTML


@app.route("/api/trend")
def api_trend():
    time_period = request.args.get("time_period", "daily")
    days = int(request.args.get("days", 30))
    summary = scheduler.trend.get_trend_summary(
        time_period=time_period, days=days
    )
    # Tüm dönemler karşılaştırması
    all_periods = {}
    for p in ["daily", "weekly", "monthly", "yearly"]:
        all_periods[p] = scheduler.trend.get_trend_summary(
            time_period=p, days=days
        )
    summary["all_periods"] = all_periods
    return jsonify(summary)


# ---------------------------------------------------------------------- #
# NİŞ SAYFASI
# ---------------------------------------------------------------------- #
NICHES_HTML = BASE_CSS + """
</head><body><div class="container">
""" + NAV.replace("{'active' if page=='niches' else ''}", "active") + """
<h1>🏷️ Niş Analizi — Tüm POD ve Dijital Kategoriler</h1>
<p class="muted">Hangi nişte talep yüksek, rekabet düşük? Yeni mağaza için en iyi nişleri gör.</p>
<div class="card">
  <h2>🏆 En İyi Nişler</h2>
  <table id="niches-table"><thead><tr><th>Niş</th><th>Tür</th><th>Ürün Sayısı</th><th>Ort. Talep</th><th>Ort. Rekabet</th><th>Ort. Fırsat</th><th>Altın Ürün</th></tr></thead><tbody></tbody></table>
</div>
<script>
async function loadNiches(){
  try{
    const r=await fetch('/api/niches?limit=20'); const d=await r.json();
    renderNiches(d.niches||[]);
  }catch(e){console.error(e);}
}
function renderNiches(list){
  const tb=document.querySelector('#niches-table tbody'); tb.innerHTML='';
  (list||[]).forEach(n=>{
    const tr=document.createElement('tr');
    tr.innerHTML=`<td><strong>${n.niche_name||'-'}</strong></td><td><span class="chip">${n.category||'-'}</span></td><td>${n.product_count||0}</td><td>${n.avg_demand||0}</td><td>${n.avg_competition||0}</td><td class="blue">${n.avg_opportunity||0}</td><td>${n.golden_count||0}</td>`;
    tb.appendChild(tr);
  });
}
loadNiches();
</script>
</body></html>
"""

@app.route("/niches")
def niches():
    return NICHES_HTML


@app.route("/api/niches")
def api_niches():
    limit = int(request.args.get("limit", 20))
    min_opp = float(request.args.get("min_opportunity", 0))
    niches = db.get_niche_analyses(min_opportunity=min_opp, limit=limit)
    return jsonify({"niches": niches})


# ---------------------------------------------------------------------- #
# YENİ MAĞAZA STRATEJİ SAYFASI
# ---------------------------------------------------------------------- #
STRATEGY_HTML = BASE_CSS + """
</head><body><div class="container">
""" + NAV.replace("{'active' if page=='strategy' else ''}", "active") + """
<h1>🗺️ Yeni Etsy Mağaza Stratejisi</h1>
<p class="muted">Yeni mağaza açarken hangi nişe, hangi ürüne, hangi günde odaklanmalısınız?</p>
<div class="grid">
  <div class="card">
    <h2>📋 30 Günlük Yol Haritası</h2>
    <div id="roadmap"></div>
  </div>
  <div class="card">
    <h2>🎯 En İyi Nişler</h2>
    <table id="top-niches"><thead><tr><th>Niş</th><th>Tür</th><th>Fırsat</th><th>Altın Ürün</th></tr></thead><tbody></tbody></table>
  </div>
</div>
<div class="card">
  <h2>🥇 Altın Kelimeler (Düşük Rekabet + Yüksek Talep)</h2>
  <table id="golden-kw"><thead><tr><th>Kelime</th><th>Hacim</th><th>Rekabet</th><th>Talep</th><th>Fırsat</th></tr></thead><tbody></tbody></table>
</div>
<div class="card">
  <h2>📈 Trend Karşılaştırması</h2>
  <table id="trend-compare"><thead><tr><th>Dilim</th><th>Talep</th><th>Rekabet</th><th>Hacim</th><th>Yön</th></tr></thead><tbody></tbody></table>
</div>
<script>
async function loadStrategy(){
  try{
    const r=await fetch('/api/strategy'); const d=await r.json();
    renderRoadmap(d.thirty_day_roadmap||[]);
    renderTopNiches(d.best_niches||[]);
    renderGoldenKW(d.golden_keywords||[]);
    renderTrendCompare(d.trends||{});
  }catch(e){console.error(e);}
}
function renderRoadmap(list){
  const div=document.getElementById('roadmap'); div.innerHTML='';
  (list||[]).forEach(w=>{
    const card=document.createElement('div');
    card.className='card';
    card.style.marginBottom='12px';
    card.innerHTML=`<h3 style="margin:0 0 8px">${w.period}</h3><div class="muted">${w.description}</div><div class="muted">Odak Niş: ${w.focus_niche}</div><div class="muted">Kelimeler: ${w.target_keywords.join(', ')}</div><ul>${(w.actions||[]).map(a=>`<li>${a}</li>`).join('')}</ul>`;
    div.appendChild(card);
  });
}
function renderTopNiches(list){
  const tb=document.querySelector('#top-niches tbody'); tb.innerHTML='';
  (list||[]).forEach(n=>{
    const tr=document.createElement('tr');
    tr.innerHTML=`<td>${n.niche_name||'-'}</td><td>${n.category||'-'}</td><td>${n.avg_opportunity||0}</td><td>${n.golden_count||0}</td>`;
    tb.appendChild(tr);
  });
}
function renderGoldenKW(list){
  const tb=document.querySelector('#golden-kw tbody'); tb.innerHTML='';
  (list||[]).forEach(k=>{
    const tr=document.createElement('tr');
    tr.innerHTML=`<td>${k.keyword||'-'}</td><td>${k.search_volume||0}</td><td><span class="badge badge-${k.competition_level==='low'?'low':k.competition_level==='medium'?'med':'high'}">${k.competition_level||'-'}</span></td><td>${k.demand_level||'-'}</td><td>${k.opportunity_score||0}</td>`;
    tb.appendChild(tr);
  });
}
function renderTrendCompare(t){
  const tb=document.querySelector('#trend-compare tbody'); tb.innerHTML='';
  for(const [period, data] of Object.entries(t||{})){
    const tr=document.createElement('tr');
    tr.innerHTML=`<td>${period}</td><td>${data.avg_demand||0}</td><td>${data.avg_competition||0}</td><td>${data.avg_search_volume||0}</td><td class="trend-${data.trend_direction||'stable'}">${data.trend_direction||'stable'}</td>`;
    tb.appendChild(tr);
  }
}
loadStrategy();
</script>
</body></html>
"""

@app.route("/strategy")
def strategy():
    return STRATEGY_HTML


@app.route("/api/strategy")
def api_strategy():
    strategy = scheduler.strategy.generate_full_strategy()
    return jsonify(strategy)


# ---------------------------------------------------------------------- #
if __name__ == "__main__":
    app.run(debug=DEBUG, host="0.0.0.0", port=5000)