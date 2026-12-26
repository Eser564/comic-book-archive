# Comic Book Archive

**Winter Break Project 2026/2027 – FastAPI & REST Web API Edition**  
**Team:** I Meccanici Trappolai 2.0

Comic Book Archive is a web application for organizing a personal comic-book collection. It allows users to manage comic-book series, keep track of individual volumes, record reading progress and ratings, and maintain a separate wishlist for volumes they would like to buy.

The project is developed with Python and FastAPI. Pydantic validates the application data, a JSON file provides local persistence, and the web interface is built with Jinja2 templates, CSS, and JavaScript `fetch()` requests.

> **Status:** the data models, storage layer, REST API, and web interface are implemented. API and edge-case testing is completed: see [Testing and documentation](#testing-and-documentation).

---

## Table of contents

- [Project goals](#project-goals)
- [Main features](#main-features)
- [Technology stack](#technology-stack)
- [Data model and database design](#data-model-and-database-design)
- [Project architecture](#project-architecture)
- [Project structure](#project-structure)
- [Installation and setup](#installation-and-setup)
- [Running the application](#running-the-application)
- [Web interface](#web-interface)
- [REST API reference](#rest-api-reference)
- [Data format](#data-format)
- [Validation and error handling](#validation-and-error-handling)
- [Persistence](#persistence)
- [Testing and documentation](#testing-and-documentation)
- [Project status](#project-status)
- [Team workflow](#team-workflow)
- [Possible future improvements](#possible-future-improvements)

---

## Project goals

The main goal of Comic Book Archive is to provide a simple and organized way to manage a comic-book collection. The application separates the information about a **series** from the information about the individual **comics** belonging to it, and provides a **wishlist** for volumes the user does not own yet.

The project applies the main concepts of web application development:

- REST API design and CRUD operations;
- data validation with Pydantic;
- persistence using JSON files;
- server-side page rendering with Jinja2;
- asynchronous HTTP requests from JavaScript using `fetch()`;
- modular Python application design.

## Main features

- **Series** – a comic-book publication, such as *Berserk*, *One Piece*, or *Watchmen*, with its publisher and genre.
- **Comics** – the individual volumes of a series, each with volume number, author, reading status, and an optional rating from 1 to 10.
- **Wishlist** (bonus third entity) – the volumes the user would like to buy, each with a target price and an optional shop URL.
- Create, read, update, and delete operations for all three entities, both from the web page and from the REST API.
- Integrity rules that prevent duplicate volumes and references to missing series.

Reading statuses:

| API value | Label in the web page | Meaning |
|---|---|---|
| `unread` | To-Read | Not read yet |
| `reading` | Reading | Currently being read |
| `read` | Completed | Finished |

## Technology stack

| Technology | Purpose |
|---|---|
| Python 3.10+ | Main programming language |
| FastAPI | REST API and application framework |
| Pydantic | Data models and validation |
| Uvicorn | ASGI server |
| Jinja2 | Server-side HTML templates |
| JavaScript and Fetch API | Client-side interaction with the REST API |
| HTML5 and CSS3 | Web interface and styling |
| JSON | Local data persistence |
| httptools | High-performance HTTP parser used by Uvicorn |

---

## Data model and database design

The application uses three entities: `Series`, `Comic`, and `Wishlist`.

### Conceptual ER model

The diagram shows the entities, their attributes, the relationships (`Contains` and `Has`), and the participation cardinalities.

![Entity-Relationship diagram](docs/er-diagram.png)

### Relationships and cardinalities

1. **Series – Comics (`Contains`)**: a series contains zero or many comics `(0,N)`; every comic belongs to exactly one series `(1,1)`.
2. **Series – Wishlist (`Has`)**: a series has zero or many wishlist entries `(0,N)`; every entry belongs to exactly one series `(1,1)`.

There is no direct relationship between `Comic` and `Wishlist`: the pair `(series_id, volume_number)` identifies a volume in both.

### Logical relational schema

```text
Series(id PK, title, publisher, genre)
Comic(id PK, series_id FK -> Series.id, volume_number, author, status, rating)
Wishlist(id PK, series_id FK -> Series.id, volume_number, target_price, shop_url)
```

```mermaid
erDiagram
    SERIES ||--o{ COMIC : contains
    SERIES ||--o{ WISHLIST : has

    SERIES {
        INT id PK
        STRING title "NOT NULL"
        STRING publisher "NOT NULL"
        STRING genre "NOT NULL"
    }

    COMIC {
        INT id PK
        INT series_id FK
        INT volume_number "CHECK > 0"
        STRING author "NOT NULL"
        STRING status "unread, reading, read"
        INT rating "NULL or 1..10"
    }

    WISHLIST {
        INT id PK
        INT series_id FK
        INT volume_number "CHECK > 0"
        FLOAT target_price "CHECK > 0"
        STRING shop_url "OPTIONAL"
    }
```

### Attributes and constraints

| Entity | Attribute | Type | Constraint |
|---|---|---|---|
| Series | `id` | INT | PK, assigned by the application |
| Series | `title`, `publisher`, `genre` | STRING | Required, not empty |
| Comic | `id` | INT | PK, assigned by the application |
| Comic | `series_id` | INT | FK → `Series.id`, required |
| Comic | `volume_number` | INT | Required, greater than 0 |
| Comic | `author` | STRING | Required, not empty |
| Comic | `status` | STRING | `unread`, `reading`, or `read` |
| Comic | `rating` | INT | `null` or from 1 to 10 |
| Wishlist | `id` | INT | PK, assigned by the application |
| Wishlist | `series_id` | INT | FK → `Series.id`, required |
| Wishlist | `volume_number` | INT | Required, greater than 0 |
| Wishlist | `target_price` | FLOAT | Required, greater than 0 |
| Wishlist | `shop_url` | STRING | Optional |

### Integrity constraints and business rules

- IDs are generated by the application and cannot be changed.
- Every comic and wishlist entry must reference an existing series.
- A volume appears at most once per series, considering **both** the collection and the wishlist.
- A series cannot be deleted while comics or wishlist entries refer to it.

The JSON file does not enforce these constraints by itself: they are checked by the storage layer and by the `Archive` Pydantic model.

---

## Project architecture

```mermaid
flowchart TD
    U["User / Browser"] --> UI["Web interface: HTML + app.js"]
    UI -->|fetch requests| API["routers/api.py"]
    U -->|GET /comics| V["routers/views.py"]
    API -->|validate requests| P["schemas.py"]
    API -->|CRUD| S["storage.py"]
    V -->|load_data| S
    V --> T["Jinja2 templates"]
    T --> UI
    S -->|validate archive| P
    S -->|read / write| J[("data/comics_archive.json")]
```

| Module | Responsibility |
|---|---|
| `main.py` | Creates the application, checks the data file at startup, formats validation errors, mounts `static/`, includes the routers |
| `schemas.py` | Pydantic models for stored data and for create/update requests |
| `storage.py` | The only module that reads and writes the JSON file: CRUD, ID generation, integrity rules |
| `routers/api.py` | REST endpoints and translation of storage errors into HTTP status codes |
| `routers/views.py` | Redirects `/` and renders the `/comics` page |
| `templates/` | `base.html` (layout) and `comics.html` (dashboard) |
| `static/` | `css/style.css` and `js/app.js` |

## Project structure

```text
comic-book-archive/
├── main.py
├── schemas.py
├── storage.py
├── requirements.txt
├── requirements-dev.txt
├── .gitignore
├── README.md
├── tests/
│   └── test_api.py
├── routers/
│   ├── __init__.py
│   ├── api.py
│   └── views.py
├── templates/
│   ├── base.html
│   └── comics.html
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── app.js
├── data/
│   └── comics_archive.json
└── docs/
    └── er-diagram.png
```

## Installation and setup

Requirements: Python 3.10 or later, `pip`, and Git to clone the repository.

```bash
git clone <repository-url>
cd comic-book-archive
```

Create and activate a virtual environment.

**Windows (PowerShell):**

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
```

**Linux / macOS:**

```bash
python3 -m venv venv
source venv/bin/activate
```

Install the dependencies:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

`requirements.txt` lists `httptools`, `fastapi`, `uvicorn`, `jinja2`, and `pydantic`, without version pins.

## Running the application

From the project root:

```bash
uvicorn main:app --reload
```

| Address | Content |
|---|---|
| <http://127.0.0.1:8000/> | Redirects to `/comics` |
| <http://127.0.0.1:8000/comics> | Web dashboard |
| <http://127.0.0.1:8000/docs> | Swagger UI |
| <http://127.0.0.1:8000/redoc> | ReDoc |

`--reload` restarts the server when source files change and is meant for development only.

## Web interface

| Method | Route | Description | Responses |
|---|---|---|---|
| GET | `/` | Redirect to the dashboard | `307` |
| GET | `/comics` | Dashboard with Series, My Comics, and Wishlist | `200` |
| GET | `/static/...` | CSS and JavaScript files | `200`, `404` |

The page is first rendered on the server with Jinja2. Then `app.js` reloads the data from the API and handles the interactions:

- the **Add** button of each section shows or hides its form;
- **Edit** fills the form with the selected item and sends a `PATCH` request;
- **Delete** asks for confirmation and sends a `DELETE` request;
- after every successful operation the tables are refreshed without reloading the page;
- API errors are shown in an alert;
- shop URLs starting with `http://` or `https://` appear as an **Open** link, other values as plain text.

The layout adapts to screens narrower than 650 px.

## REST API reference

All request and response bodies are JSON. The `id` is assigned by the application and must not be sent by the client.

### Series

| Method | Endpoint | Description | Success | Errors |
|---|---|---|---|---|
| GET | `/api/series` | List all series | `200` | – |
| POST | `/api/series` | Create a series | `201` | `422` |
| GET | `/api/series/{series_id}` | Get one series | `200` | `404`, `422` |
| PATCH | `/api/series/{series_id}` | Partial update | `200` | `404`, `422` |
| DELETE | `/api/series/{series_id}` | Delete a series without linked items | `204` | `404`, `409`, `422` |

### Comics

| Method | Endpoint | Description | Success | Errors |
|---|---|---|---|---|
| GET | `/api/comics` | List all comics | `200` | – |
| POST | `/api/comics` | Add a comic | `201` | `409`, `422` |
| GET | `/api/comics/{comic_id}` | Get one comic | `200` | `404`, `422` |
| PATCH | `/api/comics/{comic_id}` | Partial update | `200` | `404`, `409`, `422` |
| DELETE | `/api/comics/{comic_id}` | Remove a comic | `204` | `404`, `422` |

### Wishlist

| Method | Endpoint | Description | Success | Errors |
|---|---|---|---|---|
| GET | `/api/wishlist` | List all entries | `200` | – |
| POST | `/api/wishlist` | Add a volume | `201` | `409`, `422` |
| GET | `/api/wishlist/{wishlist_id}` | Get one entry | `200` | `404`, `422` |
| PATCH | `/api/wishlist/{wishlist_id}` | Partial update | `200` | `404`, `409`, `422` |
| DELETE | `/api/wishlist/{wishlist_id}` | Remove an entry | `204` | `404`, `422` |

### HTTP status codes

| Code | Meaning |
|---|---|
| `200` | Request completed |
| `201` | Resource created |
| `204` | Resource deleted, no response body |
| `404` | No item with that ID |
| `409` | Duplicate volume, or series with linked items |
| `422` | Invalid data, or reference to a missing series |

### Examples

**Create a comic** (series `1` must exist and the volume must be free):

```http
POST /api/comics
Content-Type: application/json

{
	"series_id": 1,
	"volume_number": 3,
	"author": "Kentaro Miura",
	"status": "read",
	"rating": 10
}
```

The response is `201 Created` with the same fields plus the assigned `id`.

**Partial update** (only the sent fields change):

```http
PATCH /api/comics/1
Content-Type: application/json

{ "status": "reading" }
```

**Validation error** (`422`), for example with `"status": "finished"`:

```json
{
	"detail": [
		{
			"loc": ["body", "status"],
			"msg": "Input should be 'unread', 'reading' or 'read'"
		}
	]
}
```

**Conflict** (`409`):

```json
{
	"detail": "Volume 3 of series 1 already exists in the collection or wishlist."
}
```

## Data format

The archive is stored in `data/comics_archive.json` with three arrays, tab indentation, and `\n` line endings. Unused optional values are stored as `null`.

```json
{
	"series": [
		{ "id": 1, "title": "Berserk", "publisher": "Planet Manga", "genre": "Dark fantasy" }
	],
	"comics": [
		{ "id": 1, "series_id": 1, "volume_number": 1, "author": "Kentaro Miura", "status": "read", "rating": 10 }
	],
	"wishlist": [
		{ "id": 1, "series_id": 1, "volume_number": 2, "target_price": 5.5, "shop_url": null }
	]
}
```

## Validation and error handling

**Request validation (Pydantic)**

- Required strings cannot be empty.
- IDs, volume numbers, and `series_id` must be positive integers.
- `status` must be `unread`, `reading`, or `read`.
- `rating` is `null` or an integer from 1 to 10.
- `target_price` must be a finite number greater than zero.
- Unexpected fields are rejected.

**Error formats**

- Request validation errors return `detail` as a list of objects with `loc` and `msg`.
- Storage errors (`404`, `409`, missing series) return `detail` as a text message.

The whole archive is validated again before every write, so data that breaks the model or the integrity rules is not saved.

## Persistence

- `load_data()` reads and validates the file. If it does not exist, it creates an empty archive. If it is corrupted or invalid, a `RuntimeError` is raised; at startup this stops the application.
- `save_data()` validates the data, writes a temporary file, and then replaces the original, which reduces the risk of a half-written archive.
- A reentrant lock serializes write operations among the threads of one process.

This approach suits a small educational application. It does not coordinate multiple server processes and is not designed for large workloads.

---

## Testing and documentation

**Responsible:** ciab23 ([@ciab23](https://github.com/ciab23)) – API testing, edge cases, README maintenance, and presentation support.

> This section is reserved for ciab23.

### API testing

| Endpoint | Input | Expected result | Actual result | Outcome |
|---|---|---|---|---|
| `POST /api/series` | `{"title":"Berserk","publisher":"Planet Manga","genre":"Dark fantasy"}` | `201`, with assigned `id` | `201`, series created | Passed |
| `GET /api/series/{series_id}` | Existing series ID | `200`, series data | `200`, matching data returned | Passed |
| `PATCH /api/series/{series_id}` | `{"genre":"Seinen"}` | `200`, only genre updated | `200`, partial update applied | Passed |
| `POST /api/comics` | Existing `series_id`, new `volume_number`, author and status | `201`, comic created | `201`, comic created | Passed |
| `GET /api/comics` | No body | `200`, comic list | `200`, list returned | Passed |
| `PATCH /api/comics/{comic_id}` | `{"status":"reading"}` | `200`, status updated | `200`, status updated | Passed |
| `DELETE /api/comics/{comic_id}` | Existing comic ID | `204`, no response body | `204`, comic removed | Passed |
| `POST /api/wishlist` | Existing `series_id`, new volume and target price | `201`, wishlist entry created | `201`, entry created | Passed |
| `PATCH /api/wishlist/{wishlist_id}` | `{"target_price":8.5}` | `200`, price updated | `200`, partial update applied | Passed |
| `DELETE /api/wishlist/{wishlist_id}` | Existing wishlist ID | `204`, no response body | `204`, entry removed | Passed |

### Edge cases

| Case | Expected result | Actual result | Outcome |
|---|---|---|---|
| Duplicate volume in the collection | `409` | Conflict detail returned | Passed |
| Same volume in collection and wishlist | `409` | Conflict detail returned | Passed |
| Deleting a series with linked items | `409` | Series retained and conflict returned | Passed |
| Comic referencing a missing series | `422` | Text detail: the series does not exist | Passed |
| Rating `0` or `11` | `422` | Validation detail returned | Passed |
| Target price `0` | `422` | Validation detail returned | Passed |
| Unknown ID | `404` | Not-found detail returned | Passed |
| Corrupted JSON file at startup | Application does not start | Startup raises `RuntimeError` and stops | Passed |

### Automated tests

The tests in `tests/test_api.py` cover the pages, CRUD operations, conflicts, invalid data, unknown IDs, and a corrupted archive. Each test uses a temporary data file, so the real archive is not modified.

```bash
pip install -r requirements-dev.txt
python -m pytest
```

### README maintenance

The README was maintained to document:

- installation and startup procedures;
- data model and integrity constraints;
- REST endpoints, request examples, and HTTP status codes;
- Swagger UI and manual API testing results;
- edge cases, project status and team responsibilities.

## Project status

- [x] Pydantic models, including create and update schemas
- [x] Storage layer with CRUD operations and integrity rules
- [x] REST API for series, comics, and wishlist
- [x] Jinja2 templates
- [x] CSS styling and JavaScript `fetch()` calls
- [x] API and edge-case testing
- [x] Automated tests
- [ ] Presentation

## Team workflow

| Role | Member | Main responsibilities |
|---|---|---|
| Team Leader / Software Architect | Eser564 ([@Eser564](https://github.com/Eser564)) | Architecture, coordination, integration, code review, quality checks |
| Backend Developer | carmine225 ([@carmine225](https://github.com/carmine225)) | Pydantic models, JSON persistence, CRUD operations, API logic |
| UI Developer | salvoapuzzo07-cyber ([@salvoapuzzo07-cyber](https://github.com/salvoapuzzo07-cyber)) | CSS styling and responsive layout |
| Frontend Developer | Cris4-st ([@Cris4-st](https://github.com/Cris4-st)) | HTML and Jinja2 templates |
| Frontend Developer, Testing and Documentation | ciab23 ([@ciab23](https://github.com/ciab23)) | JavaScript (`app.js`), `fetch()` requests, dynamic updates, API testing, edge cases, README maintenance, presentation support |

Every member has a personal GitHub account and is a collaborator of the repository, so that each contribution appears in the commit history under its author. Before code is merged into `main`, contributors submit their changes for review and verify that they understand the code they have written.

## Possible future improvements

- Search and filtering by series, publisher, genre, status, or author.
- Sorting and pagination for large collections.
- Cover images for series and volumes.
- Moving a wishlist volume into the collection with one action.
- Export and import of the archive.
- Migration from JSON to a relational database.

---

## License

This project was created for educational purposes as part of the 2026/2027 Winter Break Project (TPSIT).
