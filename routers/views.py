from fastapi import APIRouter, Request
from pathlib import Path
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from storage import load_data

BASE_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = BASE_DIR / "templates"

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

router = APIRouter(include_in_schema=False)

@router.get('/')
def home() -> RedirectResponse:
	return RedirectResponse(url='/comics', status_code=307)

@router.get('/comics', response_class=HTMLResponse)
def comics_page(request: Request) -> HTMLResponse:
	archive = load_data()
	series_by_id = {series['id']: series for series in archive['series']}
	ratings = [comic['rating'] for comic in archive['comics'] if comic['rating'] is not None]
	stats = {
		'series_count': len(archive['series']),
		'comics_count': len(archive['comics']),
		'unread_count': sum(comic['status'] == 'unread' for comic in archive['comics']),
		'reading_count': sum(comic['status'] == 'reading' for comic in archive['comics']),
		'read_count': sum(comic['status'] == 'read' for comic in archive['comics']),
		'average_rating': round(sum(ratings) / len(ratings), 1) if ratings else None,
		'wishlist_count': len(archive['wishlist']),
		'wishlist_total': sum(item['target_price'] for item in archive['wishlist']),
	}
	context = {
		**archive,
		'series_by_id': series_by_id,
		'status_labels': {'unread': 'To-Read', 'reading': 'Reading', 'read': 'Completed'},
		'stats': stats,
	}
	return templates.TemplateResponse(request=request, name='comics.html', context=context)
