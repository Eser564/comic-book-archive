from typing import Annotated, Any, Literal

from pydantic import AnyHttpUrl, BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints, model_validator


ReadingStatus = Literal["unread", "reading", "read"]
NonBlankText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


def normalize_optional_url(value: Any) -> Any:
	if isinstance(value, str):
		value = value.strip()
		return value or None
	return value


ShopURL = Annotated[AnyHttpUrl | None, BeforeValidator(normalize_optional_url)]


class Series(BaseModel):
	id: int = Field(..., gt=0)
	title: NonBlankText
	publisher: NonBlankText
	genre: NonBlankText


class Comic(BaseModel):
	id: int = Field(..., gt=0)
	series_id: int = Field(..., gt=0)
	volume_number: int = Field(..., gt=0)
	author: NonBlankText
	status: ReadingStatus
	rating: int | None = Field(default=None, ge=1, le=10)
	cover_url: ShopURL = None


class Wishlist(BaseModel):
	id: int = Field(..., gt=0)
	series_id: int = Field(..., gt=0)
	volume_number: int = Field(..., gt=0)
	target_price: float = Field(..., gt=0, allow_inf_nan=False)
	shop_url: ShopURL = None


class IdCounters(BaseModel):
	series: int = Field(default=1, gt=0)
	comics: int = Field(default=1, gt=0)
	wishlist: int = Field(default=1, gt=0)


class Archive(BaseModel):
	model_config = ConfigDict(extra="forbid")

	series: list[Series] = Field(default_factory=list)
	comics: list[Comic] = Field(default_factory=list)
	wishlist: list[Wishlist] = Field(default_factory=list)
	next_ids: IdCounters = Field(default_factory=IdCounters)

	@model_validator(mode="after")
	def validate_integrity(self) -> "Archive":
		for entity_name, items in (
			("series", self.series),
			("comics", self.comics),
			("wishlist", self.wishlist),
		):
			ids = [item.id for item in items]
			if len(ids) != len(set(ids)):
				raise ValueError(f"Duplicate IDs found in {entity_name}.")

			counter = getattr(self.next_ids, entity_name)
			if counter <= max(ids, default=0):
				setattr(self.next_ids, entity_name, max(ids) + 1)

		series_ids = {series.id for series in self.series}
		seen_volumes: set[tuple[int, int]] = set()
		for entity_name, items in (("comics", self.comics), ("wishlist", self.wishlist)):
			for item in items:
				if item.series_id not in series_ids:
					raise ValueError(
						f"{entity_name} item {item.id} references missing series {item.series_id}."
					)

				volume_key = (item.series_id, item.volume_number)
				if volume_key in seen_volumes:
					raise ValueError(
						f"Volume {item.volume_number} of series {item.series_id} appears more than once."
					)
				seen_volumes.add(volume_key)

		return self


class InputModel(BaseModel):
	model_config = ConfigDict(extra="forbid")


class ArchiveImport(InputModel):
	series: list[Series]
	comics: list[Comic]
	wishlist: list[Wishlist]
	next_ids: IdCounters | None = None


class SeriesCreate(InputModel):
	title: NonBlankText
	publisher: NonBlankText
	genre: NonBlankText


class SeriesUpdate(InputModel):
	title: NonBlankText = None
	publisher: NonBlankText = None
	genre: NonBlankText = None


class ComicCreate(InputModel):
	series_id: int = Field(..., gt=0)
	volume_number: int = Field(..., gt=0)
	author: NonBlankText
	status: ReadingStatus
	rating: int | None = Field(default=None, ge=1, le=10)
	cover_url: ShopURL = None


class ComicUpdate(InputModel):
	series_id: int = Field(default=None, gt=0)
	volume_number: int = Field(default=None, gt=0)
	author: NonBlankText = None
	status: ReadingStatus = None
	rating: int | None = Field(default=None, ge=1, le=10)
	cover_url: ShopURL = None


class WishlistCreate(InputModel):
	series_id: int = Field(..., gt=0)
	volume_number: int = Field(..., gt=0)
	target_price: float = Field(..., gt=0, allow_inf_nan=False)
	shop_url: ShopURL = None


class WishlistUpdate(InputModel):
	series_id: int = Field(default=None, gt=0)
	volume_number: int = Field(default=None, gt=0)
	target_price: float = Field(default=None, gt=0, allow_inf_nan=False)
	shop_url: ShopURL = None
