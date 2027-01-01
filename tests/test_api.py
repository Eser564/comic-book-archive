import pytest	# Importa pytest per realizzare ed eseguire i test automatici e utilizzare fixture e parametrizzazioni.
from fastapi.testclient import TestClient	# Importa TestClient per simulare le richieste HTTP all'applicazione FastAPI durante i test.

import storage	# Importa il modulo storage per poter modificare temporaneamente il percorso del file contenente i dati.
from main import app	# Importa l'istanza principale dell'applicazione FastAPI da sottoporre ai test.

SERIES = {"title": "Berserk", "publisher": "Planet Manga", "genre": "Dark fantasy"}	# Definisce un dizionario contenente i dati di una serie utilizzata come esempio nei test.


@pytest.fixture
def client(tmp_path, monkeypatch):
	"""
	Fixture che crea un client di test per interagire con l'applicazione FastAPI.

	Come parametri riceve tmp_path, che permette di utilizzare una directory temporanea, e monkeypatch, che permette di modificare temporaneamente attributi e comportamenti durante i test.
	Restituisce un'istanza di TestClient.
	In particolare, modifica il percorso del file utilizzato dal modulo storage, in modo che i test lavorino su un archivio temporaneo senza modificare quello originale.
	Successivamente crea il client di test e lo restituisce tramite yield.
	"""
	monkeypatch.setattr(storage, "DATA_FILE", tmp_path / "archive.json")	# Modifica temporaneamente DATA_FILE impostandolo sul file archive.json presente nella directory temporanea.
	with TestClient(app) as test_client:	# Crea un client di test associato all'applicazione FastAPI.
		yield test_client	# Restituisce il client di test, permettendo di effettuare richieste HTTP all'applicazione.


@pytest.fixture
def series_id(client):
	"""
	Fixture che crea una serie e ne restituisce l'identificativo.

	Come parametro riceve il client di test e ha tipo di ritorno int.
	In particolare, invia una richiesta POST all'endpoint /api/series passando il dizionario SERIES in formato JSON.
	Controlla che la risposta abbia codice HTTP 201, che indica la corretta creazione della risorsa.
	Infine restituisce l'identificativo della serie ottenuto dalla risposta.
	"""
	response = client.post("/api/series", json=SERIES)	# Invia una richiesta POST per creare una nuova serie utilizzando i dati definiti in SERIES.
	assert response.status_code == 201	# Verifica che la serie sia stata creata correttamente.
	return response.json()["id"]	# Restituisce l'identificativo della serie presente nella risposta JSON.


def comic(sid, **changes):
	"""
	Funzione che crea un dizionario contenente i dati di un fumetto.

	Come parametri riceve sid, ovvero l'identificativo della serie a cui appartiene il fumetto, e **changes, che permette di specificare o sovrascrivere altri valori.
	Ha tipo di ritorno dict.
	In particolare, crea un dizionario con i dati predefiniti di un fumetto e utilizza l'operatore di unpacking per applicare eventuali modifiche passate come argomenti.
	"""
	return {"series_id": sid, "volume_number": 1, "author": "Kentaro Miura", "status": "unread", **changes}	# Restituisce il dizionario con i dati del fumetto e gli eventuali valori personalizzati.


def wish(sid, **changes):
	"""
	Funzione che crea un dizionario contenente i dati di un elemento della lista dei desideri.

	Come parametri riceve sid, ovvero l'identificativo della serie a cui appartiene il volume, e **changes, che permette di specificare o sovrascrivere altri valori.
	Ha tipo di ritorno dict.
	In particolare, crea un dizionario con i dati predefiniti dell'elemento della wishlist e applica eventuali modifiche passate come argomenti.
	"""
	return {"series_id": sid, "volume_number": 2, "target_price": 5.5, **changes}	# Restituisce il dizionario con i dati dell'elemento della wishlist e gli eventuali valori personalizzati.


def test_pages(client):
	"""
	Funzione che verifica il corretto funzionamento delle pagine principali dell'applicazione.

	Come parametro riceve il client di test e non ha un tipo di ritorno esplicitamente dichiarato.
	In particolare, controlla che la richiesta GET alla pagina principale restituisca un redirect con codice 307 senza seguirlo automaticamente.
	Successivamente verifica che la pagina /comics sia raggiungibile e restituisca codice HTTP 200.
	"""
	assert client.get("/", follow_redirects=False).status_code == 307	# Verifica che la pagina principale restituisca un redirect temporaneo.
	assert client.get("/comics").status_code == 200	# Verifica che la pagina dedicata ai fumetti sia raggiungibile correttamente.


def test_series_crud(client, series_id):
	"""
	Funzione che verifica le operazioni CRUD relative alle serie.

	Come parametri riceve il client di test e l'identificativo di una serie creata tramite la fixture series_id.
	Non ha un tipo di ritorno esplicitamente dichiarato.
	In particolare, verifica le operazioni di lettura, aggiornamento ed eliminazione di una serie.
	Controlla anche che, dopo l'eliminazione, la serie non sia più disponibile.
	"""
	url = f"/api/series/{series_id}"	# Costruisce l'indirizzo dell'endpoint relativo alla serie utilizzando il suo identificativo.
	assert client.get(url).json()["title"] == "Berserk"	# Verifica che la richiesta GET restituisca la serie corretta.
	updated = client.patch(url, json={"genre": "Seinen"}).json()	# Invia una richiesta PATCH per modificare il genere della serie e salva la risposta JSON.
	assert (updated["genre"], updated["title"]) == ("Seinen", "Berserk")	# Verifica che il genere sia stato aggiornato e che il titolo sia rimasto invariato.
	assert len(client.get("/api/series").json()) == 1	# Verifica che la lista delle serie contenga un solo elemento.
	assert client.delete(url).status_code == 204	# Elimina la serie e verifica che la risposta abbia codice HTTP 204.
	assert client.get(url).status_code == 404	# Verifica che la serie eliminata non sia più disponibile e restituisca codice HTTP 404.


@pytest.mark.parametrize("path, make, change", [
	("/api/comics", comic, {"status": "reading"}),
	("/api/wishlist", wish, {"target_price": 8.5}),
])
def test_item_crud(client, series_id, path, make, change):
	"""
	Funzione parametrizzata che verifica le operazioni CRUD sui fumetti e sugli elementi della wishlist.

	Come parametri riceve il client di test, l'identificativo della serie, il percorso dell'endpoint, la funzione utilizzata per creare i dati e le modifiche da applicare.
	Non ha un tipo di ritorno esplicitamente dichiarato.
	In particolare, grazie a pytest.mark.parametrize, la funzione viene eseguita più volte utilizzando dati differenti.
	Una prima esecuzione riguarda i fumetti, mentre una seconda riguarda gli elementi della lista dei desideri.
	Per ciascun elemento verifica la creazione, la lettura, l'aggiornamento e l'eliminazione.
	"""
	created = client.post(path, json=make(series_id))	# Invia una richiesta POST per creare un elemento utilizzando la funzione make e l'identificativo della serie.
	assert created.status_code == 201	# Verifica che l'elemento sia stato creato correttamente.
	url = f"{path}/{created.json()['id']}"	# Costruisce l'indirizzo dell'elemento appena creato utilizzando il suo identificativo.
	assert client.get(url).status_code == 200	# Verifica che l'elemento sia raggiungibile tramite una richiesta GET.
	updated = client.patch(url, json=change)	# Invia una richiesta PATCH per aggiornare l'elemento utilizzando le modifiche specificate.
	assert updated.status_code == 200	# Verifica che l'aggiornamento sia stato completato correttamente.
	assert change.items() <= updated.json().items()	# Verifica che tutti i valori modificati siano effettivamente presenti nella risposta JSON.
	assert len(client.get(path).json()) == 1	# Verifica che la lista dell'endpoint contenga un solo elemento.
	assert client.delete(url).status_code == 204	# Elimina l'elemento e verifica che la risposta abbia codice HTTP 204.
	assert client.get(url).status_code == 404	# Verifica che l'elemento eliminato non sia più disponibile.


def test_duplicates_and_linked_series(client, series_id):
	"""
	Funzione che verifica la gestione dei duplicati e dei collegamenti tra le risorse.

	Come parametri riceve il client di test e l'identificativo di una serie.
	Non ha un tipo di ritorno esplicitamente dichiarato.
	In particolare, crea un fumetto e verifica che non sia possibile creare un secondo fumetto con la stessa serie e lo stesso numero di volume.
	Verifica inoltre che non sia possibile inserire nella wishlist un volume già presente e che non sia possibile eliminare una serie ancora utilizzata da altre risorse.
	"""
	assert client.post("/api/comics", json=comic(series_id)).status_code == 201	# Crea un fumetto e verifica che l'operazione venga completata correttamente.
	assert client.post("/api/comics", json=comic(series_id)).status_code == 409	# Prova a creare un fumetto duplicato e verifica che venga restituito il codice HTTP 409.
	assert client.post("/api/wishlist", json=wish(series_id, volume_number=1)).status_code == 409	# Prova ad aggiungere alla wishlist un volume già presente nella collezione e verifica che venga segnalato un conflitto.
	assert client.delete(f"/api/series/{series_id}").status_code == 409	# Prova a eliminare una serie ancora collegata ad altre risorse e verifica che l'operazione venga impedita.


@pytest.mark.parametrize("path, make, changes", [
	("/api/comics", comic, {"series_id": 999}),
	("/api/comics", comic, {"rating": 0}),
	("/api/comics", comic, {"rating": 11}),
	("/api/comics", comic, {"status": "finished"}),
	("/api/comics", comic, {"extra": "field"}),
	("/api/wishlist", wish, {"target_price": 0}),
])
def test_invalid_data(client, series_id, path, make, changes):
	"""
	Funzione parametrizzata che verifica il comportamento dell'applicazione quando vengono inviati dati non validi.

	Come parametri riceve il client di test, l'identificativo della serie, il percorso dell'endpoint, la funzione che genera i dati e le modifiche da applicare.
	Non ha un tipo di ritorno esplicitamente dichiarato.
	In particolare, pytest.mark.parametrize permette di eseguire il test con diverse combinazioni di dati non validi.
	Vengono verificati casi come l'utilizzo di una serie inesistente, valutazioni fuori dall'intervallo consentito, stati di lettura non validi, campi aggiuntivi non ammessi e prezzi non validi.
	Per ogni caso viene controllato che l'applicazione restituisca codice HTTP 422 e che nessun elemento venga aggiunto alla lista.
	"""
	assert client.post(path, json=make(series_id, **changes)).status_code == 422	# Invia una richiesta POST con dati non validi e verifica che venga restituito il codice HTTP 422.
	assert client.get(path).json() == []	# Verifica che la richiesta non abbia modificato la lista delle risorse.


@pytest.mark.parametrize("path", ["/api/series/999", "/api/comics/999", "/api/wishlist/999"])
def test_unknown_id(client, path):
	"""
	Funzione parametrizzata che verifica la gestione degli identificativi inesistenti.

	Come parametri riceve il client di test e il percorso dell'endpoint da verificare.
	Non ha un tipo di ritorno esplicitamente dichiarato.
	In particolare, il test viene eseguito utilizzando gli endpoint delle serie, dei fumetti e della wishlist.
	Per ogni endpoint verifica che una richiesta GET e una richiesta DELETE relative a un identificativo inesistente restituiscano codice HTTP 404.
	"""
	assert client.get(path).status_code == 404	# Verifica che la richiesta GET relativa a una risorsa inesistente restituisca codice HTTP 404.
	assert client.delete(path).status_code == 404	# Verifica che anche il tentativo di eliminazione di una risorsa inesistente restituisca codice HTTP 404.


def test_corrupted_file_stops_startup(tmp_path, monkeypatch):
	"""
	Funzione che verifica il comportamento dell'applicazione quando il file contenente i dati è danneggiato.

	Come parametri riceve tmp_path, che permette di utilizzare una directory temporanea, e monkeypatch, che permette di modificare temporaneamente il percorso del file utilizzato dal modulo storage.
	Non ha un tipo di ritorno esplicitamente dichiarato.
	In particolare, crea un file archive.json contenente dati JSON non validi e modifica temporaneamente DATA_FILE affinché il modulo storage utilizzi quel file.
	Successivamente prova ad avviare il client di test e verifica che venga sollevata un'eccezione RuntimeError durante l'avvio dell'applicazione.
	"""
	broken = tmp_path / "archive.json"	# Definisce il percorso del file JSON danneggiato all'interno della directory temporanea.
	broken.write_text("{broken", encoding="utf-8")	# Scrive nel file una stringa che non rappresenta un documento JSON valido.
	monkeypatch.setattr(storage, "DATA_FILE", broken)	# Modifica temporaneamente DATA_FILE impostandolo sul percorso del file danneggiato.
	with pytest.raises(RuntimeError), TestClient(app):	# Verifica che durante l'avvio dell'applicazione venga sollevata un'eccezione RuntimeError.
		pass	# Non esegue ulteriori operazioni, poiché il test verifica esclusivamente il comportamento durante l'avvio.
