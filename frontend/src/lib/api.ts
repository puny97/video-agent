const API_URL = process.env.NEXT_PUBLIC_API_URL;

if (!API_URL) {
  throw new Error("NEXT_PUBLIC_API_URL is not configured");
}

const ACCESS_TOKEN_KEY = "videomind_access_token";
const REFRESH_TOKEN_KEY = "videomind_refresh_token";
const USER_EMAIL_KEY = "videomind_user_email";

interface ApiRequestOptions extends RequestInit {
  accessToken?: string;
  authenticated?: boolean;
  skipRefresh?: boolean;
}

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
    public details?: unknown,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export interface StoredTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export const tokenStorage = {
  getAccessToken: () =>
    typeof window !== "undefined"
      ? sessionStorage.getItem(ACCESS_TOKEN_KEY)
      : null,

  getRefreshToken: () =>
    typeof window !== "undefined"
      ? sessionStorage.getItem(REFRESH_TOKEN_KEY)
      : null,

  setTokens: (tokens: StoredTokens) => {
    sessionStorage.setItem(ACCESS_TOKEN_KEY, tokens.access_token);
    sessionStorage.setItem(REFRESH_TOKEN_KEY, tokens.refresh_token);
  },

  clear: () => {
    sessionStorage.removeItem(ACCESS_TOKEN_KEY);
    sessionStorage.removeItem(REFRESH_TOKEN_KEY);
    sessionStorage.removeItem(USER_EMAIL_KEY);
  },

  setUserEmail: (email: string) =>
    sessionStorage.setItem(USER_EMAIL_KEY, email),

  getUserEmail: () =>
    typeof window !== "undefined"
      ? sessionStorage.getItem(USER_EMAIL_KEY)
      : null,
};

let refreshPromise: Promise<string | null> | null = null;

async function refreshAccessToken(): Promise<string | null> {
  const refreshToken = tokenStorage.getRefreshToken();

  if (!refreshToken) return null;

  if (!refreshPromise) {
    refreshPromise = (async () => {
      try {
        const response = await fetch(`${API_URL}/auth/refresh`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ refresh_token: refreshToken }),
          cache: "no-store",
        });

        if (!response.ok) {
          tokenStorage.clear();
          return null;
        }

        const tokens = (await response.json()) as StoredTokens;
        tokenStorage.setTokens(tokens);
        return tokens.access_token;
      } catch {
        tokenStorage.clear();
        return null;
      } finally {
        refreshPromise = null;
      }
    })();
  }

  return refreshPromise;
}

function getErrorMessage(data: unknown, status: number): string {
  if (typeof data === "object" && data !== null && "detail" in data) {
    const detail = (data as { detail: unknown }).detail;

    if (typeof detail === "string") return detail;

    if (Array.isArray(detail)) {
      return detail
        .map((item) =>
          typeof item === "object" && item !== null && "msg" in item
            ? String(item.msg)
            : "Invalid request",
        )
        .join(", ");
    }
  }
  return `API request failed with status ${status}`;
}

export async function apiRequest<T>(
  endpoint: string,
  options: ApiRequestOptions = {},
): Promise<T> {
  const {
    accessToken,
    authenticated = false,
    skipRefresh = false,
    headers,
    ...fetchOptions
  } = options;

  const requestHeaders = new Headers(headers);
  requestHeaders.set("Content-Type", "application/json");

  const currentToken =
    accessToken ?? (authenticated ? tokenStorage.getAccessToken() : null);

  if (currentToken) {
    requestHeaders.set("Authorization", `Bearer ${currentToken}`);
  }

  const response = await fetch(`${API_URL}${endpoint}`, {
    ...fetchOptions,
    headers: requestHeaders,
    cache: "no-store",
  });

  if (response.status === 401 && authenticated && !skipRefresh) {
    const newAccessToken = await refreshAccessToken();

    if (newAccessToken) {
      return apiRequest<T>(endpoint, {
        ...options,
        accessToken: newAccessToken,
        authenticated: true,
        skipRefresh: true,
      });
    }

    tokenStorage.clear();
    throw new ApiError("Your session has expired. Please log in again.", 401);
  }

  if (!response.ok) {
    let errorData: unknown;

    try {
      errorData = await response.json();
    } catch {
      errorData = undefined;
    }

    throw new ApiError(
      getErrorMessage(errorData, response.status),
      response.status,
      errorData,
    );
  }

  // Logout returns HTTP 204 with no response body.
  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}
