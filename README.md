# Comic Book Archive

**Winter Break Project 2026/2027 – FastAPI & REST Web API Edition**  
**Team:** I Meccanici Trappolai 2.0

Comic Book Archive is a web application for organizing a personal comic-book collection. It allows users to manage comic-book series, keep track of individual volumes, record reading progress and ratings, and maintain a separate wishlist for volumes they would like to purchase.

The project is developed with Python and FastAPI. Pydantic validates the application data, JSON files provide local persistence, and the web interface is built with Jinja2 templates, CSS, and JavaScript `fetch()` requests.

> **Development status:** work in progress. The Pydantic models (`schemas.py`) and the storage layer (`storage.py`) are implemented, while `main.py`, `routers/api.py`, and `routers/views.py` have an initial skeleton and their functionality is still in development. The REST endpoints and the web interface described in this document are the planned design. See [Project status](#project-status) for details.

---

## Table of contents

- [Project goals](#project-goals)
- [Main features](#main-features)
- [Technology stack](#technology-stack)
- [Data model and database design](#data-model-and-database-design)
  - [Conceptual ER model](#conceptual-er-model)
  - [Relationships and cardinalities](#relationships-and-cardinalities)
  - [Logical relational schema](#logical-relational-schema)
  - [Logical relational diagram](#logical-relational-diagram)
  - [Relational attributes and constraints](#relational-attributes-and-constraints)
  - [Integrity constraints and business rules](#integrity-constraints-and-business-rules)
- [Project architecture](#project-architecture)
- [Project structure](#project-structure)
- [Installation and setup](#installation-and-setup)
- [Running the application](#running-the-application)
- [Web pages](#web-pages)
- [REST API reference](#rest-api-reference)
- [Data format](#data-format)
- [Validation and error handling](#validation-and-error-handling)
- [Persistence](#persistence)
- [Project status](#project-status)
- [Team workflow](#team-workflow)
- [Possible future improvements](#possible-future-improvements)

---

## Project goals

The main goal of Comic Book Archive is to provide a simple and organized way to manage a comic-book collection.

The application separates the information about a **series** from the information about the individual **comics** belonging to that series. It also provides a **wishlist** for volumes that the user does not own yet.

The project is also an opportunity to apply the main concepts of web application development:

- REST API design and CRUD operations;
- data validation with Pydantic;
- persistence using JSON files;
- server-side page rendering with Jinja2;
- asynchronous HTTP requests from JavaScript using `fetch()`;
- modular Python application design.

## Main features

The application manages three related entities:

- **Series** – a comic-book collection or publication, such as *Berserk*, *One Piece*, or *Watchmen*, with its publisher and genre.
- **Comics** – the individual volumes of a series, each with its volume number, author, reading status, and an optional rating from 1 to 10.
- **Wishlist** – the volumes the user would like to buy, each with a target price and an optional shop URL. The wishlist is the project's third (bonus) entity and is designed with its own API routes, validation rules, and section in the web interface.

Reading statuses:

- `unread` – the volume has not been read yet;
- `reading` – the user is currently reading it;
- `read` – the user has finished reading it.

A comic always belongs to one series. A wishlist entry is also associated with a series, but it has no direct relationship with a comic record: the pair `(series_id, volume_number)` identifies the requested volume.

The complete list of attributes and constraints is described in [Data model and database design](#data-model-and-database-design).

## Technology stack

| Technology | Purpose |
|---|---|
| Python 3.10+ | Main programming language |
| FastAPI | REST API and application framework |
| Pydantic | Data models and validation |
| Uvicorn | ASGI server used to run the application |
| Jinja2 | Server-side HTML templates |
| JavaScript | Client-side interaction and API requests |
| Fetch API | Asynchronous communication with the REST API |
| HTML5 and CSS3 | Web interface and styling |
| JSON | Local data persistence |
| httptools | Optional high-performance HTTP parser used by Uvicorn when available |

---

## Data model and database design

The application uses three entities: `Series`, `Comic`, and `Wishlist`.

### Conceptual ER model

The following Entity-Relationship diagram represents the conceptual structure of the application. It shows the entities, their attributes, the relationships between them, and the participation cardinalities. Foreign keys are not drawn in the conceptual ER model: the relationships are represented by the relationship diamonds (`Contains` and `Has`).

![Entity-Relationship diagram](docs/er-diagram.png)

### Relationships and cardinalities

The ER model contains two relationships:

1. **Series – Comics (`Contains`)**
   - A series can contain zero or many comics: `Series (0,N)`.
   - Every comic belongs to exactly one series: `Comic (1,1)`.

2. **Series – Wishlist (`Has`)**
   - A series can have zero or many wishlist entries: `Series (0,N)`.
   - Every wishlist entry belongs to exactly one series: `Wishlist (1,1)`.

There is no direct relationship between `Comic` and `Wishlist`.

### Logical relational schema

The conceptual model is translated into the following relational schema:

```text
Series(
	id PK,
	title,
	publisher,
	genre
)

Comic(
	id PK,
	series_id FK -> Series.id,
	volume_number,
	author,
	status,
	rating
)

Wishlist(
	id PK,
	series_id FK -> Series.id,
	volume_number,
	target_price,
	shop_url
)
```

Foreign keys do not appear in the conceptual diagram. They are introduced when the two 1:N relationships are mapped to the relational schema: the primary key of `Series` is placed on the N-side as `Comic.series_id` and `Wishlist.series_id`.

### Logical relational diagram

The following diagram shows the relational entities, their attributes, primary keys (PK), foreign keys (FK), and the relationships between the tables.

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
        STRING status "CHECK: unread, reading, read"
        INT rating "NULL or CHECK 1..10"
    }

    WISHLIST {
        INT id PK
        INT series_id FK
        INT volume_number "CHECK > 0"
        FLOAT target_price "CHECK > 0"
        STRING shop_url "OPTIONAL URL"
    }
```

### Relational attributes and constraints

#### Series

| Attribute | Type | Constraint | Description |
|---|---|---|---|
| `id` | INT | PK | Unique series identifier |
| `title` | STRING | NOT NULL | Series title |
| `publisher` | STRING | NOT NULL | Publisher name |
| `genre` | STRING | NOT NULL | Series genre |

#### Comic

| Attribute | Type | Constraint | Description |
|---|---|---|---|
| `id` | INT | PK | Unique comic identifier |
| `series_id` | INT | FK → `Series.id`, NOT NULL | Parent series identifier |
| `volume_number` | INT | CHECK (`volume_number > 0`) | Volume number |
| `author` | STRING | NOT NULL | Comic author |
| `status` | STRING | CHECK (`status IN ('unread', 'reading', 'read')`) | Reading status |
| `rating` | INT | NULL or CHECK (`1 <= rating <= 10`) | User rating; `null` when the comic is not rated |

#### Wishlist

| Attribute | Type | Constraint | Description |
|---|---|---|---|
| `id` | INT | PK | Unique wishlist-entry identifier |
| `series_id` | INT | FK → `Series.id`, NOT NULL | Parent series identifier |
| `volume_number` | INT | CHECK (`volume_number > 0`) | Requested volume number |
| `target_price` | FLOAT | CHECK (`target_price > 0`) | Maximum or target purchase price |
| `shop_url` | URL | NULLABLE | Optional shop page |

### Integrity constraints and business rules

The application preserves the following rules:

- Every entity has a unique identifier (`id`) generated by the application.
- An item's `id` cannot be changed through an update operation.
- Every comic must reference an existing series.
- Every wishlist entry must reference an existing series.
- Volume numbers must be positive integers.
- A comic's status must be one of `unread`, `reading`, or `read`.
- A rating is either `null` or an integer from 1 to 10.
- A target price must be greater than zero.
- A shop URL is optional; when provided, it must be a valid URL.
- A series cannot be deleted while comics or wishlist entries still refer to it.
- A volume cannot appear more than once in the collection for the same series.
- A volume cannot appear more than once in the wishlist for the same series.
- The same `(series_id, volume_number)` pair cannot exist simultaneously in the collection and in the wishlist.

The JSON file does not enforce foreign keys or relational constraints automatically. These rules are therefore checked by the storage layer, while Pydantic handles field-level validation.

---

## Project architecture

The application is organized into separate layers so that each module has a clear responsibility.

```mermaid
flowchart TD
    U["User / Browser"] --> UI["Web interface - Jinja2 + fetch()"]
    UI -->|HTTP requests| R["FastAPI routers - api.py, views.py"]
    R -->|Validate request data| P["Pydantic models - schemas.py"]
    R -->|CRUD operations| S["Storage layer - storage.py"]
    S -->|Validate the archive| P
    S -->|load_data / save_data| J[("data/comics_archive.json")]
    R -->|Render pages| T["Jinja2 templates"]
    T --> UI

    classDef done fill:#d4edda,stroke:#28a745,color:#000
    classDef skeleton fill:#fff3cd,stroke:#e0a800,color:#000
    classDef planned fill:#f8d7da,stroke:#dc3545,color:#000,stroke-dasharray: 5 5
    class P,S,J done
    class R skeleton
    class UI,T planned
```

**Legend:** green – implemented; yellow – initial skeleton, functionality in development; red dashed – planned, not implemented yet.

### Main components

| Module | Responsibility | Status |
|---|---|---|
| `schemas.py` | Pydantic models (`Series`, `Comic`, `Wishlist`, and `Archive`) used to validate the data | Implemented |
| `storage.py` | The only module that reads and writes the JSON file: `load_data()` and `save_data()`, CRUD operations, ID generation, relationship checks, duplicate prevention, and deletion rules | Implemented; automated tests not written yet |
| `data/comics_archive.json` | Local data file, created with an empty archive if it does not exist | Created automatically at startup |
| `main.py` | Creates the FastAPI application, checks the data file at startup, mounts `static/` with `StaticFiles`, and includes the routers | Skeleton: the application starts and serves `/docs` and `/static` |
| `routers/api.py` | Will expose the REST endpoints, connect HTTP requests to the storage functions, and translate storage exceptions and validation failures into HTTP status codes | Skeleton: only a temporary `GET /api/series` route |
| `routers/views.py` | Will serve the web pages rendered with Jinja2 | Skeleton: the router is declared, but it contains no routes yet |
| `templates/` | Jinja2 templates: a base layout and the page for the archive | Planned |
| `static/` | Stylesheet and `app.js`, which will use `fetch()` to call the API and update the page dynamically | Planned: placeholder files only |

## Project structure

```text
comic-book-archive/
│
├── main.py
├── schemas.py
├── storage.py
├── requirements.txt
├── .gitignore
├── README.md
│
├── routers/
│   ├── __init__.py
│   ├── api.py
│   └── views.py
│
├── templates/
│   ├── base.html
│   └── comics.html
│
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── app.js
│
├── data/
│   └── comics_archive.json
│
└── docs/
	└── er-diagram.png
```

If `data/comics_archive.json` does not exist when the application starts, it is created automatically with an empty archive.

The files in `routers/`, `templates/`, and `static/` are an initial skeleton: their functionality is still in development (see [Project status](#project-status)).

## Installation and setup

### Requirements

- Python 3.10 or later.
- `pip` (Python package installer).
- Git, if you want to clone the repository.

### 1. Clone the repository

```bash
git clone <repository-url>
cd comic-book-archive
```

Replace `<repository-url>` with the actual GitHub repository URL.

### 2. Create a virtual environment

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

The `venv/` directory is listed in `.gitignore` and is not uploaded to GitHub.

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

The `requirements.txt` file lists the project's Python dependencies without version pins:

```text
httptools
fastapi
uvicorn
jinja2
pydantic
```

### 4. Check the data directory

The `data/` directory is created automatically if it is missing. If `comics_archive.json` does not exist, the storage layer initializes an empty archive with the `series`, `comics`, and `wishlist` collections.

## Running the application

Start the development server from the project root:

```bash
uvicorn main:app --reload
```

By default, the application is available at:

- Web application: <http://127.0.0.1:8000/comics> *(planned: this page is not implemented yet)*
- Interactive API documentation (Swagger UI): <http://127.0.0.1:8000/docs>
- Alternative API documentation (ReDoc): <http://127.0.0.1:8000/redoc>

At the moment only the interactive documentation responds. It lists the temporary `GET /api/series` route, which is used to check that the application, the routers, and the storage layer work together.

The `--reload` option restarts the development server when source files change. It is intended for development, not production deployment.

## Web pages

The pages will be rendered on the server with Jinja2 and made interactive by JavaScript `fetch()` calls to the REST API.

| Method | Route | Description | Status |
|---|---|---|---|
| GET | `/comics` | Main page: series, comics, and wishlist with forms and controls for create, update, and delete operations. Expected response: `200` | Planned: it will be defined in `routers/views.py`, which currently contains no routes |
| GET | `/static/...` | CSS and JavaScript files. Expected responses: `200`, `404` | Available: `static/` is mounted in `main.py` |

## REST API reference

This section describes the **planned API contract**, not the current implementation. At the moment `routers/api.py` contains only a temporary `GET /api/series` route, used to check that the application, the routers, and the storage layer work together. All the other endpoints are still to be implemented, and this reference will be kept aligned with the route decorators in `routers/api.py`.

The API will follow REST conventions and expose CRUD operations for the three entities. Request bodies will be validated with Pydantic; the `id` is always generated by the application and must not be sent by the client.

### Series

| Method | Endpoint | Description | Success | Errors | Status |
|---|---|---|---|---|---|
| GET | `/api/series` | Retrieve all series | `200` | – | Skeleton (temporary route) |
| POST | `/api/series` | Create a series | `201` | `422` | Planned |
| GET | `/api/series/{series_id}` | Retrieve a series by ID | `200` | `404` | Planned |
| PATCH | `/api/series/{series_id}` | Partially update a series | `200` | `404`, `422` | Planned |
| DELETE | `/api/series/{series_id}` | Delete a series that has no linked items | `204` | `404`, `409` | Planned |

### Comics

| Method | Endpoint | Description | Success | Errors | Status |
|---|---|---|---|---|---|
| GET | `/api/comics` | Retrieve all comics | `200` | – | Planned |
| POST | `/api/comics` | Add a comic to the collection | `201` | `409`, `422` | Planned |
| GET | `/api/comics/{comic_id}` | Retrieve a comic by ID | `200` | `404` | Planned |
| PATCH | `/api/comics/{comic_id}` | Partially update a comic | `200` | `404`, `409`, `422` | Planned |
| DELETE | `/api/comics/{comic_id}` | Remove a comic from the collection | `204` | `404` | Planned |

### Wishlist

| Method | Endpoint | Description | Success | Errors | Status |
|---|---|---|---|---|---|
| GET | `/api/wishlist` | Retrieve all wishlist entries | `200` | – | Planned |
| POST | `/api/wishlist` | Add a volume to the wishlist | `201` | `409`, `422` | Planned |
| GET | `/api/wishlist/{wishlist_id}` | Retrieve a wishlist entry by ID | `200` | `404` | Planned |
| PATCH | `/api/wishlist/{wishlist_id}` | Partially update a wishlist entry | `200` | `404`, `409`, `422` | Planned |
| DELETE | `/api/wishlist/{wishlist_id}` | Remove an entry from the wishlist | `204` | `404` | Planned |

### Expected HTTP status codes

| Status code | Meaning |
|---|---|
| `200 OK` | The request completed successfully and a response body is returned |
| `201 Created` | A new resource was created successfully |
| `204 No Content` | A resource was deleted successfully, without a response body |
| `404 Not Found` | The ID passed as a path parameter does not exist |
| `409 Conflict` | The operation conflicts with existing data: a duplicate volume, a volume that is both owned and on the wishlist, or a series that still has linked items |
| `422 Unprocessable Entity` | The request data failed Pydantic validation, or it references a series that does not exist |

### Examples (expected behavior)

The following examples show how the API is designed to respond once the routes are implemented.

#### Create a comic

```http
POST /api/comics
Content-Type: application/json
```

```json
{
	"series_id": 1,
	"volume_number": 1,
	"author": "Kentaro Miura",
	"status": "read",
	"rating": 10
}
```

Response: `201 Created`

```json
{
	"id": 1,
	"series_id": 1,
	"volume_number": 1,
	"author": "Kentaro Miura",
	"status": "read",
	"rating": 10
}
```

#### Validation error (`422`)

Sending `"status": "finished"` is rejected, because only `unread`, `reading`, and `read` are allowed:

```json
{
	"detail": [
		{
			"type": "literal_error",
			"loc": ["body", "status"],
			"msg": "Input should be 'unread', 'reading' or 'read'",
			"input": "finished"
		}
	]
}
```

*(Response abridged.)*

#### Conflict (`409`)

Adding volume 1 of series 1 a second time is rejected:

```json
{
	"detail": "Volume 1 of series 1 already exists in the collection or wishlist."
}
```

---

## Data format

The archive is stored in `data/comics_archive.json`. It contains three top-level arrays: `series`, `comics`, and `wishlist`. The file is written with tab indentation and Unix (`\n`) line endings. Optional values (`rating`, `shop_url`) are always stored explicitly, using `null` when they are not set.

Example:

```json
{
	"series": [
		{
			"id": 1,
			"title": "Berserk",
			"publisher": "Planet Manga",
			"genre": "Dark fantasy"
		}
	],
	"comics": [
		{
			"id": 1,
			"series_id": 1,
			"volume_number": 1,
			"author": "Kentaro Miura",
			"status": "read",
			"rating": 10
		}
	],
	"wishlist": [
		{
			"id": 1,
			"series_id": 1,
			"volume_number": 2,
			"target_price": 5.5,
			"shop_url": null
		}
	]
}
```

The example is intentionally small. In the actual archive, each array can contain multiple records.

## Validation and error handling

Pydantic validates the structure and the fields of the data. The storage layer enforces the business rules that involve more than one record. Both are implemented; translating these errors into HTTP responses (`404`, `409`, `422`) is part of the API routes that are still in development.

### Pydantic validation

- Required strings cannot be empty; leading and trailing whitespace is stripped.
- IDs, volume numbers, and foreign keys must be positive integers.
- `status` must be `unread`, `reading`, or `read`.
- `rating` can be `null`; otherwise, it must be an integer from 1 to 10.
- `target_price` must be greater than zero.
- `shop_url`, when provided, must be a valid HTTP or HTTPS URL.
- Unexpected fields are rejected.

### Storage validation

- A comic or a wishlist entry cannot reference a series that does not exist.
- A volume cannot be duplicated within the same series.
- A volume cannot be both owned and present in the wishlist.
- A series cannot be deleted while comics or wishlist entries refer to it.
- An existing item's ID cannot be modified.

Before anything is written to disk, the whole archive is validated again with the `Archive` model, so an invalid record can never be saved to the JSON file.

## Persistence

Comic Book Archive uses a JSON file for local persistence instead of a database server. All file access is isolated in `storage.py`:

- `load_data()` reads `data/comics_archive.json`, validates it with the `Archive` Pydantic model, and returns the data as a Python dictionary. If the file does not exist, it is created with an empty archive. If the file cannot be read or is not valid, a `RuntimeError` is raised and the application stops at startup.
- `save_data()` validates the dictionary with the `Archive` model and then writes it to the JSON file using tab indentation and `\n` line endings.

Every CRUD operation loads the current data, applies the change, and saves it back, so the file on disk always reflects the latest state.

This approach is suitable for a small educational application. It is not designed for concurrent writes from multiple application processes or for large-scale production workloads.

## Project status

*This section tracks the development progress and will be updated as the project evolves.*

**Implemented**

- [x] Pydantic models (`schemas.py`)
- [x] Storage layer with CRUD operations and integrity rules (`storage.py`); automated tests are still to be written

**Initial skeleton – functionality still in development**

- [ ] Application entry point (`main.py`): the application starts, creates the data file, serves `/static`, and includes the routers
- [ ] REST API routes (`routers/api.py`): only a temporary `GET /api/series` route exists
- [ ] Web page routes (`routers/views.py`): the router is declared, but it contains no routes yet

**Planned**

- [ ] Request schemas for create and update operations
- [ ] Jinja2 templates (`templates/`)
- [ ] CSS styling and JavaScript `fetch()` calls (`static/`)
- [ ] Testing of all routes with Swagger UI (`/docs`), including `404`, `409`, and `422` errors

## Team workflow

The project is developed collaboratively by **I Meccanici Trappolai 2.0**. Responsibilities are divided by area:

| Role | Member | Main responsibilities |
|---|---|---|
| Team Leader / Software Architect | (Eser564 [@Eser564](https://github.com/Eser564))  | Architecture, coordination, integration, code review, and quality checks |
| Backend Developer | (carmine225 [@carmine225](https://github.com/carmine225)) | Pydantic models, JSON persistence, CRUD operations, and API logic |
| UI / Frontend Developer | (salvoapuzzo07-cyber [@salvoapuzzo07-cyber](https://github.com/salvoapuzzo07-cyber)) | Jinja2 templates, HTML, CSS, and responsive interface |
| Frontend Developer | (Cris4-st [@Cris4-st](https://github.com/Cris4-st)) | JavaScript, `fetch()` requests, and dynamic page updates |
| Testing and Documentation | (ciab23 [@ciab23](https://github.com/ciab23)) | API testing, edge cases, README maintenance, and presentation support |

Every member has a personal GitHub account and is added to the repository as a collaborator, so that each contribution appears in the commit history under its author. Before code is merged into the shared `main` branch, contributors submit their changes for review and verify that they understand the code they have written.

## Possible future improvements

Possible extensions for future versions include:

- search and filtering by series, publisher, genre, reading status, or author;
- sorting and pagination for large collections;
- cover images for series and individual volumes;
- a feature to move a wishlist volume into the owned collection;
- export and import of archive data;
- automated tests for API endpoints, validation, and storage rules;
- migration from JSON storage to a relational database.

---

## License

This project was created for educational purposes as part of the 2026/2027 Winter Break Project (TPSIT).
