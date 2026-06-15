from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware
from apscheduler.schedulers.background import BackgroundScheduler
import os

from database import initialize_database
from routers import auth, orders, inventory, alerts
from services.prediction_engine import run_prediction_engine

app = FastAPI(title="Eyewear OMS")

app.add_middleware(
    SessionMiddleware,
    secret_key=os.environ.get('SESSION_SECRET', 'eyewear-oms-secret-2024'),
    max_age=24 * 60 * 60
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup_event():
    print("[App] Initializing database...")
    initialize_database()
    
    print("[App] Starting TAT prediction engine scheduler...")
    scheduler = BackgroundScheduler()
    scheduler.add_job(run_prediction_engine, 'interval', minutes=30)
    scheduler.start()
    
    import threading
    threading.Timer(3.0, run_prediction_engine).start()

app.include_router(auth.router, prefix="/api/auth", tags=["Auth"])
app.include_router(orders.router, prefix="/api/orders", tags=["Orders"])
app.include_router(inventory.router, prefix="/api/inventory", tags=["Inventory"])
app.include_router(alerts.router, prefix="/api/alerts", tags=["Alerts"])

# Serve frontend static files
frontend_dir = os.path.join(os.path.dirname(__file__), '../frontend')
app.mount("/static", StaticFiles(directory=frontend_dir), name="static")

@app.exception_handler(404)
async def custom_404_handler(request: Request, exc):
    if request.url.path.startswith("/api/"):
        return JSONResponse(status_code=404, content={"error": "Not found"})
    # SPA fallback
    return FileResponse(os.path.join(frontend_dir, 'login.html'))

@app.get("/{path:path}")
async def serve_spa(path: str):
    if path.startswith("api/"):
        return JSONResponse(status_code=404, content={"error": "Not found"})
    file_path = os.path.join(frontend_dir, path)
    if os.path.isfile(file_path):
        return FileResponse(file_path)
    return FileResponse(os.path.join(frontend_dir, 'login.html'))
