interface AccessTokenClaims {
  sub: string;
  role: "EMPLOYEE" | "MANAGER" | "HR_ADMIN";
  exp: number;
}

// Client-side decode only, for reading non-sensitive claims to drive UI
// (e.g. which sidebar sections to show). The token's signature is never
// verified here — that already happened server-side when it was issued,
// and every API request is re-validated by the backend regardless.
export function decodeAccessToken(token: string): AccessTokenClaims | null {
  try {
    const payload = token.split(".")[1];
    const json = atob(payload.replace(/-/g, "+").replace(/_/g, "/"));
    return JSON.parse(json) as AccessTokenClaims;
  } catch {
    return null;
  }
}
