from app.dashboard import app, scheduler

if __name__ == "__main__":
    # İsteğe bağlı: sunucu başlangıcında bir kez tarama yap
    # scheduler.run_once()
    app.run(debug=True, host="0.0.0.0", port=5000)