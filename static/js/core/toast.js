const ICONS = {
  success: "check-circle-2",
  error: "alert-circle",
  warning: "alert-triangle",
  info: "info",
};

const BG_MAP = {
  success: "text-bg-success",
  error: "text-bg-danger",
  warning: "text-bg-warning",
  info: "text-bg-primary",
};

export function showToast(message, type = "info", delay = 4000) {
  const container = document.getElementById("vcToastContainer");
  if (!container || !window.bootstrap) {
    console.log(`[${type}] ${message}`);
    return;
  }

  const toastEl = document.createElement("div");
  toastEl.className = `toast align-items-center border-0 shadow-sm ${BG_MAP[type] || BG_MAP.info}`;
  toastEl.setAttribute("role", "alert");
  toastEl.setAttribute("aria-live", "assertive");
  toastEl.setAttribute("aria-atomic", "true");

  const wrapper = document.createElement("div");
  wrapper.className = "d-flex";

  const body = document.createElement("div");
  body.className = "toast-body d-flex align-items-center gap-2";
  body.textContent = message;

  const closeBtn = document.createElement("button");
  closeBtn.type = "button";
  closeBtn.className = "btn-close btn-close-white me-2 m-auto";
  closeBtn.setAttribute("data-bs-dismiss", "toast");
  closeBtn.setAttribute("aria-label", "Close");

  wrapper.appendChild(body);
  wrapper.appendChild(closeBtn);
  toastEl.appendChild(wrapper);
  container.appendChild(toastEl);

  const instance = new window.bootstrap.Toast(toastEl, { delay });
  toastEl.addEventListener("hidden.bs.toast", () => toastEl.remove());
  instance.show();
}

export const toast = {
  success: (msg) => showToast(msg, "success"),
  error: (msg) => showToast(msg, "error", 5500),
  warning: (msg) => showToast(msg, "warning", 5000),
  info: (msg) => showToast(msg, "info"),
};

window.vcToast = toast;
