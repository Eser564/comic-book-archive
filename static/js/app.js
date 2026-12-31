const $ = (id) => document.getElementById(id);
const STATUS = { unread: "To-Read", reading: "Reading", read: "Completed" };
let seriesList = [];

async function request(url, method = "GET", body) {
	const options = { method };
	if (body) {
		options.headers = { "Content-Type": "application/json" };
		options.body = JSON.stringify(body);
	}
	const response = await fetch(url, options);
	if (!response.ok) {
		const { detail } = await response.json().catch(() => ({}));
		const message = Array.isArray(detail)
			? detail.map((e) => `${e.loc.at(-1)}: ${e.msg}`).join("\n")
			: detail;
		throw new Error(message || `Error ${response.status}`);
	}
	return response.status === 204 ? null : response.json();
}

const seriesTitle = (id) => seriesList.find((s) => s.id === id)?.title ?? `#${id}`;

function shopLink(url) {
	if (!url) return "-";
	if (!/^https?:\/\//i.test(url)) return url;
	const link = document.createElement("a");
	Object.assign(link, { href: url, target: "_blank", rel: "noopener", textContent: "Open" });
	return link;
}

function coverImage(comic) {
	if (!comic.cover_url) return "-";
	const image = document.createElement("img");
	image.className = "cover-thumb";
	image.src = comic.cover_url;
	image.alt = `Cover for ${seriesTitle(comic.series_id)} volume ${comic.volume_number}`;
	image.loading = "lazy";
	image.referrerPolicy = "no-referrer";
	image.addEventListener("error", () => {
		const fallback = document.createElement("span");
		fallback.textContent = "Unavailable";
		image.replaceWith(fallback);
	}, { once: true });
	return image;
}

const sections = [
	{
		name: "series", url: "/api/series", form: "series-form", add: "add-series-btn", body: "series-table-body",
		search: "series-search", columns: 5,
		cells: (s) => [s.id, s.title, s.publisher, s.genre],
		searchText: (s) => [s.title, s.publisher, s.genre].join(" "),
		read: (f) => ({ title: f.title.value.trim(), publisher: f.publisher.value.trim(), genre: f.genre.value.trim() }),
	},
	{
		name: "comics", url: "/api/comics", form: "comic-form", add: "add-comic-btn", body: "comics-table-body",
		search: "comics-search", statusFilter: "comics-status-filter", columns: 8,
		cells: (c) => [c.id, coverImage(c), seriesTitle(c.series_id), c.author, c.volume_number, STATUS[c.status] ?? c.status, c.rating ?? "-"],
		searchText: (c) => [seriesTitle(c.series_id), c.author, c.volume_number, c.status, c.rating ?? ""].join(" "),
		read: (f) => ({
			series_id: Number(f.series_id.value),
			volume_number: Number(f.volume_number.value),
			author: f.author.value.trim(),
			status: f.status.value,
			rating: f.rating.value === "" ? null : Number(f.rating.value),
			cover_url: f.cover_url.value.trim() || null,
		}),
	},
	{
		name: "wishlist", url: "/api/wishlist", form: "wishlist-form", add: "add-wishlist-btn", body: "wishlist-table-body",
		search: "wishlist-search", columns: 6,
		cells: (w) => [w.id, seriesTitle(w.series_id), w.volume_number, `€ ${w.target_price.toFixed(2)}`, shopLink(w.shop_url)],
		searchText: (w) => [seriesTitle(w.series_id), w.volume_number, w.shop_url ?? "", w.target_price].join(" "),
		read: (f) => ({
			series_id: Number(f.series_id.value),
			volume_number: Number(f.volume_number.value),
			target_price: Number(f.target_price.value),
			shop_url: f.shop_url.value.trim() || null,
		}),
	},
];

function fillSeriesSelects() {
	for (const select of [$("comic-series"), $("wishlist-series")]) {
		const current = select.value;
		select.replaceChildren(new Option("Select a series", ""), ...seriesList.map((s) => new Option(s.title, s.id)));
		select.value = current;
		if (select.selectedIndex < 0) select.value = "";
	}
}

function closeForm(section) {
	const form = $(section.form);
	form.reset();
	form.hidden = true;
	delete form.dataset.id;
}

function actionButton(section, action, item) {
	const button = document.createElement("button");
	button.type = "button";
	button.textContent = action === "edit" ? "Edit" : "Delete";
	button.className = action;
	button.dataset.section = section.name;
	button.dataset.action = action;
	button.dataset.item = JSON.stringify(item);
	return button;
}

function render(section, items) {
	section.items = items;
	const query = $(section.search).value.trim().toLocaleLowerCase();
	const status = section.statusFilter ? $(section.statusFilter).value : "";
	const visibleItems = items.filter((item) =>
		(!query || section.searchText(item).toLocaleLowerCase().includes(query)) &&
		(!status || item.status === status),
	);
	const rows = visibleItems.map((item) => {
		const row = document.createElement("tr");
		for (const value of section.cells(item)) row.insertCell().append(value);
		row.insertCell().append(
			actionButton(section, "edit", item),
			actionButton(section, "delete", item),
		);
		return row;
	});
	if (!rows.length) {
		const row = document.createElement("tr");
		const cell = row.insertCell();
		cell.colSpan = section.columns;
		cell.textContent = items.length ? "No matching items." : "No items yet.";
		rows.push(row);
	}
	$(section.body).replaceChildren(...rows);
}

function renderStats(series, comics, wishlist) {
	const ratings = comics.map((comic) => comic.rating).filter((rating) => rating !== null && rating !== undefined);
	const countStatus = (status) => comics.filter((comic) => comic.status === status).length;
	const wishlistTotal = wishlist.reduce((total, item) => total + item.target_price, 0);

	$("stat-series").textContent = series.length;
	$("stat-comics").textContent = comics.length;
	$("stat-unread").textContent = countStatus("unread");
	$("stat-reading").textContent = countStatus("reading");
	$("stat-read").textContent = countStatus("read");
	$("stat-rating").textContent = ratings.length
		? (ratings.reduce((sum, rating) => sum + rating, 0) / ratings.length).toFixed(1)
		: "-";
	$("stat-wishlist").textContent = wishlist.length;
	$("stat-wishlist-total").textContent = `€ ${wishlistTotal.toFixed(2)}`;
}

async function refresh() {
	const [series, comics, wishlist] = await Promise.all(sections.map((s) => request(s.url)));
	seriesList = series;
	fillSeriesSelects();
	[series, comics, wishlist].forEach((items, i) => render(sections[i], items));
	renderStats(series, comics, wishlist);
}

for (const section of sections) {
	const form = $(section.form);
	form.hidden = true;
	const body = $(section.body);

	body.addEventListener("click", async (event) => {
		const button = event.target.closest("button[data-action]");
		if (!button || !body.contains(button)) return;

		const item = JSON.parse(button.dataset.item);
		if (button.dataset.action === "edit") {
			form.reset();
			for (const field of form.elements) {
				if (field.name) field.value = item[field.name] ?? "";
			}
			form.dataset.id = item.id;
			form.hidden = false;
			form.scrollIntoView({ behavior: "smooth", block: "center" });
			return;
		}

		if (!confirm("Delete this item?")) return;
		try {
			await request(`${section.url}/${item.id}`, "DELETE");
			closeForm(section);
			await refresh();
		} catch (error) {
			alert(error.message);
		}
	});
	$(section.search).addEventListener("input", () => render(section, section.items ?? []));
	if (section.statusFilter) {
		$(section.statusFilter).addEventListener("change", () => render(section, section.items ?? []));
	}

	$(section.add).addEventListener("click", () => {
		const wasHidden = form.hidden || form.dataset.id;
		closeForm(section);
		form.hidden = !wasHidden;
	});

	form.addEventListener("submit", async (event) => {
		event.preventDefault();
		const id = form.dataset.id;
		try {
			await request(id ? `${section.url}/${id}` : section.url, id ? "PATCH" : "POST", section.read(form.elements));
			closeForm(section);
			await refresh();
		} catch (error) {
			alert(error.message);
		}
	});
}

$("export-archive-btn").addEventListener("click", () => {
	window.location.assign("/api/archive/export");
});

const importInput = $("import-archive-input");
$("import-archive-btn").addEventListener("click", () => importInput.click());
importInput.addEventListener("change", async () => {
	const file = importInput.files?.[0];
	if (!file) return;

	try {
		const archive = JSON.parse(await file.text());
		if (!confirm("Importing this file will replace the current archive. Continue?")) return;
		await request("/api/archive/import", "POST", archive);
		await refresh();
		alert("Archive imported successfully.");
	} catch (error) {
		alert(error.message);
	} finally {
		importInput.value = "";
	}
});

refresh().catch((error) => alert(error.message));
