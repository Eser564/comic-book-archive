import copy # importazione del modulo necessario per creare copie degli oggetti. Utilizzato per creare una copia indipendente dei dati di default dell'archivio.
import json # importazione del modulo standard Python necessario per leggere, scrivere e manipolare dati in formato JSON.
from pathlib import Path # importazione della classe Path dal modulo pathlib per gestire i percorsi dei file in modo indipendente dal sistema operativo.
from typing import Any, Literal, TypedDict, cast # importazione di tipi avanzati per supportare controlli statici e rendere il codice più leggibile.
'''
Tipi importati:
Any corrisponde ad un tipo generico (cioè accetta qualsiasi valore)
Literal corrisponde ad un tipo che può assumere solo determinati valori specifici
TypedDict corrisponde ad un dizionario con chiavi e tipi di valore definiti
cast serve per indicare a Python il tipo atteso di un valore senza modificarlo a runtime
'''
from functools import wraps # importazione di wraps dal modulo functools per preservare nome e informazioni della funzione originale quando viene utilizzato un decorator.
import threading # importazione del modulo necessario per gestire threading e concorrenza. Utilizzato per creare un lock che impedisce accessi contemporanei non sicuri ai dati dell'archivio.
from pydantic import ValidationError # importazione di ValidationError da Pydantic per gestire errori durante la validazione dei dati dell'archivio.

from schemas import Archive # importazione del modello Archive dal modulo schemas. Utilizzato per validare la struttura e il contenuto dei dati dell'archivio.


Entity = Literal["series", "comics", "wishlist"] # Definisce i valori consentiti per identificare un'entità dell'archivio (serie, fumetti o lista dei desideri).
VolumeEntity = Literal["comics", "wishlist"] # Definisce i valori consentiti per le entità che contengono volumi (fumetti e lista dei desideri).


class ArchiveData(TypedDict):
    '''
    Struttura dati tipizzata che rappresenta l'archivio dei fumetti.
    In particolare contiene tre liste di dizionari (series, comics, wishlist) e next_ids, un dizionario che mantiene il prossimo ID disponibile per ogni entità.
    '''
    series: list[dict[str, Any]]
    comics: list[dict[str, Any]]
    wishlist: list[dict[str, Any]]
    next_ids: dict[Entity, int]


_lock = threading.RLock() # Crea un lock ricorsivo (RLock) condiviso da tutte le funzioni del modulo. Utilizzato per impedire modifiche simultanee ai dati e consentire chiamate annidate tra funzioni protette senza causare deadlock.


def locked(func):
    '''
    Decorator che come parametro riceve una funzione e restituisce una funzione wrapper.
    In particolare, utilizza wraps per preservare le informazioni della funzione originale e
    acquisisce _lock prima di eseguire la funzione, rilasciandolo automaticamente al termine dell'esecuzione.
    Serve per rendere thread-safe le operazioni di lettura e modifica dell'archivio.
    '''
    @wraps(func)
    def wrapper(*args, **kwargs):
        '''
        Funzione interna che riceve gli stessi argomenti posizionali e nominali della funzione originale.
        Esegue la funzione originale all'interno di una sezione protetta da lock e restituisce il risultato ottenuto.
        '''
        with _lock:
            return func(*args, **kwargs)
    return wrapper


class ConflictError(Exception):
    '''
    Classe che eredita da Exception e definisce un'eccezione personalizzata per gestire conflitti nell'archivio.
    Utilizzata quando un'operazione non può essere completata a causa di elementi collegati o volumi già presenti nella collezione o nella lista dei desideri.
    '''
    pass


DATA_FILE: Path = Path(__file__).parent / "data" / "comics_archive.json" # Definisce il percorso del file JSON che contiene tutti i dati dell'archivio. Il percorso viene costruito partendo dalla directory del modulo corrente.
DEFAULT_DATA: ArchiveData = {
    "series": [],
    "comics": [],
    "wishlist": [],
    "next_ids": {"series": 1, "comics": 1, "wishlist": 1},
} # Definisce la struttura dati iniziale dell'archivio, con le tre collezioni vuote e il prossimo ID impostato a 1 per ogni entità.


@locked
def load_data() -> ArchiveData:
    '''
    Come parametri non riceve nulla e ha tipo di ritorno ArchiveData.
    Carica i dati dell'archivio dal file comics_archive.json.
    In particolare, crea la directory data se non esiste, verifica l'esistenza del file e
    se mancante crea un nuovo archivio utilizzando DEFAULT_DATA e lo salva tramite save_data().
    Se il file esiste, legge il contenuto JSON, lo valida tramite Archive.model_validate() e
    restituisce i dati convertiti in formato JSON.
    In caso di errori durante la lettura, decodifica o validazione dei dati, solleva RuntimeError.
    '''
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)

    if not DATA_FILE.exists():
        data = copy.deepcopy(DEFAULT_DATA)
        save_data(data)
        return data

    try:
        raw_data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        archive = Archive.model_validate(raw_data)

    except (json.JSONDecodeError, OSError, UnicodeDecodeError, ValidationError) as error:
        raise RuntimeError("Error: Unable to read or validate the archive file.") from error

    return cast(ArchiveData, archive.model_dump(mode="json"))


@locked
def save_data(data: ArchiveData) -> None:
    '''
    Come parametro riceve esplicitamente data (ArchiveData) e ha tipo di ritorno None (non restituisce nulla).
    Salva i dati dell'archivio nel file comics_archive.json.
    In particolare, crea la directory data se non esiste, valida i dati tramite Archive.model_validate(),
    crea un file temporaneo con estensione .tmp, scrive i dati in formato JSON con indentazione tramite tabulazioni
    e successivamente sostituisce il file originale con il file temporaneo utilizzando replace().
    Questo metodo permette di evitare che il file dell'archivio venga lasciato incompleto durante un salvataggio.
    '''
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    archive = Archive.model_validate(data)


    tmp = DATA_FILE.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as file:
        json.dump(archive.model_dump(mode="json"), file, indent="\t", ensure_ascii=False)
        file.write("\n")
    tmp.replace(DATA_FILE)


@locked
def replace_archive(data: ArchiveData) -> ArchiveData:
    '''
    Come parametro riceve esplicitamente data (ArchiveData) e ha tipo di ritorno ArchiveData.
    Sostituisce completamente i dati attuali dell'archivio con quelli ricevuti come parametro.
    In particolare valida i nuovi dati tramite Archive.model_validate(), li converte in un dizionario
    normalizzato in formato JSON, salva il nuovo archivio tramite save_data() e
    restituisce i dati normalizzati.
    '''
    archive = Archive.model_validate(data)
    normalized = cast(ArchiveData, archive.model_dump(mode="json"))
    save_data(normalized)
    return normalized


def check_entity(entity: Entity) -> None:
    '''
    Come parametro riceve esplicitamente entity (Entity) e ha tipo di ritorno None (non restituisce nulla).
    Controlla che l'entità ricevuta sia valida.
    In particolare verifica che entity corrisponda a uno dei valori consentiti ("series", "comics", "wishlist").
    Se il valore non è valido solleva ValueError.
    '''
    if entity not in ("series", "comics", "wishlist"):
        raise ValueError("Error: Invalid Entity!")


def get_all(entity: Entity) -> list[dict[str, Any]]:
    '''
    Come parametro riceve esplicitamente entity (Entity) e ha tipo di ritorno list[dict[str, Any]].
    Restituisce tutti gli elementi appartenenti ad una determinata entità dell'archivio.
    In particolare verifica la validità dell'entità tramite check_entity(), carica i dati dell'archivio
    utilizzando load_data() e restituisce la lista corrispondente all'entità richiesta.
    '''
    check_entity(entity)
    data = load_data()
    return data[entity]


def get_by_id(entity: Entity, item_id: int) -> dict[str, Any] | None:
    '''
    Come parametro riceve esplicitamente entity (Entity) e item_id (int) e ha tipo di ritorno dict[str, Any] | None.
    Cerca un elemento all'interno di una determinata entità dell'archivio utilizzando il suo ID.
    In particolare verifica la validità dell'entità tramite check_entity(), recupera tutti gli elementi con get_all()
    e percorre la lista confrontando l'ID di ogni elemento con item_id.
    Se trova una corrispondenza restituisce il dizionario dell'elemento, altrimenti restituisce None.
    '''
    check_entity(entity)
    items = get_all(entity)

    for item in items:
        if item["id"] == item_id:
            return item

    return None


@locked
def create_item(entity: Entity, item: dict[str, Any]) -> dict[str, Any]:
    '''
    Come parametro riceve esplicitamente entity (Entity) e item (dict[str, Any]) e ha tipo di ritorno dict[str, Any].
    Crea un nuovo elemento all'interno di una determinata entità dell'archivio.
    In particolare verifica la validità dell'entità, controlla che l'elemento non contenga già un ID
    (che viene assegnato automaticamente), carica i dati dell'archivio e crea una copia dell'elemento ricevuto.
    Se l'entità è comics o wishlist verifica il riferimento alla serie tramite validate_series_reference()
    e controlla che il numero del volume non sia già presente tramite ensure_volume_available().
    Successivamente assegna il prossimo ID disponibile, incrementa il contatore next_ids, aggiunge il nuovo elemento
    alla lista corrispondente, salva l'archivio e restituisce l'elemento creato.
    '''
    check_entity(entity)

    if "id" in item:
        raise ValueError("ID is assigned automatically.")
    data = load_data()

    new_item = item.copy()

    if entity == "comics":
        validate_series_reference(data, new_item)
        ensure_volume_available(data, "comics", new_item)
    elif entity == "wishlist":
        validate_series_reference(data, new_item)
        ensure_volume_available(data, "wishlist", new_item)
    new_item["id"] = data["next_ids"][entity]
    data["next_ids"][entity] += 1

    data[entity].append(new_item)
    save_data(data)

    return new_item


@locked
def update_item(entity: Entity, item_id: int, updates: dict[str, Any]) -> dict[str, Any] | None:
    '''
    Come parametro riceve esplicitamente entity (Entity), item_id (int) e updates (dict[str, Any])
    e ha tipo di ritorno dict[str, Any] | None.
    Modifica i dati di un elemento già presente nell'archivio.
    In particolare verifica la validità dell'entità e controlla che tra gli aggiornamenti non sia presente il campo ID,
    che non può essere modificato. Carica i dati dell'archivio e cerca l'elemento tramite item_id.
    Se trovato, crea una copia dell'elemento, applica gli aggiornamenti e, se si tratta di comics o wishlist,
    verifica il riferimento alla serie e la disponibilità del volume escludendo l'elemento che si sta modificando.
    Successivamente applica gli aggiornamenti all'elemento originale, salva i dati e restituisce l'elemento modificato.
    Se l'elemento non viene trovato restituisce None.
    '''
    check_entity(entity)
    if "id" in updates:
        raise ValueError("Error: ID Field cannot be updated")
    data = load_data()

    for item in data[entity]:
        if item["id"] == item_id:
            updated_item = item.copy()
            updated_item.update(updates)

            if entity == "comics":
                validate_series_reference(data, updated_item)
                ensure_volume_available(data, "comics", updated_item, exclude_id=item_id)

            elif entity == "wishlist":
                validate_series_reference(data, updated_item)
                ensure_volume_available(data, "wishlist", updated_item, exclude_id=item_id)

            item.update(updates)
            save_data(data)
            return item

    return None


@locked
def delete_item(entity: Entity, item_id: int) -> dict[str, Any] | None:
    '''
    Come parametro riceve esplicitamente entity (Entity) e item_id (int) e ha tipo di ritorno dict[str, Any] | None.
    Elimina un elemento da una determinata entità dell'archivio.
    In particolare verifica la validità dell'entità e, se si tratta di series, delega l'eliminazione a delete_series().
    Altrimenti carica i dati, percorre la lista dell'entità cercando l'elemento tramite ID,
    lo rimuove utilizzando pop(), salva l'archivio e restituisce l'elemento eliminato.
    Se l'elemento non viene trovato restituisce None.
    '''
    check_entity(entity)

    if entity == "series":
        return delete_series(item_id)

    data = load_data()
    for index, item in enumerate(data[entity]):
        if item["id"] == item_id:
            deleted_item = data[entity].pop(index)
            save_data(data)
            return deleted_item

    return None


def series_exists(series_id: int) -> bool:
    '''
    Come parametro riceve esplicitamente series_id (int) e ha tipo di ritorno bool.
    Verifica se una determinata serie esiste nell'archivio.
    In particolare utilizza get_by_id() per cercare la serie all'interno dell'entità "series"
    e restituisce True se viene trovata, altrimenti False.
    '''
    return get_by_id("series", series_id) is not None


@locked
def delete_series(series_id: int) -> dict[str, Any] | None:
    '''
    Come parametro riceve esplicitamente series_id (int) e ha tipo di ritorno dict[str, Any] | None.
    Elimina una serie dall'archivio.
    In particolare carica i dati e cerca la serie tramite il suo ID utilizzando next().
    Se la serie non esiste restituisce None.
    Successivamente controlla che non siano presenti fumetti o elementi nella lista dei desideri collegati alla serie.
    Se sono presenti elementi collegati solleva ConflictError e impedisce l'eliminazione.
    Altrimenti rimuove la serie dalla lista, salva i dati e restituisce la serie eliminata.
    '''
    data = load_data()

    series = next((item for item in data["series"] if item["id"] == series_id), None)
    if series is None:
        return None

    has_comics = any(comic["series_id"] == series_id for comic in data["comics"])
    has_wishlist = any(item["series_id"] == series_id for item in data["wishlist"])

    if has_comics or has_wishlist:
        raise ConflictError("Restrict: Cannot delete a series with linked items.")

    data["series"].remove(series)
    save_data(data)

    return series


def validate_series_reference(data: ArchiveData, item: dict[str, Any]) -> None:
    '''
    Come parametro riceve esplicitamente data (ArchiveData) e item (dict[str, Any]) e ha tipo di ritorno None (non restituisce nulla).
    Verifica che il riferimento alla serie presente in un elemento sia valido.
    In particolare recupera series_id dall'elemento, controlla che sia un numero intero positivo
    e verifica che esista una serie con lo stesso ID all'interno dell'archivio.
    Se il riferimento non è valido o la serie non esiste solleva ValueError.
    '''
    series_id = item.get("series_id")

    if not isinstance(series_id, int) or series_id <= 0:
        raise ValueError("A valid series_id is required.")

    if not any(series["id"] == series_id for series in data["series"]):
        raise ValueError(f"Series with ID {series_id} does not exist.")


def ensure_volume_available(data: ArchiveData, entity: VolumeEntity, item: dict[str, Any], exclude_id: int | None = None) -> None:
    '''
    Come parametro riceve esplicitamente data (ArchiveData), entity (VolumeEntity), item (dict[str, Any])
    e exclude_id (int | None, con None come valore di default) e ha tipo di ritorno None (non restituisce nulla).
    Verifica che il numero di volume da inserire o modificare sia disponibile nell'archivio.
    In particolare recupera series_id e volume_number dall'elemento, controlla che il numero del volume sia un intero positivo
    e individua l'altra entità da controllare (comics oppure wishlist).
    Successivamente percorre entrambe le collezioni verificando che non esista già un elemento con lo stesso series_id e volume_number.
    Durante una modifica esclude dal controllo l'elemento con ID uguale a exclude_id, evitando di considerare un conflitto con se stesso.
    Se il volume è già presente nella collezione o nella lista dei desideri solleva ConflictError.
    '''
    series_id = item.get("series_id")
    volume_number = item.get("volume_number")

    if not isinstance(volume_number, int) or volume_number <= 0:
        raise ValueError("Error: A valid number is required!")

    other_entity = "wishlist" if entity == "comics" else "comics"

    for collection_name in (entity, other_entity):
        for existing in data[collection_name]:
            if collection_name == entity and existing["id"] == exclude_id:
                continue

            if existing["series_id"] == series_id and existing["volume_number"] == volume_number:
                raise ConflictError(f"Volume {volume_number} of series {series_id} already exists in the collection or wishlist.")
