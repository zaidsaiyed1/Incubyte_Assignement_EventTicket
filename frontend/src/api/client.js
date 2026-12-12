const ACCESS_KEY = 'access_token';
const REFRESH_KEY = 'refresh_token';

let refreshPromise = null;
let unauthorizedHandler = null;

export class ApiError extends Error {
  constructor(message, status, data = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.data = data;
  }
}

export function setUnauthorizedHandler(handler) {
  unauthorizedHandler = handler;
}

export function getStoredTokens() {
  return {
    access: localStorage.getItem(ACCESS_KEY),
    refresh: localStorage.getItem(REFRESH_KEY),
  };
}

export function setStoredTokens({ access, refresh }) {
  if (access) localStorage.setItem(ACCESS_KEY, access);
  if (refresh) localStorage.setItem(REFRESH_KEY, refresh);
}

export function clearStoredTokens() {
  localStorage.removeItem(ACCESS_KEY);
  localStorage.removeItem(REFRESH_KEY);
}

export function extractErrorMessage(data, fallback = 'Something went wrong.') {
  if (!data) return fallback;
  if (typeof data === 'string') return data;
  if (typeof data.detail === 'string') return data.detail;
  if (Array.isArray(data.non_field_errors) && data.non_field_errors[0]) {
    return String(data.non_field_errors[0]);
  }
  for (const [key, value] of Object.entries(data)) {
    if (Array.isArray(value) && value[0]) {
      return `${key}: ${value[0]}`;
    }
    if (typeof value === 'string' && value.trim()) {
      return value;
    }
  }
  return fallback;
}

async function parseJsonSafe(response) {
  const contentType = response.headers.get('content-type') || '';
  if (!contentType.includes('application/json')) return null;
  try {
    return await response.json();
  } catch {
    return null;
  }
}

async function refreshAccessToken() {
  const { refresh } = getStoredTokens();
  if (!refresh) return null;

  if (!refreshPromise) {
    refreshPromise = (async () => {
      const resp = await fetch('/api/auth/refresh', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh }),
      });
      if (!resp.ok) return null;
      const data = await parseJsonSafe(resp);
      if (!data?.access) return null;
      setStoredTokens({ access: data.access, refresh: data.refresh });
      return data.access;
    })().finally(() => {
      refreshPromise = null;
    });
  }

  return refreshPromise;
}

export async function apiRequest(path, options = {}, config = {}) {
  const { skipAuth = false, onUnauthorized = unauthorizedHandler } = config;

  const performFetch = (token) => {
    const headers = new Headers(options.headers || {});
    if (options.body && !(options.body instanceof FormData) && !headers.has('Content-Type')) {
      headers.set('Content-Type', 'application/json');
    }
    if (!skipAuth && token) {
      headers.set('Authorization', `Bearer ${token}`);
    }
    return fetch(path, { ...options, headers });
  };

  let { access } = getStoredTokens();
  let response = await performFetch(access);

  if (response.status === 401 && !skipAuth) {
    const freshAccess = await refreshAccessToken();
    if (freshAccess) {
      response = await performFetch(freshAccess);
    } else {
      clearStoredTokens();
      if (typeof onUnauthorized === 'function') onUnauthorized();
      throw new ApiError('Session expired. Please sign in again.', 401);
    }
  }

  const data = await parseJsonSafe(response);
  if (!response.ok) {
    if (response.status === 401 && !skipAuth) {
      clearStoredTokens();
      if (typeof onUnauthorized === 'function') onUnauthorized();
    }
    throw new ApiError(
      extractErrorMessage(data, `Request failed with status ${response.status}`),
      response.status,
      data
    );
  }

  return data;
}
