from typing import Annotated, Any, Literal # importazione di tipi avanzati per supportare controlli statici e rendere il codice più leggibile.
'''
Tipi importati:
Annotated permette di associare metadati e vincoli ad un tipo
Any corrisponde ad un tipo generico (cioè accetta qualsiasi valore)
Literal corrisponde ad un tipo che può assumere solo determinati valori specifici
'''
from pydantic import AnyHttpUrl, BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints, model_validator # importazione di classi e funzioni da Pydantic necessarie per creare modelli, validare dati, definire vincoli sui campi e controllare l'integrità dell'archivio.
'''
Elementi importati:
AnyHttpUrl corrisponde ad un tipo che valida indirizzi URL HTTP o HTTPS
BaseModel corrisponde alla classe base per creare modelli Pydantic con validazione automatica dei dati
BeforeValidator permette di eseguire una funzione di validazione prima della validazione standard
ConfigDict permette di configurare il comportamento dei modelli Pydantic
Field permette di definire vincoli, valori di default e altre impostazioni per i campi dei modelli
StringConstraints permette di definire vincoli sulle stringhe (lunghezza minima, rimozione spazi, ecc.)
model_validator permette di definire un validatore personalizzato a livello di modello
'''


ReadingStatus = Literal["unread", "reading", "read"] # Definisce i possibili stati di lettura di un fumetto: non letto, in lettura e letto.
NonBlankText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)] # Definisce un tipo stringa personalizzato che rimuove gli spazi iniziali e finali e richiede almeno un carattere.


def normalize_optional_url(value: Any) -> Any:
	'''
	Come parametro riceve esplicitamente value (Any) e ha tipo di ritorno Any.
	Normalizza un URL opzionale prima della validazione Pydantic.
	In particolare, se il valore ricevuto è una stringa rimuove gli spazi iniziali e finali tramite strip().
	Se dopo la rimozione degli spazi la stringa è vuota restituisce None, altrimenti restituisce la stringa modificata.
	Se il valore non è una stringa lo restituisce senza modificarlo.
	'''
	if isinstance(value, str):
		value = value.strip()
		return value or None
	return value


ShopURL = Annotated[AnyHttpUrl | None, BeforeValidator(normalize_optional_url)] # Definisce un tipo URL opzionale che accetta indirizzi HTTP/HTTPS oppure None. Prima della validazione standard esegue normalize_optional_url() per eliminare spazi e gestire stringhe vuote.


class Series(BaseModel):
	'''
	Classe che eredita da BaseModel di Pydantic e rappresenta una serie di fumetti presente nell'archivio.
	In particolare definisce i campi id, title, publisher e genre, imponendo che l'ID sia un intero positivo
	e che titolo, editore e genere siano stringhe non vuote tramite NonBlankText.
	'''
	id: int = Field(..., gt=0)
	title: NonBlankText
	publisher: NonBlankText
	genre: NonBlankText


class Comic(BaseModel):
	'''
	Classe che eredita da BaseModel di Pydantic e rappresenta un singolo fumetto appartenente ad una serie.
	In particolare definisce ID, riferimento alla serie, numero del volume, autore, stato di lettura, valutazione e URL della copertina.
	Impone che ID, series_id e volume_number siano interi positivi, che author sia una stringa non vuota,
	che status corrisponda ad uno dei valori definiti in ReadingStatus e che rating sia un numero compreso tra 1 e 10 oppure None.
	cover_url è invece un URL HTTP/HTTPS opzionale.
	'''
	id: int = Field(..., gt=0)
	series_id: int = Field(..., gt=0)
	volume_number: int = Field(..., gt=0)
	author: NonBlankText
	status: ReadingStatus
	rating: int | None = Field(default=None, ge=1, le=10)
	cover_url: ShopURL = None


class Wishlist(BaseModel):
	'''
	Classe che eredita da BaseModel di Pydantic e rappresenta un fumetto inserito nella lista dei desideri.
	In particolare definisce ID, riferimento alla serie, numero del volume, prezzo obiettivo e URL del negozio.
	Impone che ID, series_id e volume_number siano interi positivi e che target_price sia un numero maggiore di zero
	(escludendo valori infiniti e NaN).
	shop_url è un URL HTTP/HTTPS opzionale che permette di memorizzare il collegamento al negozio.
	'''
	id: int = Field(..., gt=0)
	series_id: int = Field(..., gt=0)
	volume_number: int = Field(..., gt=0)
	target_price: float = Field(..., gt=0, allow_inf_nan=False)
	shop_url: ShopURL = None


class IdCounters(BaseModel):
	'''
	Classe che eredita da BaseModel di Pydantic e rappresenta i contatori degli ID utilizzati nell'archivio.
	In particolare mantiene il prossimo ID disponibile per ciascuna entità (series, comics, wishlist),
	inizializzando ogni contatore a 1 e imponendo che tutti i valori siano interi positivi.
	'''
	series: int = Field(default=1, gt=0)
	comics: int = Field(default=1, gt=0)
	wishlist: int = Field(default=1, gt=0)


class Archive(BaseModel):
	'''
	Classe che eredita da BaseModel di Pydantic e rappresenta la struttura completa dell'archivio dei fumetti.
	In particolare contiene le liste delle serie, dei fumetti e degli elementi nella lista dei desideri,
	oltre ai contatori next_ids per la gestione degli ID.
	Utilizza ConfigDict(extra="forbid") per impedire la presenza di campi non definiti nel modello
	e model_validator() per verificare l'integrità complessiva dei dati prima di accettare l'archivio.
	'''
	model_config = ConfigDict(extra="forbid")

	series: list[Series] = Field(default_factory=list)
	comics: list[Comic] = Field(default_factory=list)
	wishlist: list[Wishlist] = Field(default_factory=list)
	next_ids: IdCounters = Field(default_factory=IdCounters)

	@model_validator(mode="after")
	def validate_integrity(self) -> "Archive":
		'''
		Come parametro riceve implicitamente solo l'istanza della classe Archive e ha tipo di ritorno Archive.
		Valida l'integrità complessiva dei dati presenti nell'archivio dopo la validazione dei singoli campi.
		In particolare, percorre le entità series, comics e wishlist verificando che non siano presenti ID duplicati.
		Successivamente controlla che il contatore next_ids di ogni entità sia maggiore dell'ID massimo già presente
		e se necessario lo aggiorna automaticamente.
		Infine recupera gli ID di tutte le serie e verifica che ogni fumetto e ogni elemento della lista dei desideri
		faccia riferimento ad una serie esistente.
		Controlla inoltre che non siano presenti volumi duplicati tra comics e wishlist utilizzando una tupla
		formata da series_id e volume_number come chiave identificativa.
		In caso di violazione di uno dei controlli solleva ValueError, altrimenti restituisce l'istanza Archive validata.
		'''
		for entity_name, items in (
			("series", self.series),
			("comics", self.comics),
			("wishlist", self.wishlist),
		):
			ids = [item.id for item in items]
			if len(ids) != len(set(ids)):
				raise ValueError(f"Duplicate IDs found in {entity_name}.")

			counter = getattr(self.next_ids, entity_name)
			if counter <= max(ids, default=0):
				setattr(self.next_ids, entity_name, max(ids) + 1)

		series_ids = {series.id for series in self.series}
		seen_volumes: set[tuple[int, int]] = set()
		for entity_name, items in (("comics", self.comics), ("wishlist", self.wishlist)):
			for item in items:
				if item.series_id not in series_ids:
					raise ValueError(
						f"{entity_name} item {item.id} references missing series {item.series_id}."
					)

				volume_key = (item.series_id, item.volume_number)
				if volume_key in seen_volumes:
					raise ValueError(
						f"Volume {item.volume_number} of series {item.series_id} appears more than once."
					)
				seen_volumes.add(volume_key)

		return self


class InputModel(BaseModel):
	'''
	Classe base che eredita da BaseModel di Pydantic e viene utilizzata come modello comune per tutti i dati in ingresso alle API.
	In particolare utilizza ConfigDict(extra="forbid") per impedire che vengano inviati campi non previsti
	nei modelli di creazione, modifica e importazione.
	'''
	model_config = ConfigDict(extra="forbid")


class ArchiveImport(InputModel):
	'''
	Classe che eredita da InputModel e rappresenta la struttura dei dati ricevuti durante l'importazione di un archivio.
	In particolare contiene le liste complete di serie, fumetti e lista dei desideri,
	oltre al campo next_ids opzionale per importare anche i contatori degli ID.
	Utilizza i modelli Series, Comic, Wishlist e IdCounters per validare automaticamente i dati importati.
	'''
	series: list[Series]
	comics: list[Comic]
	wishlist: list[Wishlist]
	next_ids: IdCounters | None = None


class SeriesCreate(InputModel):
	'''
	Classe che eredita da InputModel e definisce i dati necessari per creare una nuova serie.
	In particolare contiene titolo, editore e genere, tutti obbligatori e validati tramite NonBlankText.
	Non contiene il campo ID perché viene assegnato automaticamente dal sistema.
	'''
	title: NonBlankText
	publisher: NonBlankText
	genre: NonBlankText


class SeriesUpdate(InputModel):
	'''
	Classe che eredita da InputModel e definisce i dati utilizzati per modificare una serie già esistente.
	In particolare contiene i campi title, publisher e genre con valore di default None,
	consentendo di specificare solamente i campi che si desidera aggiornare.
	I valori inseriti vengono comunque validati tramite NonBlankText.
	'''
	title: NonBlankText = None
	publisher: NonBlankText = None
	genre: NonBlankText = None


class ComicCreate(InputModel):
	'''
	Classe che eredita da InputModel e definisce i dati necessari per aggiungere un nuovo fumetto all'archivio.
	In particolare contiene il riferimento alla serie, il numero del volume, l'autore e lo stato di lettura,
	oltre alla valutazione e all'URL della copertina che sono opzionali.
	Impone che series_id e volume_number siano interi positivi, che author sia una stringa non vuota
	e che rating, se presente, sia compreso tra 1 e 10.
	Non contiene il campo ID perché viene assegnato automaticamente dal sistema.
	'''
	series_id: int = Field(..., gt=0)
	volume_number: int = Field(..., gt=0)
	author: NonBlankText
	status: ReadingStatus
	rating: int | None = Field(default=None, ge=1, le=10)
	cover_url: ShopURL = None


class ComicUpdate(InputModel):
	'''
	Classe che eredita da InputModel e definisce i dati utilizzati per modificare un fumetto già presente nell'archivio.
	In particolare contiene gli stessi campi di ComicCreate, ma con valori di default None per consentire aggiornamenti parziali.
	Permette quindi di modificare il riferimento alla serie, il numero del volume, l'autore, lo stato di lettura,
	la valutazione e l'URL della copertina senza dover inviare necessariamente tutti i campi.
	I valori eventualmente forniti vengono comunque sottoposti ai rispettivi controlli di validazione.
	'''
	series_id: int = Field(default=None, gt=0)
	volume_number: int = Field(default=None, gt=0)
	author: NonBlankText = None
	status: ReadingStatus = None
	rating: int | None = Field(default=None, ge=1, le=10)
	cover_url: ShopURL = None


class WishlistCreate(InputModel):
	'''
	Classe che eredita da InputModel e definisce i dati necessari per aggiungere un nuovo elemento alla lista dei desideri.
	In particolare contiene il riferimento alla serie, il numero del volume, il prezzo obiettivo e l'URL del negozio opzionale.
	Impone che series_id e volume_number siano interi positivi e che target_price sia un numero maggiore di zero,
	escludendo valori infiniti e NaN.
	Non contiene il campo ID perché viene assegnato automaticamente dal sistema.
	'''
	series_id: int = Field(..., gt=0)
	volume_number: int = Field(..., gt=0)
	target_price: float = Field(..., gt=0, allow_inf_nan=False)
	shop_url: ShopURL = None


class WishlistUpdate(InputModel):
	'''
	Classe che eredita da InputModel e definisce i dati utilizzati per modificare un elemento già presente nella lista dei desideri.
	In particolare contiene i campi series_id, volume_number, target_price e shop_url con valori di default None,
	consentendo di aggiornare solamente le informazioni desiderate senza dover inviare tutti i campi.
	I valori eventualmente forniti vengono comunque sottoposti ai rispettivi controlli di validazione,
	tra cui il controllo che il prezzo obiettivo sia maggiore di zero e non sia infinito o NaN.
	'''
	series_id: int = Field(default=None, gt=0)
	volume_number: int = Field(default=None, gt=0)
	target_price: float = Field(default=None, gt=0, allow_inf_nan=False)
	shop_url: ShopURL = None
