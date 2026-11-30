export function getCookie(name) {
  const value = `; ${document.cookie}`;
  const parts = value.split(`; ${name}=`);
  if (parts.length === 2) return decodeURIComponent(parts.pop().split(";").shift());
  return "";
}

const loadingBar = () => document.getElementById("vcLoadingBar");

function setLoading(active) {
  const bar = loadingBar();
  if (!bar) return;
  if (active) {
    bar.classList.add("is-active");
  } else {
    bar.style.width = "100%";
    setTimeout(() => {
      bar.classList.remove("is-active");
      bar.style.width = "0";
    }, 180);
  }
}

export async function apiRequest(url, options = {}) {
  const method = (options.method || "GET").toUpperCase();
  const headers = new Headers(options.headers || {});
  if (!headers.has("X-CSRFToken") && !["GET", "HEAD", "OPTIONS"].includes(method)) {
    const csrf = getCookie("csrftoken");
    if (csrf) headers.set("X-CSRFToken", csrf);
  }
  if (!(options.body instanceof FormData) && !headers.has("Content-Type") && options.body) {
    headers.set("Content-Type", "application/json");
  }

  const maxAttempts = method === "GET" && options.retry !== false ? 2 : 1;
  let lastError;
  setLoading(true);

  try {
    for (let attempt = 1; attempt <= maxAttempts; attempt++) {
      try {
        const res = await fetch(url, {
          credentials: "same-origin",
          ...options,
          method,
          headers,
        });

        if (res.status === 401) {
          window.location.href = `/accounts/login/?next=${encodeURIComponent(window.location.pathname)}`;
          throw new Error("Session expired. Redirecting to login.");
        }

        const contentType = res.headers.get("content-type") || "";
        const isJson = contentType.includes("application/json");
        const payload = isJson ? await res.json() : await res.text();

        if (!res.ok) {
          const errMsg =
            (isJson && payload?.error?.message) ||
            (isJson && payload?.detail) ||
            `Request failed (${res.status})`;
          const err = new Error(errMsg);
          err.status = res.status;
          err.fields = isJson ? payload?.error?.fields || {} : {};
          err.payload = payload;
          throw err;
        }

        return payload;
      } catch (err) {
        lastError = err;
        if (err.name === "AbortError" || attempt >= maxAttempts || (err.status && err.status < 500)) {
          throw err;
        }
      }
    }
    throw lastError;
  } finally {
    setLoading(false);
  }
}

export const api = {
  get: (url, opts = {}) => apiRequest(url, { ...opts, method: "GET" }),
  post: (url, data, opts = {}) =>
    apiRequest(url, { ...opts, method: "POST", body: data instanceof FormData ? data : JSON.stringify(data || {}) }),
  patch: (url, data, opts = {}) =>
    apiRequest(url, { ...opts, method: "PATCH", body: data instanceof FormData ? data : JSON.stringify(data || {}) }),
  del: (url, opts = {}) => apiRequest(url, { ...opts, method: "DELETE" }),
};
