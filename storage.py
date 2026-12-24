import copy
import json
from pathlib import Path
from typing import Any, Literal, cast

from pydantic import ValidationError

from schemas import Archive

Entity = Literal["series", "comics", "wishlist"]
VolumeEntity = Literal["comics", "wishlist"]
ArchiveData = dict[Entity, list[dict[str, Any]]]
class ConflictError(Exception):
	pass

# Define the path to the data file and default data structure
DATA_FILE: Path = Path(__file__).parent / "data" / "comics_archive.json"
DEFAULT_DATA: ArchiveData = {"series": [], "comics": [], "wishlist": []}


# function to load data from the JSON file
def load_data() -> ArchiveData:
	DATA_FILE.parent.mkdir(parents=True, exist_ok=True)

	if not DATA_FILE.exists():
		data = copy.deepcopy(DEFAULT_DATA)
		save_data(data)
		return data

	try:
		raw_data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
		archive = Archive.model_validate(raw_data)

	except (json.JSONDecodeError, OSError, UnicodeDecodeError, ValidationError) as error:
		raise RuntimeError("Error: Unable to read or validate the archive file.") from error

	return cast(ArchiveData, archive.model_dump(mode="json"))


# function to save data to the JSON file
def save_data(data: ArchiveData) -> None:
	DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
	archive = Archive.model_validate(data)

	with DATA_FILE.open("w", encoding="utf-8", newline="\n") as file:
		json.dump(archive.model_dump(mode="json"), file, indent="\t", ensure_ascii=False)
		file.write("\n")


# function to check whether the entity name is valid
def check_entity(entity: Entity) -> None:
	if entity not in ("series", "comics", "wishlist"):
		raise ValueError("Error: Invalid Entity!")


# function to generate a new unique ID for an item in a list
def generate_id(items: list[dict[str, Any]]) -> int:
	if not items:
		return 1

	return max(item["id"] for item in items) + 1


# function to get all items of a specific entity
def get_all(entity: Entity) -> list[dict[str, Any]]:
	check_entity(entity)
	data = load_data()
	return data[entity]


# function to get an item by its ID
def get_by_id(entity: Entity, item_id: int) -> dict[str, Any] | None:
	check_entity(entity)
	items = get_all(entity)

	for item in items:
		if item["id"] == item_id:
			return item

	return None


# function to create a new item in a specific entity
def create_item(entity: Entity, item: dict[str, Any]) -> dict[str, Any]:
	check_entity(entity)

	if "id" in item:
		raise ValueError("ID is assigned automatically.")
	data = load_data()

	new_item = item.copy()

	if entity == "comics":
		validate_series_reference(data, new_item)
		ensure_volume_available(data, "comics", new_item)
	elif entity == "wishlist":
		validate_series_reference(data, new_item)
		ensure_volume_available(data, "wishlist", new_item)
	new_item["id"] = generate_id(data[entity])

	data[entity].append(new_item)
	save_data(data)

	return new_item


# function to update an existing item in a specific entity
def update_item(entity: Entity, item_id: int, updates: dict[str, Any]) -> dict[str, Any] | None:
	check_entity(entity)
	if "id" in updates:
		raise ValueError("Error: ID Field cannot be updated")
	data = load_data()

	for item in data[entity]:
		if item["id"] == item_id:
			updated_item = item.copy()
			updated_item.update(updates)

			if entity == "comics":
				validate_series_reference(data, updated_item)
				ensure_volume_available(data, "comics", updated_item, exclude_id=item_id)

			elif entity == "wishlist":
				validate_series_reference(data, updated_item)
				ensure_volume_available(data, "wishlist", updated_item, exclude_id=item_id)

			item.update(updates)
			save_data(data)
			return item

	return None


# function to delete an item by its ID in a specific entity
def delete_item(entity: Entity, item_id: int) -> dict[str, Any] | None:
	check_entity(entity)

	if entity == "series":
		return delete_series(item_id)

	data = load_data()
	for index, item in enumerate(data[entity]):
		if item["id"] == item_id:
			deleted_item = data[entity].pop(index)
			save_data(data)
			return deleted_item

	return None


# function to check if a series exists by its ID
def series_exists(series_id: int) -> bool:
	return get_by_id("series", series_id) is not None


# function to delete a series by its ID, ensuring no linked comics or wishlist items exist
def delete_series(series_id: int) -> dict[str, Any] | None:
	data = load_data()

	series = next((item for item in data["series"] if item["id"] == series_id), None)
	if series is None:
		return None

	has_comics = any(comic["series_id"] == series_id for comic in data["comics"])
	has_wishlist = any(item["series_id"] == series_id for item in data["wishlist"])

	if has_comics or has_wishlist:
		raise ConflictError("Restrict: Cannot delete a series with linked items.")

	data["series"].remove(series)
	save_data(data)

	return series


# Check whether the referenced series exists
def validate_series_reference(data: ArchiveData, item: dict[str, Any]) -> None:
	series_id = item.get("series_id")

	if not isinstance(series_id, int) or series_id <= 0:
		raise ValueError("A valid series_id is required.")

	if not any(series["id"] == series_id for series in data["series"]):
		raise ValueError(f"Series with ID {series_id} does not exist.")


# Check that the volume is not already in the collection or in the wishlist
def ensure_volume_available(data: ArchiveData, entity: VolumeEntity, item: dict[str, Any], exclude_id: int | None = None) -> None:
	series_id = item.get("series_id")
	volume_number = item.get("volume_number")

	if not isinstance(volume_number, int) or volume_number <= 0:
		raise ValueError("Error: A valid number is required!")

	other_entity = "wishlist" if entity == "comics" else "comics"

	for collection_name in (entity, other_entity):
		for existing in data[collection_name]:
			if collection_name == entity and existing["id"] == exclude_id:
				continue

			if existing["series_id"] == series_id and existing["volume_number"] == volume_number:
				raise ConflictError(f"Volume {volume_number} of series {series_id} already exists in the collection or wishlist.")