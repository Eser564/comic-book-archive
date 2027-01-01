# Importa Any per indicare valori di tipo generico nelle annotazioni dei dizionari e delle liste restituiti dalle funzioni.
from typing import Any

# Importa APIRouter per organizzare le rotte API e HTTPException per generare risposte HTTP con codici di errore specifici.
from fastapi import APIRouter, HTTPException

# Importa JSONResponse per restituire risposte in formato JSON personalizzando anche gli header HTTP.
from fastapi.responses import JSONResponse

# Importa i modelli Pydantic utilizzati per validare i dati ricevuti durante la creazione, la modifica e l'importazione di serie, fumetti ed elementi della wishlist.
from schemas import (
	ArchiveImport,
	ComicCreate,
	SeriesCreate,
	WishlistCreate,
	SeriesUpdate,
	ComicUpdate,
	WishlistUpdate,
)

# Importa il modulo storage, che contiene le funzioni responsabili della lettura, della scrittura e della gestione dei dati dell'archivio.
import storage

# Crea il router dedicato alle API dell'applicazione.
# Il prefisso "/api" viene aggiunto automaticamente a tutti gli indirizzi definiti in questo router.
# Il parametro tags permette di raggruppare queste rotte nella documentazione automatica di FastAPI.
router = APIRouter(prefix="/api", tags=["api"])


# -------------------- IMPORTAZIONE ED ESPORTAZIONE ARCHIVIO --------------------

@router.get("/archive/export")
def export_archive() -> JSONResponse:
	'''
	Funzione che come parametro riceve implicitamente solo l'istanza del modulo e ha tipo di ritorno JSONResponse.
	Si occupa di esportare l'intero archivio dei fumetti in formato JSON.
	In particolare carica tutti i dati tramite storage.load_data() e li inserisce nel contenuto della risposta.
	Inoltre imposta l'header Content-Disposition con il nome del file comics_archive.json,
	in modo da suggerire al browser di scaricare la risposta come file anziché visualizzarla direttamente.
	'''
	return JSONResponse(
		content=storage.load_data(),
		headers={"Content-Disposition": "attachment; filename=comics_archive.json"},
	)


@router.post("/archive/import")
def import_archive(archive: ArchiveImport) -> dict[str, Any]:
	'''
	Funzione che come parametro riceve esplicitamente archive (ArchiveImport), ovvero i dati dell'archivio da importare,
	validati tramite il modello Pydantic ArchiveImport, e ha tipo di ritorno dict[str, Any].
	Si occupa di sostituire l'archivio attualmente presente con quello ricevuto nella richiesta.
	In particolare converte il modello Pydantic in un dizionario compatibile con JSON tramite model_dump(),
	escludendo i campi con valore None, e passa i dati a storage.replace_archive().
	Se durante l'operazione viene sollevata una ValueError, restituisce un errore HTTP 422 con il relativo messaggio.
	'''
	try:
		return storage.replace_archive(archive.model_dump(mode="json", exclude_none=True))
	except ValueError as error:
		raise HTTPException(status_code=422, detail=str(error)) from error


# -------------------- GESTIONE DELLE SERIE --------------------

# Temporary route to check that main.py, routers and storage work together
@router.get("/series")
def list_series() -> list[dict[str, Any]]:
	'''
	Funzione che come parametro riceve implicitamente solo l'istanza del modulo e ha tipo di ritorno list[dict[str, Any]].
	Restituisce tutte le serie presenti nell'archivio.
	In particolare richiama storage.get_all() specificando "series" come risorsa da recuperare.
	'''
	return storage.get_all("series")


@router.post("/series", status_code=201)
def create_series(item: SeriesCreate) -> dict[str, Any]:
	'''
	Funzione che come parametro riceve esplicitamente item (SeriesCreate), cioè i dati della nuova serie
	validati tramite il modello Pydantic SeriesCreate, oltre a ricevere implicitamente l'istanza del modulo
	e ha tipo di ritorno dict[str, Any].
	Si occupa di creare una nuova serie all'interno dell'archivio.
	In particolare converte item in un dizionario tramite model_dump() e richiama storage.create_item().
	Il codice HTTP 201 indica che la risorsa è stata creata correttamente.
	Se viene sollevata una ConflictError restituisce un errore HTTP 409, mentre in caso di ValueError restituisce HTTP 422.
	'''
	try:
		return storage.create_item("series", item.model_dump())
	except storage.ConflictError as error:
		raise HTTPException(status_code=409, detail=str(error)) from error
	except ValueError as error:
		raise HTTPException(status_code=422, detail=str(error)) from error


@router.get("/series/{series_id}")
def get_series(series_id: int) -> dict[str, Any]:
	'''
	Funzione che come parametro riceve esplicitamente series_id (int), ovvero l'identificativo della serie da cercare,
	oltre a ricevere implicitamente l'istanza del modulo e ha tipo di ritorno dict[str, Any].
	Recupera una singola serie tramite il suo ID richiamando storage.get_by_id().
	Se la serie non viene trovata, restituisce un errore HTTP 404 con il messaggio "Series not found",
	altrimenti restituisce il dizionario contenente i dati della serie.
	'''
	series = storage.get_by_id("series", series_id)
	if series is None:
		raise HTTPException(status_code=404, detail="Series not found")
	return series


@router.patch("/series/{series_id}")
def update_series(series_id: int, item: SeriesUpdate) -> dict[str, Any]:
	'''
	Funzione che come parametro riceve esplicitamente series_id (int), ovvero l'ID della serie da aggiornare,
	e item (SeriesUpdate), cioè i nuovi dati validati tramite il modello Pydantic SeriesUpdate,
	oltre a ricevere implicitamente l'istanza del modulo e ha tipo di ritorno dict[str, Any].
	Si occupa di modificare una serie già presente nell'archivio.
	In particolare utilizza model_dump(exclude_unset=True) per ottenere solamente i campi effettivamente inviati
	nella richiesta, evitando di sovrascrivere gli altri dati della serie.
	Se viene sollevata una ValueError restituisce HTTP 422, mentre se la serie non esiste restituisce HTTP 404.
	'''
	try:
		updated = storage.update_item("series", series_id, item.model_dump(exclude_unset=True))
	except ValueError as error:
		raise HTTPException(status_code=422, detail=str(error)) from error

	if updated is None:
		raise HTTPException(status_code=404, detail="Series not found")
	return updated



@router.delete("/series/{series_id}", status_code=204)
def delete_series(series_id: int) -> None:
	'''
	Funzione che come parametro riceve esplicitamente series_id (int), cioè l'identificativo della serie da eliminare,
	oltre a ricevere implicitamente l'istanza del modulo e ha tipo di ritorno None.
	Si occupa di eliminare una serie dall'archivio tramite storage.delete_item().
	In particolare, se la serie è collegata ad altri elementi e l'eliminazione non può essere effettuata,
	può essere sollevata una ConflictError, che viene convertita in un errore HTTP 409.
	Se invece la serie non viene trovata restituisce HTTP 404.
	Il codice HTTP 204 indica che l'operazione è stata completata senza restituire un contenuto nella risposta.
	'''
	try:
		deleted = storage.delete_item("series", series_id)
	except storage.ConflictError as error:
		raise HTTPException(status_code=409, detail=str(error)) from error

	if deleted is None:
		raise HTTPException(status_code=404, detail="Series not found")


# -------------------- GESTIONE DEI FUMETTI --------------------

@router.get("/comics")
def list_comics() -> list[dict[str, Any]]:
	'''
	Funzione che come parametro riceve implicitamente solo l'istanza del modulo e ha tipo di ritorno list[dict[str, Any]].
	Restituisce la lista di tutti i fumetti presenti nell'archivio richiamando storage.get_all().
	'''
	return storage.get_all("comics")


@router.post("/comics", status_code=201)
def create_comic(item: ComicCreate) -> dict[str, Any]:
	'''
	Funzione che come parametro riceve esplicitamente item (ComicCreate), ovvero i dati del nuovo fumetto
	validati tramite il modello Pydantic ComicCreate, oltre a ricevere implicitamente l'istanza del modulo
	e ha tipo di ritorno dict[str, Any].
	Si occupa di aggiungere un nuovo fumetto all'archivio tramite storage.create_item().
	In caso di conflitto restituisce HTTP 409, mentre se i dati non rispettano i requisiti previsti restituisce HTTP 422.
	Il codice HTTP 201 indica che il fumetto è stato creato correttamente.
	'''
	try:
		return storage.create_item("comics", item.model_dump())
	except storage.ConflictError as error:
		raise HTTPException(status_code=409, detail=str(error)) from error
	except ValueError as error:
		raise HTTPException(status_code=422, detail=str(error)) from error


@router.get("/comics/{comic_id}")
def get_comic(comic_id: int) -> dict[str, Any]:
	'''
	Funzione che come parametro riceve esplicitamente comic_id (int), ovvero l'identificativo del fumetto da recuperare,
	oltre a ricevere implicitamente l'istanza del modulo e ha tipo di ritorno dict[str, Any].
	Recupera un singolo fumetto tramite storage.get_by_id().
	Se il fumetto non viene trovato restituisce un errore HTTP 404, altrimenti restituisce i suoi dati.
	'''
	comic = storage.get_by_id("comics", comic_id)
	if comic is None:
		raise HTTPException(status_code=404, detail="Comic not found")
	return comic


@router.patch("/comics/{comic_id}")
def update_comic(comic_id: int, item: ComicUpdate) -> dict[str, Any]:
	'''
	Funzione che come parametro riceve esplicitamente comic_id (int), cioè l'ID del fumetto da aggiornare,
	e item (ComicUpdate), contenente i dati da modificare validati tramite Pydantic,
	oltre a ricevere implicitamente l'istanza del modulo e ha tipo di ritorno dict[str, Any].
	Si occupa di aggiornare un fumetto già presente nell'archivio.
	In particolare utilizza model_dump(exclude_unset=True) per ottenere solamente i campi specificati nella richiesta PATCH.
	In caso di ConflictError restituisce HTTP 409, mentre in caso di ValueError restituisce HTTP 422.
	Se il fumetto non viene trovato restituisce HTTP 404, altrimenti restituisce i dati aggiornati.
	'''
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
	'''
	Funzione che come parametro riceve esplicitamente comic_id (int), ovvero l'identificativo del fumetto da eliminare,
	oltre a ricevere implicitamente l'istanza del modulo e ha tipo di ritorno None.
	Elimina il fumetto dall'archivio richiamando storage.delete_item().
	Se il fumetto non viene trovato restituisce un errore HTTP 404.
	In caso di eliminazione corretta non restituisce alcun contenuto, come previsto dal codice HTTP 204.
	'''
	if storage.delete_item("comics", comic_id) is None:
		raise HTTPException(status_code=404, detail="Comic not found")


# -------------------- GESTIONE DELLA WISHLIST --------------------

@router.get("/wishlist")
def list_wishlist() -> list[dict[str, Any]]:
	'''
	Funzione che come parametro riceve implicitamente solo l'istanza del modulo e ha tipo di ritorno list[dict[str, Any]].
	Restituisce tutti gli elementi presenti nella wishlist richiamando storage.get_all().
	'''
	return storage.get_all("wishlist")


@router.post("/wishlist", status_code=201)
def create_wishlist(item: WishlistCreate) -> dict[str, Any]:
	'''
	Funzione che come parametro riceve esplicitamente item (WishlistCreate), cioè i dati del nuovo elemento
	da aggiungere alla wishlist, validati tramite il modello Pydantic WishlistCreate,
	oltre a ricevere implicitamente l'istanza del modulo e ha tipo di ritorno dict[str, Any].
	Si occupa di inserire un nuovo elemento nella wishlist tramite storage.create_item().
	In caso di conflitto restituisce HTTP 409, mentre in caso di ValueError restituisce HTTP 422.
	Il codice HTTP 201 indica che l'elemento è stato creato correttamente.
	'''
	try:
		return storage.create_item("wishlist", item.model_dump())
	except storage.ConflictError as error:
		raise HTTPException(status_code=409, detail=str(error)) from error
	except ValueError as error:
		raise HTTPException(status_code=422, detail=str(error)) from error


@router.get("/wishlist/{wishlist_id}")
def get_wishlist(wishlist_id: int) -> dict[str, Any]:
	'''
	Funzione che come parametro riceve esplicitamente wishlist_id (int), ovvero l'identificativo dell'elemento
	della wishlist da recuperare, oltre a ricevere implicitamente l'istanza del modulo
	e ha tipo di ritorno dict[str, Any].
	Recupera un singolo elemento della wishlist tramite storage.get_by_id().
	Se l'elemento non viene trovato restituisce HTTP 404, altrimenti restituisce il relativo dizionario.
	'''
	wishlist = storage.get_by_id("wishlist", wishlist_id)
	if wishlist is None:
		raise HTTPException(status_code=404, detail="Wishlist entry not found")
	return wishlist


@router.patch("/wishlist/{wishlist_id}")
def update_wishlist(wishlist_id: int, item: WishlistUpdate) -> dict[str, Any]:
	'''
	Funzione che come parametro riceve esplicitamente wishlist_id (int), ovvero l'ID dell'elemento da aggiornare,
	e item (WishlistUpdate), contenente i nuovi dati validati tramite il modello Pydantic,
	oltre a ricevere implicitamente l'istanza del modulo e ha tipo di ritorno dict[str, Any].
	Si occupa di aggiornare un elemento già presente nella wishlist.
	In particolare utilizza model_dump(exclude_unset=True) per ottenere solamente i campi specificati nella richiesta,
	mantenendo invariati tutti gli altri dati.
	In caso di ConflictError restituisce HTTP 409, mentre in caso di ValueError restituisce HTTP 422.
	Se l'elemento non viene trovato restituisce HTTP 404, altrimenti restituisce i dati aggiornati.
	'''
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
	'''
	Funzione che come parametro riceve esplicitamente wishlist_id (int), ovvero l'identificativo dell'elemento
	della wishlist da eliminare, oltre a ricevere implicitamente l'istanza del modulo e ha tipo di ritorno None.
	Elimina l'elemento dalla wishlist tramite storage.delete_item().
	Se l'elemento non viene trovato restituisce HTTP 404.
	In caso di eliminazione corretta non viene restituito alcun contenuto, come previsto dal codice HTTP 204.
	'''
	if storage.delete_item("wishlist", wishlist_id) is None:
		raise HTTPException(status_code=404, detail="Wishlist entry not found")
