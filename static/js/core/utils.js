export function debounce(fn, wait = 300) {
  let timer;
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), wait);
  };
}

export function escapeHtml(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

export function formatPKR(val) {
  const num = Number(val || 0);
  return `PKR ${num.toLocaleString("en-PK", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

export function formatDate(iso) {
  if (!iso) return "-";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" });
}

export function statusBadge(status) {
  const s = String(status || "");
  const map = {
    Paid: "success",
    Completed: "success",
    Delivered: "success",
    Active: "success",
    Open: "info",
    Ready: "primary",
    "In Consultation": "primary",
    "In Stock": "success",
    "Partially Paid": "warning",
    Waiting: "warning",
    Processing: "info",
    "Quality Check": "info",
    Called: "info",
    Scheduled: "info",
    Confirmed: "primary",
    "Checked In": "primary",
    "Due Today": "warning",
    "Low Stock": "warning",
    Unpaid: "danger",
    Overdue: "danger",
    Cancelled: "muted",
    "No Show": "danger",
    Refunded: "danger",
    Closed: "muted",
    "Out of Stock": "danger",
  };
  const variant = map[s] || "muted";
  return `<span class="vc-badge vc-badge-${variant}">${escapeHtml(s)}</span>`;
}
