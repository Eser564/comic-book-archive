from fastapi import APIRouter

router = APIRouter(include_in_schema=False)

# HTML pages rendered with Jinja2 (e.g. GET /comics) will be added here
