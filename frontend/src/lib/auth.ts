import { apiRequest, tokenStorage, type StoredTokens } from "@/lib/api";
import type { LoginRequest, RegisterRequest, User } from "@/types/api";

export async function registerUser(data: RegisterRequest): Promise<User> {
  return apiRequest<User>("/auth/register", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function loginUser(data: LoginRequest): Promise<StoredTokens> {
  const tokens = await apiRequest<StoredTokens>("/auth/login", {
    method: "POST",
    body: JSON.stringify(data),
  });

  tokenStorage.setTokens(tokens);
  tokenStorage.setUserEmail(data.email);

  return tokens;
}

export async function logoutUser(): Promise<void> {
  const accessToken = tokenStorage.getAccessToken();
  const refreshToken = tokenStorage.getRefreshToken();

  if (!accessToken || !refreshToken) {
    tokenStorage.clear();
    return;
  }

  try {
    await apiRequest<void>("/auth/logout", {
      method: "POST",
      accessToken,
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
  } finally {
    // Clear local tokens even if the server request fails.
    tokenStorage.clear();
  }
}
