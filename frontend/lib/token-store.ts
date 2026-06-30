// In-memory only — the access token must never touch localStorage/cookies
// (XSS-readable storage). It's lost on full page reload by design; the app
// shell re-establishes it on mount via POST /auth/refresh, which relies on
// the httpOnly refresh cookie the backend already set.
let accessToken: string | null = null;
let onUnauthorized: (() => void) | null = null;

export function getAccessToken(): string | null {
  return accessToken;
}

export function setAccessToken(token: string | null): void {
  accessToken = token;
}

export function setUnauthorizedHandler(handler: (() => void) | null): void {
  onUnauthorized = handler;
}

export function notifyUnauthorized(): void {
  onUnauthorized?.();
}
