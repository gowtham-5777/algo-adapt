const BASE = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1"
).replace(/\/$/, "");
export const tokenStore = {
  get: () => {
    try {
      return localStorage.getItem("algoadapt_token");
    } catch {
      return null;
    }
  },
  set: (value) => {
    try {
      if (value) localStorage.setItem("algoadapt_token", value);
      else localStorage.removeItem("algoadapt_token");
    } catch {}
  },
};
export async function api(path, { body, ...options } = {}) {
  const token = tokenStore.get();
  let response;
  try {
    response = await fetch(BASE + path, {
      ...options,
      headers: {
        ...(body ? { "Content-Type": "application/json" } : {}),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...options.headers,
      },
      ...(body ? { body: JSON.stringify(body) } : {}),
    });
  } catch (e) {
    if (e.name === "AbortError") throw e;
    throw new Error(
      "Cannot reach AlgoAdapt. Check that the backend is running and try again.",
    );
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 401 && token && tokenStore.get() === token) {
      tokenStore.set(null);
      window.dispatchEvent(new Event("algoadapt:unauthorized"));
    }
    const fields = (data.field_errors || [])
      .map(
        (e) =>
          `${e.field?.replace(/^body\./, "")}: ${e.type?.replaceAll("_", " ")}`,
      )
      .join("; ");
    const error = new Error(
      [data.message || `Request failed (${response.status})`, fields]
        .filter(Boolean)
        .join(" — "),
    );
    Object.assign(error, {
      status: response.status,
      code: data.code,
      request_id: data.request_id,
      field_errors: data.field_errors,
    });
    throw error;
  }
  return data;
}
export async function allPages(path, signal) {
  const first = await api(
    `${path}${path.includes("?") ? "&" : "?"}page=1&page_size=100`,
    { signal },
  );
  const rows = [...first.items];
  for (let page = 2; page <= Math.ceil(first.total / 100); page++) {
    const next = await api(
      `${path}${path.includes("?") ? "&" : "?"}page=${page}&page_size=100`,
      { signal },
    );
    rows.push(...next.items);
  }
  return rows;
}
