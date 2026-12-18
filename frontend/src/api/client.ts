const API_BASE =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export function getStoredToken(): string | null {
  return localStorage.getItem("bhojan_token");
}

export function getStoredHouseholdId(): number | null {
  const val = localStorage.getItem("bhojan_household_id");
  return val ? Number(val) : null;
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
  includeHouseholdQuery = false
): Promise<T> {
  const token = getStoredToken();
  const householdId = getStoredHouseholdId();

  let url = `${API_BASE}${path}`;
  if (includeHouseholdQuery && householdId && !url.includes("household_id=")) {
    url += (url.includes("?") ? "&" : "?") + `household_id=${householdId}`;
  }

  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...((options.headers as Record<string, string>) || {}),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const resp = await fetch(url, { ...options, headers });
  if (resp.status === 204) {
    return undefined as T;
  }
  const text = await resp.text();
  let data: any = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { detail: text };
  }

  if (!resp.ok) {
    const msg =
      (data && (data.detail || data.message)) ||
      `Request failed with status ${resp.status}`;
    throw new ApiError(typeof msg === "string" ? msg : JSON.stringify(msg), resp.status);
  }
  return data as T;
}
