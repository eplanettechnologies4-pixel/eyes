import { api } from "./core/api.js";
import { debounce, escapeHtml } from "./core/utils.js";

const modalEl = document.getElementById("vcGlobalSearchModal");
const inputEl = document.getElementById("vcGlobalSearchInput");
const resultsEl = document.getElementById("vcGlobalSearchResults");
const triggerEl = document.getElementById("vcGlobalSearchTrigger");
const RECENT_KEY = "vc_recent_searches";

let activeIndex = -1;

function openPalette() {
  if (!modalEl || !window.bootstrap) return;
  const modal = window.bootstrap.Modal.getOrCreateInstance(modalEl);
  modal.show();
  setTimeout(() => inputEl?.focus(), 180);
  renderRecent();
}

function getRecent() {
  try {
    return JSON.parse(localStorage.getItem(RECENT_KEY) || "[]");
  } catch {
    return [];
  }
}

function saveRecent(label, url) {
  const list = getRecent().filter((i) => i.url !== url);
  list.unshift({ label, url });
  localStorage.setItem(RECENT_KEY, JSON.stringify(list.slice(0, 6)));
}

function renderRecent() {
  if (!resultsEl) return;
  if (inputEl && inputEl.value.trim()) return;
  const recent = getRecent();
  if (!recent.length) {
    resultsEl.innerHTML = `<div class="p-4 text-center text-muted small">Type at least 2 characters to search patients, appointments, invoices, optical orders, or prescriptions.</div>`;
    return;
  }
  resultsEl.innerHTML = `
    <div class="px-3 py-2 text-uppercase small fw-semibold text-muted">Recent</div>
    ${recent
      .map(
        (r) =>
          `<a href="${escapeHtml(r.url)}" class="vc-search-row d-flex align-items-center justify-content-between px-3 py-2 text-decoration-none text-dark rounded-2">
            <span>${escapeHtml(r.label)}</span>
            <span class="small text-muted">Open</span>
          </a>`
      )
      .join("")}`;
}

const doSearch = debounce(async (query) => {
  if (!resultsEl) return;
  if (query.length < 2) {
    renderRecent();
    return;
  }
  resultsEl.innerHTML = `<div class="p-4 text-center text-muted small">Searching...</div>`;
  try {
    const res = await api.get(`/api/v1/search/?q=${encodeURIComponent(query)}`);
    const groups = res.data || {};
    const entries = Object.entries(groups).filter(([, items]) => Array.isArray(items) && items.length);
    if (!entries.length) {
      resultsEl.innerHTML = `<div class="p-4 text-center text-muted small">No matches found for "${escapeHtml(query)}".</div>`;
      return;
    }
    activeIndex = -1;
    resultsEl.innerHTML = entries
      .map(
        ([groupName, items]) => `
        <div class="mb-2">
          <div class="px-3 py-1 text-uppercase small fw-bold text-muted">${escapeHtml(groupName)}</div>
          ${items
            .map(
              (item) => `
              <a href="${escapeHtml(item.url)}" data-label="${escapeHtml(item.title)}"
                 class="vc-search-row d-flex align-items-center justify-content-between px-3 py-2 text-decoration-none text-dark rounded-2">
                <div>
                  <div class="fw-medium">${escapeHtml(item.title)}</div>
                  <div class="small text-muted">${escapeHtml(item.subtitle || "")}</div>
                </div>
                <span class="vc-badge vc-badge-primary">${escapeHtml(item.badge || groupName)}</span>
              </a>`
            )
            .join("")}
        </div>`
      )
      .join("");

    resultsEl.querySelectorAll(".vc-search-row").forEach((row) => {
      row.addEventListener("click", () => saveRecent(row.dataset.label || row.textContent.trim(), row.getAttribute("href")));
    });
  } catch (err) {
    resultsEl.innerHTML = `<div class="p-4 text-center text-danger small">${escapeHtml(err.message)}</div>`;
  }
}, 250);

if (triggerEl) triggerEl.addEventListener("click", openPalette);

if (inputEl) {
  inputEl.addEventListener("input", (e) => doSearch(e.target.value.trim()));
  inputEl.addEventListener("keydown", (e) => {
    const rows = Array.from(resultsEl?.querySelectorAll(".vc-search-row") || []);
    if (!rows.length) return;
    if (e.key === "ArrowDown") {
      e.preventDefault();
      activeIndex = (activeIndex + 1) % rows.length;
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      activeIndex = (activeIndex - 1 + rows.length) % rows.length;
    } else if (e.key === "Enter" && activeIndex >= 0) {
      e.preventDefault();
      rows[activeIndex].click();
      return;
    } else {
      return;
    }
    rows.forEach((r, idx) => r.classList.toggle("bg-light", idx === activeIndex));
  });
}

document.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
    e.preventDefault();
    openPalette();
  } else if (e.key === "/" && !["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName)) {
    e.preventDefault();
    openPalette();
  }
});
