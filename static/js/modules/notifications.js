import { api } from "../core/api.js";
import { toast } from "../core/toast.js";
import { escapeHtml } from "../core/utils.js";

async function loadNotifications() {
  const box = document.getElementById("notificationsList");
  const res = await api.get("/api/v1/notifications/?page_size=50");
  const items = res.results || [];
  if (!items.length) {
    box.innerHTML = `<div class="text-center py-5 text-muted">You are all caught up!</div>`;
    return;
  }
  box.innerHTML = items
    .map(
      (n) => `
      <div class="p-3 border rounded-3 mb-2 d-flex justify-content-between align-items-center ${n.is_read ? "bg-white" : "bg-light border-success"}">
        <div>
          <div class="fw-semibold">${escapeHtml(n.title)} ${!n.is_read ? `<span class="vc-badge vc-badge-primary ms-1">New</span>` : ""}</div>
          <div class="small text-muted">${escapeHtml(n.message)} &bull; ${escapeHtml(n.created_at.slice(0, 16).replace("T", " "))}</div>
        </div>
        <div class="d-flex gap-2">
          ${n.link_url ? `<a href="${escapeHtml(n.link_url)}" class="vc-btn vc-btn-outline vc-btn-sm">Open</a>` : ""}
          ${!n.is_read ? `<button class="vc-btn vc-btn-ghost vc-btn-sm" data-read-id="${n.id}">Mark Read</button>` : ""}
        </div>
      </div>`
    )
    .join("");
}

document.getElementById("notificationsList")?.addEventListener("click", async (e) => {
  const btn = e.target.closest("[data-read-id]");
  if (!btn) return;
  await api.post(`/api/v1/notifications/${btn.dataset.readId}/read/`, {});
  loadNotifications();
});

document.getElementById("btnMarkAllRead")?.addEventListener("click", async () => {
  await api.post("/api/v1/notifications/read-all/", {});
  toast.success("All notifications marked as read.");
  loadNotifications();
});

loadNotifications();
