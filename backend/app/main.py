from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from .config import STATIC_DIR
from .db import initialize_database
from .routers import ai, auth, boards, frontend, health

app = FastAPI(title="Project Management MVP Backend")


@app.on_event("startup")
def startup() -> None:
    initialize_database()


app.include_router(health.router)
app.include_router(auth.router)
app.include_router(boards.router)
app.include_router(ai.router)
app.include_router(frontend.router)

if STATIC_DIR.exists():
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
