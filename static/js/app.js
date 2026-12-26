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

const sections = [
	{
		name: "series", url: "/api/series", form: "series-form", add: "add-series-btn", body: "series-table-body",
		cells: (s) => [s.id, s.title, s.publisher, s.genre],
		read: (f) => ({ title: f.title.value.trim(), publisher: f.publisher.value.trim(), genre: f.genre.value.trim() }),
	},
	{
		name: "comics", url: "/api/comics", form: "comic-form", add: "add-comic-btn", body: "comics-table-body",
		cells: (c) => [c.id, seriesTitle(c.series_id), c.author, c.volume_number, STATUS[c.status] ?? c.status, c.rating ?? "-"],
		read: (f) => ({
			series_id: Number(f.series_id.value),
			volume_number: Number(f.volume_number.value),
			author: f.author.value.trim(),
			status: f.status.value,
			rating: f.rating.value === "" ? null : Number(f.rating.value),
		}),
	},
	{
		name: "wishlist", url: "/api/wishlist", form: "wishlist-form", add: "add-wishlist-btn", body: "wishlist-table-body",
		cells: (w) => [w.id, seriesTitle(w.series_id), w.volume_number, `€ ${w.target_price.toFixed(2)}`, shopLink(w.shop_url)],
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
	const rows = items.map((item) => {
		const row = document.createElement("tr");
		for (const value of section.cells(item)) row.insertCell().append(value);
		row.insertCell().append(
			actionButton(section, "edit", item),
			actionButton(section, "delete", item),
		);
		return row;
	});
	$(section.body).replaceChildren(...rows);
}

async function refresh() {
	const [series, comics, wishlist] = await Promise.all(sections.map((s) => request(s.url)));
	seriesList = series;
	fillSeriesSelects();
	[series, comics, wishlist].forEach((items, i) => render(sections[i], items));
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

refresh().catch((error) => alert(error.message));
