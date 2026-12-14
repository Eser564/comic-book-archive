from typing import Any

from fastapi import APIRouter

import storage

router = APIRouter(prefix="/api", tags=["api"])


# Temporary route to check that main.py, routers and storage work together
@router.get("/series")
def list_series() -> list[dict[str, Any]]:
	return storage.get_all("series")
