from fastapi import FastAPI
from fastapi.responses import JSONResponse, FileResponse

from app.db.session import engine, Base
from app.db import models
from app.api.routes import router
from app.core.logger import get_logger

from app.worker import start_worker
logger = get_logger(__name__)

# table na ho to bana do (purane table safe rehte hain)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Sampann Bank")

app.include_router(router)


# saari error ek hi jagah pakdi jayengi
@app.exception_handler(Exception)
def handle_error(request, exc):
    logger.error(f"Error: {exc}")
    return JSONResponse(status_code=500, content={"message": "Something went wrong"})


# frontend
@app.get("/")
def home():
    return FileResponse("frontend/index.html")

# background worker chalu karo
start_worker()