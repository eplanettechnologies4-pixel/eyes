export function openModal(modalId) {
  const el = document.getElementById(modalId);
  if (!el || !window.bootstrap) return null;
  const instance = window.bootstrap.Modal.getOrCreateInstance(el);
  instance.show();
  return instance;
}

export function closeModal(modalId) {
  const el = document.getElementById(modalId);
  if (!el || !window.bootstrap) return;
  const instance = window.bootstrap.Modal.getInstance(el);
  if (instance) instance.hide();
}

export function confirmDialog({ title = "Confirm Action", message = "Are you sure?", confirmText = "Confirm", danger = false } = {}) {
  return new Promise((resolve) => {
    const el = document.getElementById("vcConfirmModal");
    if (!el || !window.bootstrap) {
      resolve(window.confirm(message));
      return;
    }
    el.querySelector("[data-vc-confirm-title]").textContent = title;
    el.querySelector("[data-vc-confirm-message]").textContent = message;
    const okBtn = el.querySelector("[data-vc-confirm-ok]");
    okBtn.textContent = confirmText;
    okBtn.className = danger ? "vc-btn vc-btn-danger" : "vc-btn vc-btn-primary";

    const modal = window.bootstrap.Modal.getOrCreateInstance(el);
    let settled = false;

    const cleanup = () => {
      okBtn.removeEventListener("click", onConfirm);
      el.removeEventListener("hidden.bs.modal", onCancel);
    };

    const onConfirm = () => {
      settled = true;
      cleanup();
      modal.hide();
      resolve(true);
    };

    const onCancel = () => {
      if (!settled) {
        cleanup();
        resolve(false);
      }
    };

    okBtn.addEventListener("click", onConfirm);
    el.addEventListener("hidden.bs.modal", onCancel, { once: true });
    modal.show();
  });
}
