from typing import Any
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from schemas import (
	ArchiveImport,
	ComicCreate,
	SeriesCreate,
	WishlistCreate,
	SeriesUpdate,
	ComicUpdate,
	WishlistUpdate,
)

import storage

router = APIRouter(prefix="/api", tags=["api"])


@router.get("/archive/export")
def export_archive() -> JSONResponse:
	return JSONResponse(
		content=storage.load_data(),
		headers={"Content-Disposition": "attachment; filename=comics_archive.json"},
	)


@router.post("/archive/import")
def import_archive(archive: ArchiveImport) -> dict[str, Any]:
	try:
		return storage.replace_archive(archive.model_dump(mode="json", exclude_none=True))
	except ValueError as error:
		raise HTTPException(status_code=422, detail=str(error)) from error

# Temporary route to check that main.py, routers and storage work together
@router.get("/series")
def list_series() -> list[dict[str, Any]]:
	return storage.get_all("series")


@router.post("/series", status_code=201)
def create_series(item: SeriesCreate) -> dict[str, Any]:
	try:
		return storage.create_item("series", item.model_dump())
	except storage.ConflictError as error:
		raise HTTPException(status_code=409, detail=str(error)) from error
	except ValueError as error:
		raise HTTPException(status_code=422, detail=str(error)) from error

@router.get("/series/{series_id}")
def get_series(series_id: int) -> dict[str, Any]:
	series = storage.get_by_id("series", series_id)
	if series is None:
		raise HTTPException(status_code=404, detail="Series not found")
	return series


@router.patch("/series/{series_id}")
def update_series(series_id: int, item: SeriesUpdate) -> dict[str, Any]:
	try:
		updated = storage.update_item("series", series_id, item.model_dump(exclude_unset=True))
	except ValueError as error:
		raise HTTPException(status_code=422, detail=str(error)) from error

	if updated is None:
		raise HTTPException(status_code=404, detail="Series not found")
	return updated



@router.delete("/series/{series_id}", status_code=204)
def delete_series(series_id: int) -> None:
	try:
		deleted = storage.delete_item("series", series_id)
	except storage.ConflictError as error:
		raise HTTPException(status_code=409, detail=str(error)) from error

	if deleted is None:
		raise HTTPException(status_code=404, detail="Series not found")


@router.get("/comics")
def list_comics() -> list[dict[str, Any]]:
	return storage.get_all("comics")


@router.post("/comics", status_code=201)
def create_comic(item: ComicCreate) -> dict[str, Any]:
	try:
		return storage.create_item("comics", item.model_dump())
	except storage.ConflictError as error:
		raise HTTPException(status_code=409, detail=str(error)) from error
	except ValueError as error:
		raise HTTPException(status_code=422, detail=str(error)) from error


@router.get("/comics/{comic_id}")
def get_comic(comic_id: int) -> dict[str, Any]:
	comic = storage.get_by_id("comics", comic_id)
	if comic is None:
		raise HTTPException(status_code=404, detail="Comic not found")
	return comic


@router.patch("/comics/{comic_id}")
def update_comic(comic_id: int, item: ComicUpdate) -> dict[str, Any]:
	try:
		updated = storage.update_item("comics", comic_id, item.model_dump(exclude_unset=True))
	except storage.ConflictError as error:
		raise HTTPException(status_code=409, detail=str(error)) from error
	except ValueError as error:
		raise HTTPException(status_code=422, detail=str(error)) from error

	if updated is None:
		raise HTTPException(status_code=404, detail="Comic not found")
	return updated


@router.delete("/comics/{comic_id}", status_code=204)
def delete_comic(comic_id: int) -> None:
	if storage.delete_item("comics", comic_id) is None:
		raise HTTPException(status_code=404, detail="Comic not found")

@router.get("/wishlist")
def list_wishlist() -> list[dict[str, Any]]:
	return storage.get_all("wishlist")


@router.post("/wishlist", status_code=201)
def create_wishlist(item: WishlistCreate) -> dict[str, Any]:
	try:
		return storage.create_item("wishlist", item.model_dump())
	except storage.ConflictError as error:
		raise HTTPException(status_code=409, detail=str(error)) from error
	except ValueError as error:
		raise HTTPException(status_code=422, detail=str(error)) from error


@router.get("/wishlist/{wishlist_id}")
def get_wishlist(wishlist_id: int) -> dict[str, Any]:
	wishlist = storage.get_by_id("wishlist", wishlist_id)
	if wishlist is None:
		raise HTTPException(status_code=404, detail="Wishlist entry not found")
	return wishlist


@router.patch("/wishlist/{wishlist_id}")
def update_wishlist(wishlist_id: int, item: WishlistUpdate) -> dict[str, Any]:
	try:
		updated = storage.update_item("wishlist", wishlist_id, item.model_dump(exclude_unset=True))
	except storage.ConflictError as error:
		raise HTTPException(status_code=409, detail=str(error)) from error
	except ValueError as error:
		raise HTTPException(status_code=422, detail=str(error)) from error

	if updated is None:
		raise HTTPException(status_code=404, detail="Wishlist entry not found")
	return updated


@router.delete("/wishlist/{wishlist_id}", status_code=204)
def delete_wishlist(wishlist_id: int) -> None:
	if storage.delete_item("wishlist", wishlist_id) is None:
		raise HTTPException(status_code=404, detail="Wishlist entry not found")
