import { api } from "./api.js";
import { debounce, escapeHtml } from "./utils.js";

export class ServerTable {
  constructor({
    containerId,
    endpoint,
    columns,
    searchInputId = null,
    filterSelectors = [],
    pageSize = 20,
    emptyMessage = "No records found.",
    onRowClick = null,
  }) {
    this.container = document.getElementById(containerId);
    this.endpoint = endpoint;
    this.columns = columns;
    this.pageSize = pageSize;
    this.page = 1;
    this.search = "";
    this.ordering = "";
    this.emptyMessage = emptyMessage;
    this.onRowClick = onRowClick;
    this.filterEls = filterSelectors.map((s) => document.querySelector(s)).filter(Boolean);

    if (searchInputId) {
      const searchEl = document.getElementById(searchInputId);
      if (searchEl) {
        searchEl.addEventListener(
          "input",
          debounce((e) => {
            this.search = e.target.value.trim();
            this.page = 1;
            this.load();
          }, 300)
        );
      }
    }

    this.filterEls.forEach((el) => {
      el.addEventListener("change", () => {
        this.page = 1;
        this.load();
      });
    });
  }

  buildUrl() {
    const url = new URL(this.endpoint, window.location.origin);
    url.searchParams.set("page", String(this.page));
    url.searchParams.set("page_size", String(this.pageSize));
    if (this.search) url.searchParams.set("search", this.search);
    if (this.ordering) url.searchParams.set("ordering", this.ordering);

    this.filterEls.forEach((el) => {
      const name = el.dataset.filter || el.name;
      if (name && el.value) url.searchParams.set(name, el.value);
    });
    return url.toString();
  }

  renderSkeleton() {
    if (!this.container) return;
    const rows = Array.from({ length: 5 })
      .map(
        () =>
          `<tr>${this.columns
            .map(() => `<td><div class="vc-skeleton" style="height:16px;width:80%;"></div></td>`)
            .join("")}</tr>`
      )
      .join("");
    this.container.innerHTML = `
      <div class="vc-table-wrap">
        <table class="vc-table"><tbody>${rows}</tbody></table>
      </div>`;
  }

  async load() {
    if (!this.container) return;
    this.renderSkeleton();
    try {
      const data = await api.get(this.buildUrl());
      const rows = data.results || data.data || [];
      this.render(rows, data);
    } catch (err) {
      this.container.innerHTML = `
        <div class="text-center py-5">
          <p class="text-danger mb-2">${escapeHtml(err.message)}</p>
          <button class="vc-btn vc-btn-outline vc-btn-sm" data-vc-retry>Retry</button>
        </div>`;
      this.container.querySelector("[data-vc-retry]")?.addEventListener("click", () => this.load());
    }
  }

  render(rows, meta) {
    if (!rows.length) {
      this.container.innerHTML = `
        <div class="text-center py-5 text-muted">
          <div class="mb-2"><i data-lucide="inbox" style="width:34px;height:34px;"></i></div>
          <p class="mb-0">${escapeHtml(this.emptyMessage)}</p>
        </div>`;
      window.lucide?.createIcons?.();
      return;
    }

    const headHtml = this.columns
      .map((col) => {
        const sortAttr = col.sortKey ? `style="cursor:pointer" data-sort="${col.sortKey}"` : "";
        return `<th ${sortAttr}>${escapeHtml(col.label)}</th>`;
      })
      .join("");

    const bodyHtml = rows
      .map((row) => {
        const cells = this.columns
          .map((col) => {
            const val = col.render ? col.render(row) : escapeHtml(row[col.key] ?? "-");
            return `<td data-label="${escapeHtml(col.label)}">${val}</td>`;
          })
          .join("");
        return `<tr data-id="${escapeHtml(row.id)}">${cells}</tr>`;
      })
      .join("");

    const total = meta.count ?? rows.length;
    const totalPages = meta.total_pages ?? 1;

    this.container.innerHTML = `
      <div class="vc-table-wrap">
        <table class="vc-table vc-table-responsive-cards">
          <thead><tr>${headHtml}</tr></thead>
          <tbody>${bodyHtml}</tbody>
        </table>
      </div>
      <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mt-3">
        <div class="text-muted small tabular-nums">Showing ${rows.length} of ${total} records (Page ${this.page} of ${totalPages})</div>
        <div class="d-flex align-items-center gap-2">
          <button class="vc-btn vc-btn-outline vc-btn-sm" data-vc-prev ${this.page <= 1 ? "disabled" : ""}>Previous</button>
          <button class="vc-btn vc-btn-outline vc-btn-sm" data-vc-next ${this.page >= totalPages ? "disabled" : ""}>Next</button>
        </div>
      </div>`;

    this.container.querySelectorAll("th[data-sort]").forEach((th) => {
      th.addEventListener("click", () => {
        const key = th.dataset.sort;
        this.ordering = this.ordering === key ? `-${key}` : key;
        this.load();
      });
    });

    this.container.querySelector("[data-vc-prev]")?.addEventListener("click", () => {
      if (this.page > 1) {
        this.page -= 1;
        this.load();
      }
    });
    this.container.querySelector("[data-vc-next]")?.addEventListener("click", () => {
      if (this.page < totalPages) {
        this.page += 1;
        this.load();
      }
    });

    if (this.onRowClick) {
      this.container.querySelectorAll("tbody tr").forEach((tr, idx) => {
        tr.style.cursor = "pointer";
        tr.addEventListener("click", (e) => {
          if (e.target.closest("a, button")) return;
          this.onRowClick(rows[idx]);
        });
      });
    }

    window.lucide?.createIcons?.();
  }
}
