from flask import Flask, render_template_string, jsonify, request
from app.database import Database
from app.scheduler import Scheduler
from app.config import DEBUG, SECRET_KEY

app = Flask(__name__)
app.secret_key = SECRET_KEY

db = Database()
scheduler = Scheduler(db)


HTML = """
<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<title>Etsy AI Tracker</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
  body{font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial;background:#f5f7fa;color:#111;margin:0;padding:20px}
  .container{max-width:1200px;margin:0 auto}
  h1{font-size:1.5rem;margin-bottom:.5rem;color:#2d3748}
  .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px;margin-bottom:24px}
  .card{background:#fff;border-radius:12px;padding:16px;box-shadow:0 2px 6px rgba(0,0,0,.06)}
  .card h2{font-size:.95rem;margin:0 0 10px;color:#4a5568;text-transform:uppercase;letter-spacing:.05em}
  .big{font-size:2rem;font-weight:700;color:#2b6cb0}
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
  .row{display:flex;gap:8px;align-items:center;margin-bottom:16px}
  input[type=text]{padding:8px;border:1px solid #cbd5e0;border-radius:6px;width:220px}
  .label{font-size:.8rem;color:#718096;margin-bottom:6px;display:block}
  .green{color:#38a169}.red{color:#e53e3e}.yellow{color:#d69e2e}
</style>
</head>
<body>
<div class="container">
  <h1>🛍️ Etsy AI Ürün &amp; Kilit Kelime Takip Paneli</h1>
  <div class="row">
    <span class="label">Veri yenile:</span>
    <button class="btn" onclick="refresh()">Şimdi Tara</button>
    <button class="btn btn-secondary" onclick="loadStats()">İstatistikleri Yükle</button>
    <span class="muted" id="status"></span>
  </div>

  <div class="grid">
    <div class="card">
      <h2>Toplam Ürün</h2>
      <div class="big" id="stat-products">-</div>
      <div class="muted">Veritabanındaki kayıtlı listing sayısı</div>
    </div>
    <div class="card">
      <h2>Toplam Kilit Kelime</h2>
      <div class="big" id="stat-keywords">-</div>
      <div class="muted">Takip edilen arama terimi sayısı</div>
    </div>
    <div class="card">
      <h2>Ortalama Talep Skoru</h2>
      <div class="big" id="stat-demand">-</div>
      <div class="muted">0-100 arası ortalama talep</div>
    </div>
    <div class="card">
      <h2>En İyi Fırsat</h2>
      <div class="big" id="stat-top">-</div>
      <div class="muted">Talep / Rekabet oranı en yüksek ürün</div>
    </div>
  </div>

  <div class="card">
    <h2>📈 En Yüksek Fırsat Skorlu Ürünler</h2>
    <table id="products-table">
      <thead><tr><th>Başlık</th><th>Kategori</th><th>Fiyat</th><th>Talep</th><th>Rekabet</th><th>Fırsat</th></tr></thead>
      <tbody></tbody>
    </table>
  </div>

  <div class="card">
    <h2>🔑 En Çok Aranan Kilit Kelimeler</h2>
    <table id="keywords-table">
      <thead><tr><th>Kelime</th><th>Arama Hacmi</th><th>Rekabet</th><th>Trend</th><th>Fırsat</th></tr></thead>
      <tbody></tbody>
    </table>
  </div>
</div>

<script>
async function loadStats(){
  try{
    const r=await fetch('/api/stats'); const d=await r.json();
    document.getElementById('stat-products').textContent=d.total_products||0;
    document.getElementById('stat-keywords').textContent=d.total_keywords||0;
    document.getElementById('stat-demand').textContent=d.avg_demand||0;
    const top=d.top_opportunities&&d.top_opportunities[0]?d.top_opportunities[0].title:'-';
    document.getElementById('stat-top').textContent=top;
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
async function refresh(){
  const st=document.getElementById('status'); st.textContent='Taranıyor...';
  try{
    const r=await fetch('/api/scan',{method:'POST'}); const d=await r.json();
    st.textContent='Tamamlandı: '+d.products_count+' ürün, '+d.keywords_count+' kelime';
    st.style.color='#38a169';
    loadStats();
  }catch(e){st.textContent='Hata: '+e;st.style.color='#e53e3e';}
}
async function loadKeywords(){
  try{
    const r=await fetch('/api/keywords?limit=15'); const d=await r.json();
    const tb=document.querySelector('#keywords-table tbody'); tb.innerHTML='';
    (d.keywords||[]).forEach(k=>{
      const tr=document.createElement('tr');
      tr.innerHTML=`<td>${k.keyword||'-'}</td><td>${k.search_volume||0}</td><td><span class="badge badge-${k.competition_level==='low'?'low':k.competition_level==='medium'?'med':'high'}">${k.competition_level||'-'}</span></td><td>${k.trend_score||0}</td><td>${k.opportunity_score||0}</span></td>`;
      tb.appendChild(tr);
    });
  }catch(e){console.error(e);}
}
loadStats(); loadKeywords(); refresh();
</script>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(HTML)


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
            "summary": result["summary"],
        }
    )


@app.route("/api/ai-recommendations")
def api_ai_recommendations():
    products = db.get_products(limit=50)
    recs = scheduler.ai.recommend_products(products, limit=5)
    return jsonify(recs)


if __name__ == "__main__":
    app.run(debug=DEBUG, host="0.0.0.0", port=5000)