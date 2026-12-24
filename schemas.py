from pydantic import BaseModel, Field, ValidationError, ConfigDict

# pydantic model for a series item
class Series(BaseModel):
    id: int
    title: str = Field(..., min_length=1)
    publisher: str = Field(..., min_length=1)
    genre: str = Field(..., min_length=1)
    
# pydantic model for a comic item
class Comic(BaseModel):
    id: int
    series_id: int # Foreign key -> Series_item
    volume_number: int = Field(..., gt=0)
    author: str = Field(..., min_length=1)
    status: str = Field(..., min_length=1)
    rating: int | None = Field(default=None, ge=1, le=10) # range from 1 to 10, can be null

# pydantic model for a wishlist item
class Wishlist(BaseModel):
    id: int
    series_id: int # Foreign key -> Series_item
    volume_number: int = Field(..., gt=0)
    target_price: float = Field(..., gt=0)
    shop_url: str | None = Field(default=None)

# pydantic model for the entire archive
class Archive(BaseModel):
    series: list[Series] = Field(default_factory=list) #default output: []
    comics: list[Comic] = Field(default_factory=list)
    wishlist: list[Wishlist] = Field(default_factory=list)
    
    
class InputModel(BaseModel):
	model_config = ConfigDict(extra="forbid")


class SeriesCreate(InputModel):
	title: str = Field(..., min_length=1)
	publisher: str = Field(..., min_length=1)
	genre: str = Field(..., min_length=1)


class SeriesUpdate(InputModel):
	title: str | None = Field(default=None, min_length=1)
	publisher: str | None = Field(default=None, min_length=1)
	genre: str | None = Field(default=None, min_length=1)


class ComicCreate(InputModel):
	series_id: int = Field(..., gt=0)
	volume_number: int = Field(..., gt=0)
	author: str = Field(..., min_length=1)
	status: str = Field(..., min_length=1)
	rating: int | None = Field(default=None, ge=1, le=10)


class ComicUpdate(InputModel):
	series_id: int | None = Field(default=None, gt=0)
	volume_number: int | None = Field(default=None, gt=0)
	author: str | None = Field(default=None, min_length=1)
	status: str | None = Field(default=None, min_length=1)
	rating: int | None = Field(default=None, ge=1, le=10)


class WishlistCreate(InputModel):
	series_id: int = Field(..., gt=0)
	volume_number: int = Field(..., gt=0)
	target_price: float = Field(..., gt=0)
	shop_url: str | None = None


class WishlistUpdate(InputModel):
	series_id: int | None = Field(default=None, gt=0)
	volume_number: int | None = Field(default=None, gt=0)
	target_price: float | None = Field(default=None, gt=0)
	shop_url: str | None = None