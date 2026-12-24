import {actionLabel,reportAction} from "./actionFeedback";
import type { LoginResponse } from "@/types/auth";

// Une valeur vide signifie « même origine » (déploiement derrière Nginx).
// Une URL vide conserve les appels sur l'origine du frontend. En production,
// Nginx relaie alors /api/* vers FastAPI sans conflit avec la CSP du navigateur.
const API_URL = (import.meta.env.VITE_API_URL ?? "").replace(/\/$/, "");
const API_PREFIX = `/${(import.meta.env.VITE_API_PREFIX || "/api/v1").replace(/^\/+|\/+$/g, "")}`;
const TIMEOUT_MS = Number(import.meta.env.VITE_API_TIMEOUT_MS || 10000);
const ACCESS_KEY = "sagecare_access_token";
const REFRESH_KEY = "sagecare_refresh_token";
const REMEMBER_KEY = "sagecare_remember_session";

export class ApiError extends Error {
  constructor(public status: number, public code: string, message: string) { super(message); }
}

function activeStorage() { return localStorage.getItem(REMEMBER_KEY) === "true" ? localStorage : sessionStorage; }
export const sessionStore = {
  accessToken: () => sessionStorage.getItem(ACCESS_KEY) || localStorage.getItem(ACCESS_KEY),
  refreshToken: () => sessionStorage.getItem(REFRESH_KEY) || localStorage.getItem(REFRESH_KEY),
  save(tokens: Pick<LoginResponse, "access_token" | "refresh_token">, remember?: boolean) {
    const persistent = remember ?? localStorage.getItem(REMEMBER_KEY) === "true";
    this.clear();
    const storage = persistent ? localStorage : sessionStorage;
    storage.setItem(ACCESS_KEY, tokens.access_token); storage.setItem(REFRESH_KEY, tokens.refresh_token);
    if (persistent) localStorage.setItem(REMEMBER_KEY, "true");
  },
  clear() {
    for (const storage of [localStorage, sessionStorage]) { storage.removeItem(ACCESS_KEY); storage.removeItem(REFRESH_KEY); }
    localStorage.removeItem(REMEMBER_KEY);
  },
};

let refreshPromise: Promise<boolean> | null = null;
async function refreshOnce(): Promise<boolean> {
  const token = sessionStore.refreshToken();
  if (!token) return false;
  if (!refreshPromise) refreshPromise = rawRequest<LoginResponse>("/auth/refresh", { method: "POST", body: JSON.stringify({ refresh_token: token }) }, false)
    .then(data => { sessionStore.save(data); return true; })
    .catch(() => { sessionStore.clear(); return false; })
    .finally(() => { refreshPromise = null; });
  return refreshPromise;
}

export interface ApiBlobResponse { blob: Blob; headers: Headers; }
async function rawRequest<T>(
  path: string,
  init: RequestInit = {},
  authorize = true,
  responseType: "json" | "blob" = "json",
  timeoutMs = TIMEOUT_MS,
): Promise<T> {
  const controller = new AbortController(); const timeout = window.setTimeout(() => controller.abort(), timeoutMs);
  const headers = new Headers(init.headers);
  if (init.body && !(init.body instanceof FormData)) headers.set("Content-Type", "application/json");
  headers.set("Accept", "application/json");
  const token = authorize ? sessionStore.accessToken() : null;
  if (token) headers.set("Authorization", `Bearer ${token}`);
  try {
    const response = await fetch(`${API_URL}${API_PREFIX}${path}`, { ...init, headers, signal: controller.signal });
    if (response.ok) {
      if (response.status === 204) return undefined as T;
      if (responseType === "blob") return { blob: await response.blob(), headers: response.headers } as T;
      return await response.json() as T;
    }
    let detail: { code?: string; message?: string } = {};
    try { const payload = await response.json(); detail = payload.detail || {}; } catch { /* réponse non JSON */ }
    throw new ApiError(response.status, detail.code || "API_ERROR", detail.message || "Erreur du serveur");
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (error instanceof DOMException && error.name === "AbortError") throw new ApiError(0, "TIMEOUT", "Le serveur met trop de temps à répondre.");
    throw new ApiError(0, "NETWORK_ERROR", "Le serveur est actuellement indisponible.");
  } finally { window.clearTimeout(timeout); }
}

export async function apiRequest<T>(
  path: string,
  init: RequestInit = {},
  options: { public?: boolean; retry401?: boolean; timeoutMs?: number } = {},
): Promise<T> {
  const label = actionLabel(path, init.method);
  if (!label) return requestWithRetry<T>(path, init, options);
  reportAction(label, "start");
  try {
    const result = await requestWithRetry<T>(path, init, options);
    reportAction(label, "success");
    return result;
  } catch (error) {
    reportAction(label, "error");
    throw error;
  }
}

async function requestWithRetry<T>(
  path: string,
  init: RequestInit = {},
  options: { public?: boolean; retry401?: boolean; timeoutMs?: number } = {},
): Promise<T> {
  try { return await rawRequest<T>(path, init, !options.public, "json", options.timeoutMs); }
  catch (error) {
    const excluded = path === "/auth/login" || path === "/auth/refresh";
    if (error instanceof ApiError && error.status === 401 && !options.public && options.retry401 !== false && !excluded && await refreshOnce())
      return rawRequest<T>(path, init, true, "json", options.timeoutMs);
    throw error;
  }
}

export async function apiBlobRequest(path: string, init: RequestInit = {}, retry401 = true): Promise<ApiBlobResponse> {
  try { return await rawRequest<ApiBlobResponse>(path, init, true, "blob"); }
  catch (error) {
    if (error instanceof ApiError && error.status === 401 && retry401 && await refreshOnce()) return rawRequest<ApiBlobResponse>(path, init, true, "blob");
    throw error;
  }
}

export function userMessage(error: unknown, login = false): string {
  if (login && error instanceof ApiError && [401, 403].includes(error.status)) return "Email ou mot de passe incorrect.";
  if (!(error instanceof ApiError)) return "Une erreur inattendue est survenue.";
  if (error.code === "TIMEOUT" || error.code === "NETWORK_ERROR" || error.status === 503) return "Le serveur est actuellement indisponible.";
  if (error.status === 401) return "Votre session a expiré. Veuillez vous reconnecter.";
  if (error.status === 403) return "Vous n’avez pas l’autorisation d’accéder à cette page.";
  if (error.status === 404) return "La ressource demandée est introuvable.";
  if (error.status === 409) return error.message || "Cette action entre en conflit avec les données existantes.";
  if (error.status === 413) return "Le fichier envoyé dépasse la taille autorisée.";
  if (error.status === 415) return "Ce type de fichier n’est pas autorisé.";
  if (error.status === 422) return error.message || "Les informations envoyées ne sont pas valides.";
  if (error.status === 429) return "Trop de requêtes ont été envoyées. Veuillez réessayer plus tard.";
  if (error.status >= 500) return "Une erreur serveur est survenue.";
  return error.message || "La requête n’a pas pu être traitée.";
}
