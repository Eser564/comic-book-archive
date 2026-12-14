from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from routers import api, views
from storage import load_data

BASE_DIR = Path(__file__).parent


@asynccontextmanager
async def lifespan(app: FastAPI):
	# On startup: create data/comics_archive.json if missing,
	# and stop immediately if the existing file is corrupted or invalid
	load_data()
	yield


app = FastAPI(title="Comic Book Archive", version="1.0.0", lifespan=lifespan)

# CSS and JavaScript files served under /static
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

# HTML pages (Jinja2) and REST API (JSON)
app.include_router(views.router)
app.include_router(api.router)
