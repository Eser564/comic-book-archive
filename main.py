from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from routers import api, views
from storage import load_data

BASE_DIR = Path(__file__).parent


@asynccontextmanager
async def lifespan(app: FastAPI):
	load_data()
	yield

app = FastAPI(title="Comic Book Archive", version="1.0.0", lifespan=lifespan)

@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, error: RequestValidationError):
	errors = [{"loc": e["loc"], "msg": e["msg"]} for e in error.errors()]
	return JSONResponse(status_code=422, content={"detail": errors})

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

app.include_router(views.router)
app.include_router(api.router)
