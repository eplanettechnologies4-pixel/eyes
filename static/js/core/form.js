import { toast } from "./toast.js";

export function clearFieldErrors(form) {
  form.querySelectorAll(".is-invalid").forEach((el) => el.classList.remove("is-invalid"));
  form.querySelectorAll(".vc-field-error").forEach((el) => el.remove());
}

export function applyFieldErrors(form, fields = {}) {
  clearFieldErrors(form);
  Object.entries(fields).forEach(([name, msgs]) => {
    const input = form.querySelector(`[name="${name}"]`);
    const text = Array.isArray(msgs) ? msgs[0] : String(msgs);
    if (input) {
      input.classList.add("is-invalid");
      const feedback = document.createElement("div");
      feedback.className = "invalid-feedback vc-field-error d-block";
      feedback.textContent = text;
      input.parentElement?.appendChild(feedback);
    }
  });
}

export function withSubmitLock(form, asyncFn) {
  let dirty = false;
  const markDirty = () => { dirty = true; };
  form.addEventListener("input", markDirty);
  form.addEventListener("change", markDirty);

  window.addEventListener("beforeunload", (e) => {
    if (dirty) {
      e.preventDefault();
      e.returnValue = "";
    }
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = form.querySelector('[type="submit"]');
    const originalHtml = btn ? btn.innerHTML : "";
    if (btn) {
      btn.disabled = true;
      btn.innerHTML = `<span class="spinner-border spinner-border-sm me-1"></span> Saving...`;
    }
    clearFieldErrors(form);
    try {
      await asyncFn(form);
      dirty = false;
    } catch (err) {
      if (err.fields && Object.keys(err.fields).length) {
        applyFieldErrors(form, err.fields);
      }
      toast.error(err.message || "Could not save form.");
    } finally {
      if (btn) {
        btn.disabled = false;
        btn.innerHTML = originalHtml;
      }
    }
  });
}
