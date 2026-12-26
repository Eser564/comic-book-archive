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
	context = {
		**archive,
		'series_by_id': series_by_id,
		'status_labels': {'unread': 'To-Read', 'reading': 'Reading', 'read': 'Completed'},
	}
	return templates.TemplateResponse(request=request, name='comics.html', context=context)
