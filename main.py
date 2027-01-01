from contextlib import asynccontextmanager	# Importa asynccontextmanager per definire una funzione asincrona che gestisce il ciclo di vita dell'applicazione.
from pathlib import Path	# Importa Path per lavorare con i percorsi dei file e delle directory.

from fastapi import FastAPI, Request	# Importa FastAPI per creare l'applicazione web e Request per gestire le richieste HTTP.
from fastapi.exceptions import RequestValidationError	# Importa RequestValidationError per intercettare gli errori che si verificano durante la validazione dei dati ricevuti.
from fastapi.responses import JSONResponse	# Importa JSONResponse per restituire risposte HTTP in formato JSON.
from fastapi.staticfiles import StaticFiles	# Importa StaticFiles per rendere disponibili i file statici dell'applicazione.

from routers import api, views	# Importa i router che gestiscono rispettivamente le API e le pagine dell'applicazione.
from storage import load_data	# Importa la funzione load_data che carica i dati dell'archivio.

BASE_DIR = Path(__file__).parent	# Definisce il percorso della directory in cui si trova questo file.

@asynccontextmanager
async def lifespan(app: FastAPI):
	"""
	Funzione asincrona che gestisce il ciclo di vita dell'applicazione FastAPI.

	Come parametro riceve l'istanza dell'applicazione FastAPI e non ha un tipo di ritorno esplicitamente dichiarato.
	In particolare, viene eseguita la funzione load_data() prima che l'applicazione inizi a gestire le richieste.
	Successivamente yield permette all'applicazione di funzionare normalmente.
	"""
	load_data()	# Carica i dati salvati nell'archivio all'avvio dell'applicazione.
	yield	# Permette all'applicazione di iniziare a gestire le richieste.

app = FastAPI(title="Comic Book Archive", version="1.0.0", lifespan=lifespan)	# Crea l'istanza principale dell'applicazione FastAPI, specificando il titolo, la versione e la funzione che gestisce il ciclo di vita.

@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, error: RequestValidationError):
	"""
	Funzione asincrona che gestisce gli errori di validazione delle richieste HTTP.

	Come parametri riceve la richiesta HTTP e l'errore di validazione generato da FastAPI.
	Non ha un tipo di ritorno esplicitamente dichiarato.
	In particolare, viene utilizzata per personalizzare il formato delle risposte restituite quando i dati inviati dall'utente non rispettano i requisiti definiti nei modelli Pydantic.
	"""
	errors = [{"loc": e["loc"], "msg": e["msg"]} for e in error.errors()]	# Crea una lista contenente le informazioni principali di ogni errore, ovvero la posizione del dato che ha causato il problema e il relativo messaggio.
	return JSONResponse(status_code=422, content={"detail": errors})	# Restituisce una risposta JSON con codice HTTP 422 (Unprocessable Entity) contenente la lista degli errori di validazione.

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")	# Collega la directory static all'indirizzo /static, rendendo accessibili i file statici come CSS, JavaScript e immagini.

app.include_router(views.router)	# Registra il router delle viste, che gestisce le pagine HTML dell'applicazione.
app.include_router(api.router)	# Registra il router delle API, che gestisce le richieste e le operazioni sui dati dell'archivio.
