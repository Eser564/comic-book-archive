# Importa APIRouter per definire le rotte del modulo e Request per accedere alle informazioni della richiesta HTTP ricevuta.
from fastapi import APIRouter, Request

# Importa Path per gestire i percorsi delle cartelle e dei file del progetto.
from pathlib import Path

# Importa HTMLResponse per indicare che le rotte restituiscono pagine HTML e RedirectResponse per reindirizzare il client verso un altro indirizzo.
from fastapi.responses import HTMLResponse, RedirectResponse

# Importa Jinja2Templates per configurare e utilizzare i template HTML attraverso il motore di rendering Jinja2.
from fastapi.templating import Jinja2Templates

# Importa load_data per recuperare i dati dell'archivio dal sistema di storage.
from storage import load_data

# Calcola il percorso assoluto della directory principale del progetto partendo dalla posizione di questo file.
# In particolare, resolve() restituisce il percorso assoluto e parent.parent risale di due livelli nella struttura delle cartelle.
BASE_DIR = Path(__file__).resolve().parent.parent

# Definisce il percorso della cartella templates, che si trova nella directory principale del progetto.
TEMPLATES_DIR = BASE_DIR / "templates"

# Inizializza il motore di template Jinja2 specificando la cartella in cui si trovano i file HTML da utilizzare.
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

# Crea il router dedicato alle pagine HTML dell'applicazione.
# include_in_schema=False permette di escludere queste rotte dalla documentazione automatica OpenAPI di FastAPI.
router = APIRouter(include_in_schema=False)


@router.get('/')
def home() -> RedirectResponse:
	'''
	Funzione che come parametro riceve implicitamente solo l'istanza del modulo e ha tipo di ritorno RedirectResponse.
	Si occupa di reindirizzare l'utente dalla pagina principale alla sezione dedicata ai fumetti.
	In particolare restituisce un RedirectResponse verso l'indirizzo '/comics' con codice HTTP 307,
	che indica un reindirizzamento temporaneo mantenendo il metodo HTTP e il body della richiesta originale.
	'''
	return RedirectResponse(url='/comics', status_code=307)


@router.get('/comics', response_class=HTMLResponse)
def comics_page(request: Request) -> HTMLResponse:
	'''
	Funzione che come parametro riceve esplicitamente request (Request), ovvero la richiesta HTTP ricevuta dal server,
	oltre a ricevere implicitamente l'istanza del modulo e ha tipo di ritorno HTMLResponse.
	Si occupa di caricare e preparare tutti i dati necessari per visualizzare la pagina principale dell'archivio fumetti.
	In particolare carica l'archivio tramite load_data(), crea un dizionario per associare ogni serie al proprio ID,
	raccoglie le valutazioni dei fumetti che non sono None e calcola le statistiche generali dell'archivio.
	Successivamente prepara il context, cioè il dizionario contenente i dati da passare al template HTML,
	e restituisce la pagina comics.html renderizzata tramite Jinja2.
	'''

	# Carica dal sistema di storage tutti i dati dell'archivio, comprese serie, fumetti e wishlist.
	archive = load_data()

	# Crea un dizionario in cui ogni serie viene associata al proprio ID.
	# In questo modo è possibile recuperare rapidamente i dati di una serie conoscendo il suo identificativo.
	series_by_id = {series['id']: series for series in archive['series']}

	# Crea una lista contenente esclusivamente le valutazioni dei fumetti che hanno una valutazione assegnata.
	# I valori None vengono esclusi per evitare di considerarli nel calcolo della media.
	ratings = [comic['rating'] for comic in archive['comics'] if comic['rating'] is not None]

	# Dizionario contenente le statistiche generali dell'archivio.
	# Le funzioni sum() utilizzate con le condizioni booleane contano gli elementi per cui la condizione è True.
	stats = {
		'series_count': len(archive['series']),
		'comics_count': len(archive['comics']),
		'unread_count': sum(comic['status'] == 'unread' for comic in archive['comics']),
		'reading_count': sum(comic['status'] == 'reading' for comic in archive['comics']),
		'read_count': sum(comic['status'] == 'read' for comic in archive['comics']),

		# Calcola la media delle valutazioni e la arrotonda a una cifra decimale.
		# Se non sono presenti valutazioni, assegna None per evitare una divisione per zero.
		'average_rating': round(sum(ratings) / len(ratings), 1) if ratings else None,

		'wishlist_count': len(archive['wishlist']),

		# Somma i prezzi obiettivo di tutti gli elementi presenti nella wishlist.
		'wishlist_total': sum(item['target_price'] for item in archive['wishlist']),
	}

	# Prepara il dizionario context che verrà passato al template Jinja2.
	# L'operatore ** espande tutte le chiavi e i relativi valori già presenti nel dizionario archive.
	context = {
		**archive,
		'series_by_id': series_by_id,
		'status_labels': {'unread': 'To-Read', 'reading': 'Reading', 'read': 'Completed'},
		'stats': stats,
	}

	# Renderizza il template comics.html passando la richiesta HTTP e tutti i dati preparati nel context.
	# Il risultato è una risposta HTML che verrà visualizzata dal browser.
	return templates.TemplateResponse(request=request, name='comics.html', context=context)
