/* FoodBridge frontend. Plain JavaScript, no build step needed. */
(() => {
  "use strict";

  const REFRESH_MS = 30000;
  const PICKUPS_KEY = "foodbridge.pickups";
  const MAX_HOURS = 48;

  const $ = (selector) => document.querySelector(selector);
  const els = {
    stats: $("#stats"),
    offers: $("#offers"),
    empty: $("#empty"),
    emptyText: $("#empty-text"),
    filter: $("#area-filter"),
    form: $("#offer-form"),
    formError: $("#form-error"),
    submit: $("#submit-offer"),
    pickedSection: $("#pickups"),
    pickedList: $("#pickup-list"),
    dialog: $("#claim-dialog"),
    claimForm: $("#claim-form"),
    claimTitle: $("#claim-title"),
    claimName: $("#claimer-name"),
    claimError: $("#claim-error"),
    claimResult: $("#claim-result"),
    claimContact: $("#claim-contact"),
    toast: $("#toast"),
  };

  let offers = [];
  let activeOffer = null;
  let toastTimer = null;

  /* ---------------------------------------------------------------- helpers */
  // Always build elements with textContent so user input can never inject HTML.
  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  async function request(path, options = {}) {
    const response = await fetch(path, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(data.error || "Something went wrong. Please try again.");
    }
    return data;
  }

  const plural = (count, word) => `${count} ${word}${count === 1 ? "" : "s"}`;

  function formatDuration(ms) {
    const minutes = Math.max(1, Math.floor(ms / 60000));
    if (minutes < 60) return plural(minutes, "min").replace("mins", "min");
    const hours = Math.floor(minutes / 60);
    const rest = minutes % 60;
    return rest ? `${hours} h ${rest} min` : `${hours} h`;
  }

  function urgency(ms) {
    if (ms < 45 * 60000) return "urgent";
    if (ms < 2 * 3600000) return "soon";
    return "ok";
  }

  function showToast(message) {
    els.toast.textContent = message;
    els.toast.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => els.toast.classList.remove("show"), 3500);
  }

  /* -------------------------------------------------------------- rendering */
  function renderStats(stats) {
    els.stats.textContent =
      `${plural(stats.open_offers, "offer")} open right now. ` +
      `${plural(stats.meals_shared, "meal")} shared so far.`;
  }

  function renderOffer(offer, now) {
    const pickupBy = new Date(offer.pickup_by).getTime();
    const msLeft = pickupBy - now;
    const span = pickupBy - new Date(offer.created_at).getTime();
    const remaining = span > 0 ? Math.max(0, Math.min(1, msLeft / span)) : 0;

    const item = el("li", `offer ${urgency(msLeft)}`);

    const body = el("div", "offer-body");
    body.append(el("h3", "offer-title", offer.title));
    const meta = el("p", "offer-meta");
    meta.append(el("strong", "", plural(offer.servings, "serving")), ` in ${offer.area}`);
    body.append(meta);
    if (offer.description) body.append(el("p", "offer-desc", offer.description));

    const side = el("div", "offer-side");
    const bar = el("div", "bar");
    bar.setAttribute("aria-hidden", "true");
    const fill = el("div", "bar-fill");
    fill.style.width = `${Math.round(remaining * 100)}%`;
    bar.append(fill);
    const button = el("button", "btn btn-solid", "Pick this up");
    button.type = "button";
    button.addEventListener("click", () => openClaim(offer));
    side.append(bar, el("p", "time-left", `Pick up within ${formatDuration(msLeft)}`), button);

    item.append(body, side);
    return item;
  }

  function renderOffers() {
    const now = Date.now();
    const visible = offers.filter((offer) => new Date(offer.pickup_by).getTime() > now);
    els.offers.replaceChildren(...visible.map((offer) => renderOffer(offer, now)));
    els.empty.hidden = visible.length > 0;
    els.emptyText.textContent = els.filter.value.trim()
      ? "No food is listed in that area right now."
      : "Nothing is listed right now. If you have extra food, post it and let people nearby know.";
  }

  /* ------------------------------------------------------ saved pickups */
  function loadPickups() {
    try {
      return JSON.parse(localStorage.getItem(PICKUPS_KEY)) || [];
    } catch {
      return [];
    }
  }

  function savePickup(pickup) {
    try {
      localStorage.setItem(PICKUPS_KEY, JSON.stringify([pickup, ...loadPickups()].slice(0, 10)));
    } catch {
      /* Storage can be blocked. The dialog still showed the contact. */
    }
    renderPickups();
  }

  function renderPickups() {
    const now = Date.now();
    const active = loadPickups().filter((p) => new Date(p.pickup_by).getTime() > now);
    els.pickedSection.hidden = active.length === 0;
    els.pickedList.replaceChildren(
      ...active.map((pickup) => {
        const item = el("li");
        const until = new Date(pickup.pickup_by).toLocaleString([], {
          weekday: "short", hour: "numeric", minute: "2-digit",
        });
        item.append(
          el("strong", "", pickup.title),
          el("span", "", `${pickup.area}. Collect before ${until}.`),
          el("strong", "", pickup.contact),
        );
        return item;
      })
    );
  }

  /* ------------------------------------------------------------ data loading */
  async function refresh() {
    const area = els.filter.value.trim();
    const query = area ? `?area=${encodeURIComponent(area)}` : "";
    try {
      const [list, stats] = await Promise.all([
        request(`/api/offers${query}`),
        request("/api/stats"),
      ]);
      offers = list.offers;
      renderStats(stats);
      renderOffers();
      renderPickups();
    } catch {
      els.stats.textContent = "Could not load offers. Check your connection.";
    }
  }

  /* ----------------------------------------------------------- claim dialog */
  function openClaim(offer) {
    activeOffer = offer;
    els.claimTitle.textContent = offer.title;
    els.claimForm.reset();
    els.claimError.textContent = "";
    els.claimForm.hidden = false;
    els.claimResult.hidden = true;
    els.dialog.showModal();
  }

  els.claimForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    els.claimError.textContent = "";
    try {
      const data = await request(`/api/offers/${activeOffer.id}/claim`, {
        method: "POST",
        body: JSON.stringify({ name: els.claimName.value }),
      });
      els.claimContact.textContent = data.contact;
      els.claimForm.hidden = true;
      els.claimResult.hidden = false;
      savePickup({
        title: data.offer.title,
        area: data.offer.area,
        pickup_by: data.offer.pickup_by,
        contact: data.contact,
      });
      refresh();
    } catch (error) {
      els.claimError.textContent = error.message;
      refresh();
    }
  });

  els.dialog.addEventListener("click", (event) => {
    if (event.target.closest("[data-close]")) els.dialog.close();
  });

  /* ---------------------------------------------------------- share form */
  function toLocalInputValue(date) {
    return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
  }

  function setPickupDefaults() {
    const field = els.form.elements.pickup_by;
    const now = new Date();
    field.min = toLocalInputValue(now);
    field.max = toLocalInputValue(new Date(now.getTime() + MAX_HOURS * 3600000));
    field.value = toLocalInputValue(new Date(now.getTime() + 2 * 3600000));
  }

  els.form.addEventListener("submit", async (event) => {
    event.preventDefault();
    els.formError.textContent = "";
    const fields = new FormData(els.form);
    const pickup = new Date(fields.get("pickup_by"));
    if (Number.isNaN(pickup.getTime())) {
      els.formError.textContent = "Choose a pickup time.";
      return;
    }

    els.submit.disabled = true;
    try {
      await request("/api/offers", {
        method: "POST",
        body: JSON.stringify({
          title: fields.get("title"),
          description: fields.get("description"),
          servings: Number(fields.get("servings")),
          area: fields.get("area"),
          contact: fields.get("contact"),
          pickup_by: pickup.toISOString(),
        }),
      });
      els.form.reset();
      setPickupDefaults();
      showToast("Posted. People nearby can see it now.");
      await refresh();
    } catch (error) {
      els.formError.textContent = error.message;
    } finally {
      els.submit.disabled = false;
    }
  });

  /* ------------------------------------------------------------------ start */
  let filterTimer = null;
  els.filter.addEventListener("input", () => {
    clearTimeout(filterTimer);
    filterTimer = setTimeout(refresh, 300);
  });

  setPickupDefaults();
  refresh();
  setInterval(refresh, REFRESH_MS);
})();
