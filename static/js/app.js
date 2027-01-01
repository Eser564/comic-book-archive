const $ = (id) => document.getElementById(id); // Funzione che permette di recuperare un elemento HTML utilizzando il suo identificativo.
const STATUS = { unread: "To-Read", reading: "Reading", read: "Completed" }; // Definisce un oggetto che associa gli stati interni di lettura alle rispettive etichette da visualizzare nell'interfaccia.
let seriesList = []; // Dichiara un array globale che contiene le serie presenti nell'archivio e che viene utilizzato per recuperare i relativi titoli.

// Funzione asincrona che gestisce le richieste HTTP verso le API dell'applicazione.
async function request(url, method = "GET", body) {
	const options = { method }; // Crea un oggetto contenente il metodo HTTP da utilizzare nella richiesta.
	if (body) { // Controlla se è stato fornito un corpo della richiesta.
		options.headers = { "Content-Type": "application/json" }; // Specifica che i dati inviati nella richiesta sono in formato JSON.
		options.body = JSON.stringify(body); // Converte l'oggetto JavaScript ricevuto in una stringa JSON.
	}
	const response = await fetch(url, options); // Esegue la richiesta HTTP utilizzando fetch e attende la risposta del server.
	if (!response.ok) { // Controlla se la risposta HTTP non è andata a buon fine.
		const { detail } = await response.json().catch(() => ({})); // Estrae il campo detail dalla risposta JSON; se la conversione fallisce restituisce un oggetto vuoto.
		const message = Array.isArray(detail) // Controlla se detail è un array, come nel caso degli errori di validazione restituiti da FastAPI.
			? detail.map((e) => `${e.loc.at(-1)}: ${e.msg}`).join("\n") // Se è un array, costruisce un messaggio per ogni errore utilizzando l'ultimo elemento della posizione e il relativo messaggio.
			: detail; // Altrimenti utilizza direttamente il contenuto di detail come messaggio di errore.
		throw new Error(message || `Error ${response.status}`); // Solleva un'eccezione contenente il messaggio ricevuto oppure il codice di stato HTTP se il messaggio non è disponibile.
	}
	return response.status === 204 ? null : response.json(); // Se il server restituisce codice 204 non restituisce alcun contenuto, altrimenti restituisce il corpo della risposta convertito in JSON.
}

// Funzione che restituisce il titolo di una serie partendo dal suo identificativo.
const seriesTitle = (id) => seriesList.find((s) => s.id === id)?.title ?? `#${id}`; // Cerca nell'array seriesList la serie con l'identificativo specificato e ne restituisce il titolo; se non viene trovata restituisce l'identificativo preceduto dal carattere #.

// Funzione che crea un collegamento HTML relativo a un negozio online.
function shopLink(url) {
	if (!url) return "-"; // Se l'URL non è disponibile restituisce un trattino.
	if (!/^https?:\/\//i.test(url)) return url; // Se l'indirizzo non inizia con HTTP o HTTPS restituisce il valore originale senza creare un collegamento.
	const link = document.createElement("a"); // Crea dinamicamente un elemento HTML di tipo anchor.
	Object.assign(link, { href: url, target: "_blank", rel: "noopener", textContent: "Open" }); // Assegna all'elemento le proprietà necessarie per creare un collegamento che si apre in una nuova scheda.
	return link; // Restituisce l'elemento HTML creato.
}

// Funzione che crea dinamicamente l'immagine di copertina di un fumetto.
function coverImage(comic) {
	if (!comic.cover_url) return "-"; // Se il fumetto non possiede un URL della copertina restituisce un trattino.
	const image = document.createElement("img"); // Crea un elemento HTML img per visualizzare la copertina.
	image.className = "cover-thumb"; // Assegna la classe CSS utilizzata per definire lo stile delle miniature.
	image.src = comic.cover_url; // Imposta l'indirizzo dell'immagine utilizzando l'URL memorizzato nel fumetto.
	image.alt = `Cover for ${seriesTitle(comic.series_id)} volume ${comic.volume_number}`; // Imposta un testo alternativo che descrive la copertina utilizzando il titolo della serie e il numero del volume.
	image.loading = "lazy"; // Attiva il caricamento differito dell'immagine, in modo da caricarla quando necessario.
	image.referrerPolicy = "no-referrer"; // Impedisce l'invio dell'indirizzo della pagina di provenienza durante il caricamento dell'immagine.
	image.addEventListener("error", () => { // Registra un evento che viene eseguito quando il caricamento dell'immagine fallisce.
		const fallback = document.createElement("span"); // Crea un elemento span da utilizzare come contenuto alternativo.
		fallback.textContent = "Unavailable"; // Imposta il testo che verrà visualizzato al posto dell'immagine non disponibile.
		image.replaceWith(fallback); // Sostituisce l'immagine con l'elemento contenente il messaggio di errore.
	}, { once: true }); // Specifica che l'evento deve essere eseguito una sola volta.
	return image; // Restituisce l'elemento immagine creato.
}

// Definisce un array di oggetti che contiene la configurazione delle tre sezioni principali dell'applicazione.
const sections = [
	{
		name: "series", url: "/api/series", form: "series-form", add: "add-series-btn", body: "series-table-body", // Specifica il nome della sezione, l'endpoint API, l'identificativo del form, il pulsante di aggiunta e il corpo della tabella.
		search: "series-search", columns: 5, // Specifica il campo di ricerca e il numero di colonne della tabella.
		cells: (s) => [s.id, s.title, s.publisher, s.genre], // Funzione che restituisce un array contenente i valori da inserire nelle celle di una riga relativa a una serie.
		searchText: (s) => [s.title, s.publisher, s.genre].join(" "), // Funzione che unisce titolo, editore e genere per permettere la ricerca all'interno di questi campi.
		read: (f) => ({ title: f.title.value.trim(), publisher: f.publisher.value.trim(), genre: f.genre.value.trim() }), // Funzione che recupera i valori dal form, elimina gli spazi iniziali e finali e restituisce un oggetto con i dati della serie.
	},
	{
		name: "comics", url: "/api/comics", form: "comic-form", add: "add-comic-btn", body: "comics-table-body", // Specifica le informazioni necessarie per gestire la sezione dei fumetti.
		search: "comics-search", statusFilter: "comics-status-filter", columns: 8, // Specifica il campo di ricerca, il filtro dello stato di lettura e il numero di colonne della tabella.
		cells: (c) => [c.id, coverImage(c), seriesTitle(c.series_id), c.author, c.volume_number, STATUS[c.status] ?? c.status, c.rating ?? "-"], // Funzione che restituisce i valori da visualizzare nelle celle della tabella, utilizzando le funzioni e gli oggetti definiti precedentemente.
		searchText: (c) => [seriesTitle(c.series_id), c.author, c.volume_number, c.status, c.rating ?? ""].join(" "), // Funzione che unisce i principali dati del fumetto per permettere la ricerca.
		read: (f) => ({ // Funzione che recupera i dati inseriti nel form e restituisce un oggetto contenente le informazioni del fumetto.
			series_id: Number(f.series_id.value), // Converte l'identificativo della serie selezionata in un numero.
			volume_number: Number(f.volume_number.value), // Converte il numero del volume in un valore numerico.
			author: f.author.value.trim(), // Recupera il nome dell'autore eliminando gli spazi iniziali e finali.
			status: f.status.value, // Recupera lo stato di lettura selezionato.
			rating: f.rating.value === "" ? null : Number(f.rating.value), // Se il campo della valutazione è vuoto restituisce null, altrimenti converte il valore in un numero.
			cover_url: f.cover_url.value.trim() || null, // Recupera l'URL della copertina eliminando gli spazi e restituisce null se il campo è vuoto.
		}),
	},
	{
		name: "wishlist", url: "/api/wishlist", form: "wishlist-form", add: "add-wishlist-btn", body: "wishlist-table-body", // Specifica le informazioni necessarie per gestire la sezione della wishlist.
		search: "wishlist-search", columns: 6, // Specifica il campo di ricerca e il numero di colonne della tabella.
		cells: (w) => [w.id, seriesTitle(w.series_id), w.volume_number, `€ ${w.target_price.toFixed(2)}`, shopLink(w.shop_url)], // Funzione che restituisce i valori da visualizzare nelle celle della wishlist, formattando il prezzo con due cifre decimali e creando il collegamento al negozio.
		searchText: (w) => [seriesTitle(w.series_id), w.volume_number, w.shop_url ?? "", w.target_price].join(" "), // Funzione che unisce i dati principali dell'elemento per permettere la ricerca.
		read: (f) => ({ // Funzione che recupera i dati inseriti nel form e restituisce un oggetto contenente le informazioni dell'elemento della wishlist.
			series_id: Number(f.series_id.value), // Converte l'identificativo della serie selezionata in un numero.
			volume_number: Number(f.volume_number.value), // Converte il numero del volume in un valore numerico.
			target_price: Number(f.target_price.value), // Converte il prezzo obiettivo in un valore numerico.
			shop_url: f.shop_url.value.trim() || null, // Recupera l'URL del negozio eliminando gli spazi e restituisce null se il campo è vuoto.
		}),
	},
];

// Funzione che aggiorna le opzioni dei menu a tendina utilizzati per selezionare una serie.
function fillSeriesSelects() {
	for (const select of [$("comic-series"), $("wishlist-series")]) { // Itera sui due menu a tendina presenti nei form dei fumetti e della wishlist.
		const current = select.value; // Memorizza il valore attualmente selezionato nel menu.
		select.replaceChildren(new Option("Select a series", ""), ...seriesList.map((s) => new Option(s.title, s.id))); // Sostituisce le opzioni presenti con una voce iniziale e con tutte le serie disponibili.
		select.value = current; // Ripristina il valore precedentemente selezionato.
		if (select.selectedIndex < 0) select.value = ""; // Se il valore precedente non corrisponde a nessuna opzione disponibile, seleziona l'opzione iniziale.
	}
}

// Funzione che resetta e nasconde il form relativo a una determinata sezione.
function closeForm(section) {
	const form = $(section.form); // Recupera il form utilizzando l'identificativo memorizzato nella configurazione della sezione.
	form.reset(); // Ripristina i campi del form ai valori iniziali.
	form.hidden = true; // Nasconde il form.
	delete form.dataset.id; // Elimina l'identificativo memorizzato nel dataset, indicando che il form non sta più modificando una risorsa esistente.
}

// Funzione che crea un pulsante per modificare o eliminare un elemento.
function actionButton(section, action, item) {
	const button = document.createElement("button"); // Crea dinamicamente un nuovo elemento button.
	button.type = "button"; // Specifica che il pulsante non deve inviare automaticamente un form.
	button.textContent = action === "edit" ? "Edit" : "Delete"; // Imposta il testo del pulsante in base all'azione richiesta.
	button.className = action; // Assegna al pulsante una classe CSS corrispondente all'azione.
	button.dataset.section = section.name; // Memorizza nel dataset il nome della sezione a cui appartiene l'elemento.
	button.dataset.action = action; // Memorizza nel dataset il tipo di operazione da eseguire.
	button.dataset.item = JSON.stringify(item); // Converte l'elemento in formato JSON e lo memorizza nel dataset del pulsante.
	return button; // Restituisce il pulsante creato.
}

// Funzione che genera dinamicamente il contenuto della tabella di una determinata sezione.
function render(section, items) {
	section.items = items; // Memorizza gli elementi ricevuti all'interno della configurazione della sezione.
	const query = $(section.search).value.trim().toLocaleLowerCase(); // Recupera il testo inserito nel campo di ricerca, elimina gli spazi iniziali e finali e lo converte in minuscolo.
	const status = section.statusFilter ? $(section.statusFilter).value : ""; // Recupera lo stato selezionato nel filtro, se presente, altrimenti assegna una stringa vuota.
	const visibleItems = items.filter((item) => // Filtra gli elementi da visualizzare nella tabella.
		(!query || section.searchText(item).toLocaleLowerCase().includes(query)) && // Mantiene gli elementi che corrispondono alla ricerca oppure tutti gli elementi se il campo di ricerca è vuoto.
		(!status || item.status === status), // Mantiene gli elementi che corrispondono allo stato selezionato oppure tutti gli elementi se non è stato applicato alcun filtro.
	);
	const rows = visibleItems.map((item) => { // Crea un array di righe HTML utilizzando gli elementi che hanno superato i filtri.
		const row = document.createElement("tr"); // Crea una nuova riga della tabella.
		for (const value of section.cells(item)) row.insertCell().append(value); // Itera sui valori restituiti dalla funzione cells e crea una cella per ciascuno di essi.
		row.insertCell().append( // Crea l'ultima cella della riga, contenente i pulsanti delle operazioni disponibili.
			actionButton(section, "edit", item), // Crea e inserisce il pulsante per modificare l'elemento.
			actionButton(section, "delete", item), // Crea e inserisce il pulsante per eliminare l'elemento.
		);
		return row; // Restituisce la riga HTML appena creata.
	});
	if (!rows.length) { // Controlla se non sono state generate righe da visualizzare.
		const row = document.createElement("tr"); // Crea una nuova riga da utilizzare come messaggio informativo.
		const cell = row.insertCell(); // Crea una cella all'interno della riga.
		cell.colSpan = section.columns; // Imposta la cella in modo che occupi tutte le colonne della tabella.
		cell.textContent = items.length ? "No matching items." : "No items yet."; // Visualizza un messaggio diverso in base alla presenza di elementi non corrispondenti ai filtri oppure all'assenza totale di elementi.
		rows.push(row); // Aggiunge la riga informativa all'array delle righe.
	}
	$(section.body).replaceChildren(...rows); // Sostituisce il contenuto precedente del corpo della tabella con le nuove righe generate.
}

// Funzione che aggiorna le statistiche visualizzate nella dashboard.
function renderStats(series, comics, wishlist) {
	const ratings = comics.map((comic) => comic.rating).filter((rating) => rating !== null && rating !== undefined); // Crea un array contenente solamente le valutazioni effettivamente assegnate ai fumetti.
	const countStatus = (status) => comics.filter((comic) => comic.status === status).length; // Definisce una funzione che conta quanti fumetti possiedono uno specifico stato di lettura.
	const wishlistTotal = wishlist.reduce((total, item) => total + item.target_price, 0); // Calcola il prezzo totale obiettivo della wishlist sommando i prezzi di tutti gli elementi.

	$("stat-series").textContent = series.length; // Aggiorna il numero totale di serie visualizzato nella dashboard.
	$("stat-comics").textContent = comics.length; // Aggiorna il numero totale di fumetti presenti nella collezione.
	$("stat-unread").textContent = countStatus("unread"); // Aggiorna il numero di fumetti ancora da leggere.
	$("stat-reading").textContent = countStatus("reading"); // Aggiorna il numero di fumetti attualmente in lettura.
	$("stat-read").textContent = countStatus("read"); // Aggiorna il numero di fumetti già letti.
	$("stat-rating").textContent = ratings.length // Controlla se sono presenti valutazioni disponibili.
		? (ratings.reduce((sum, rating) => sum + rating, 0) / ratings.length).toFixed(1) // Se sono presenti valutazioni calcola la media e la formatta con una cifra decimale.
		: "-"; // Se non sono presenti valutazioni visualizza un trattino.
	$("stat-wishlist").textContent = wishlist.length; // Aggiorna il numero totale di elementi presenti nella wishlist.
	$("stat-wishlist-total").textContent = `€ ${wishlistTotal.toFixed(2)}`; // Aggiorna il prezzo totale obiettivo della wishlist, formattandolo con due cifre decimali.
}

// Funzione asincrona che recupera nuovamente tutti i dati dal backend e aggiorna l'interfaccia.
async function refresh() {
	const [series, comics, wishlist] = await Promise.all(sections.map((s) => request(s.url))); // Esegue contemporaneamente le richieste GET agli endpoint delle tre sezioni e attende che tutte siano completate.
	seriesList = series; // Aggiorna l'array globale contenente le serie disponibili.
	fillSeriesSelects(); // Aggiorna i menu a tendina dei form utilizzando le serie appena recuperate.
	[series, comics, wishlist].forEach((items, i) => render(sections[i], items)); // Itera sui dati delle tre sezioni e aggiorna le rispettive tabelle.
	renderStats(series, comics, wishlist); // Aggiorna tutte le statistiche della dashboard utilizzando i dati appena recuperati.
}

// Ciclo che configura gli eventi e le operazioni per ciascuna delle tre sezioni dell'applicazione.
for (const section of sections) {
	const form = $(section.form); // Recupera il form associato alla sezione corrente.
	form.hidden = true; // Nasconde inizialmente il form.
	const body = $(section.body); // Recupera il corpo della tabella associata alla sezione.

	body.addEventListener("click", async (event) => { // Registra un evento click sul corpo della tabella per gestire i pulsanti di modifica ed eliminazione.
		const button = event.target.closest("button[data-action]"); // Cerca il pulsante più vicino all'elemento cliccato che possiede l'attributo data-action.
		if (!button || !body.contains(button)) return; // Interrompe l'esecuzione se non è stato cliccato un pulsante valido appartenente alla tabella.

		const item = JSON.parse(button.dataset.item); // Recupera i dati memorizzati nel dataset del pulsante e li converte da JSON a oggetto JavaScript.
		if (button.dataset.action === "edit") { // Controlla se l'azione richiesta consiste nella modifica dell'elemento.
			form.reset(); // Ripristina i campi del form prima di inserire i dati dell'elemento da modificare.
			for (const field of form.elements) { // Itera su tutti gli elementi presenti nel form.
				if (field.name) field.value = item[field.name] ?? ""; // Se il campo possiede un attributo name assegna il valore corrispondente presente nell'oggetto, oppure una stringa vuota se non disponibile.
			}
			form.dataset.id = item.id; // Memorizza l'identificativo dell'elemento nel dataset del form per distinguere una modifica da un nuovo inserimento.
			form.hidden = false; // Mostra il form.
			form.scrollIntoView({ behavior: "smooth", block: "center" }); // Scorre automaticamente la pagina fino al form utilizzando un movimento fluido e posizionandolo al centro della visualizzazione.
			return; // Interrompe l'esecuzione dopo aver gestito la modifica.
		}

		if (!confirm("Delete this item?")) return; // Chiede conferma prima di eliminare l'elemento e interrompe l'operazione se l'utente annulla.
		try { // Inizia un blocco try per gestire eventuali errori durante l'eliminazione.
			await request(`${section.url}/${item.id}`, "DELETE"); // Invia una richiesta DELETE all'endpoint relativo all'elemento da eliminare.
			closeForm(section); // Chiude e resetta il form associato alla sezione.
			await refresh(); // Recupera nuovamente i dati dal backend e aggiorna l'interfaccia.
		} catch (error) { // Intercetta eventuali errori generati durante la richiesta o l'aggiornamento.
			alert(error.message); // Visualizza un messaggio contenente la descrizione dell'errore.
		}
	});
	$(section.search).addEventListener("input", () => render(section, section.items ?? [])); // Registra un evento che aggiorna la tabella ogni volta che cambia il testo inserito nel campo di ricerca.
	if (section.statusFilter) { // Controlla se la sezione corrente possiede un filtro relativo allo stato di lettura.
		$(section.statusFilter).addEventListener("change", () => render(section, section.items ?? [])); // Registra un evento che aggiorna la tabella quando viene modificato il filtro dello stato.
	}

	$(section.add).addEventListener("click", () => { // Registra un evento click sul pulsante utilizzato per aggiungere un nuovo elemento.
		const wasHidden = form.hidden || form.dataset.id; // Memorizza se il form era nascosto oppure se conteneva l'identificativo di un elemento in modifica.
		closeForm(section); // Resettta e nasconde il form eliminando anche l'eventuale identificativo dell'elemento.
		form.hidden = !wasHidden; // Mostra o nasconde il form in base al suo stato precedente.
	});

	form.addEventListener("submit", async (event) => { // Registra un evento che viene eseguito quando l'utente invia il form.
		event.preventDefault(); // Impedisce il comportamento predefinito del form, evitando il ricaricamento della pagina.
		const id = form.dataset.id; // Recupera l'eventuale identificativo dell'elemento che si sta modificando.
		try { // Inizia un blocco try per gestire eventuali errori durante il salvataggio.
			await request(id ? `${section.url}/${id}` : section.url, id ? "PATCH" : "POST", section.read(form.elements)); // Se è presente un identificativo invia una richiesta PATCH per modificare l'elemento, altrimenti invia una richiesta POST per crearne uno nuovo.
			closeForm(section); // Chiude e resetta il form dopo il completamento dell'operazione.
			await refresh(); // Recupera nuovamente i dati dal backend e aggiorna le tabelle e le statistiche.
		} catch (error) { // Intercetta eventuali errori generati durante il salvataggio.
			alert(error.message); // Visualizza un messaggio contenente la descrizione dell'errore.
		}
	});
}

// Registra un evento click sul pulsante di esportazione dell'archivio.
$("export-archive-btn").addEventListener("click", () => {
	window.location.assign("/api/archive/export"); // Reindirizza il browser all'endpoint dedicato all'esportazione dell'archivio in formato JSON.
});

const importInput = $("import-archive-input"); // Recupera il campo input utilizzato per selezionare il file JSON da importare.
$("import-archive-btn").addEventListener("click", () => importInput.click()); // Quando viene cliccato il pulsante di importazione simula un click sul campo input nascosto per aprire la finestra di selezione dei file.
importInput.addEventListener("change", async () => { // Registra un evento che viene eseguito quando l'utente seleziona un file.
	const file = importInput.files?.[0]; // Recupera il primo file selezionato, utilizzando l'operatore optional chaining per evitare errori se files non è disponibile.
	if (!file) return; // Interrompe l'esecuzione se non è stato selezionato alcun file.

	try { // Inizia un blocco try per gestire eventuali errori durante la lettura e l'importazione del file.
		const archive = JSON.parse(await file.text()); // Legge il contenuto del file come testo e lo converte da JSON a oggetto JavaScript.
		if (!confirm("Importing this file will replace the current archive. Continue?")) return; // Chiede conferma prima di sostituire l'archivio attuale e interrompe l'operazione se l'utente annulla.
		await request("/api/archive/import", "POST", archive); // Invia una richiesta POST all'endpoint di importazione passando i dati dell'archivio.
		await refresh(); // Recupera nuovamente i dati dal backend e aggiorna l'interfaccia.
		alert("Archive imported successfully."); // Visualizza un messaggio che conferma il completamento dell'importazione.
	} catch (error) { // Intercetta eventuali errori durante la lettura, la conversione o l'importazione del file.
		alert(error.message); // Visualizza un messaggio contenente la descrizione dell'errore.
	} finally { // Questo blocco viene eseguito indipendentemente dal risultato dell'operazione.
		importInput.value = ""; // Azzera il campo di selezione del file, permettendo di selezionare nuovamente anche lo stesso file.
	}
});

refresh().catch((error) => alert(error.message)); // Esegue il caricamento iniziale dei dati dell'applicazione e visualizza un eventuale errore se il recupero dei dati fallisce.
