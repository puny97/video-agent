"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";

import { ApiError, tokenStorage } from "@/lib/api";
import { loginUser, logoutUser, registerUser } from "@/lib/auth";
import type { LoginRequest, RegisterRequest } from "@/types/api";

interface AuthContextValue {
  isAuthenticated: boolean;
  isLoading: boolean;
  email: string | null;
  login: (data: LoginRequest) => Promise<void>;
  register: (data: RegisterRequest) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [email, setEmail] = useState<string | null>(null);

  useEffect(() => {
    const accessToken = tokenStorage.getAccessToken();
    const refreshToken = tokenStorage.getRefreshToken();

    if (accessToken && refreshToken) {
      setIsAuthenticated(true);
      setEmail(tokenStorage.getUserEmail());
    } else {
      tokenStorage.clear();
    }

    setIsLoading(false);
  }, []);

  const login = useCallback(async (data: LoginRequest) => {
    await loginUser(data);
    setEmail(data.email);
    setIsAuthenticated(true);
  }, []);

  const register = useCallback(async (data: RegisterRequest) => {
    await registerUser(data);
    // Registration creates the account; login obtains its tokens.
    await loginUser({ email: data.email, password: data.password });
    setEmail(data.email);
    setIsAuthenticated(true);
  }, []);

  const logout = useCallback(async () => {
    try {
      await logoutUser();
    } catch (error) {
      // Local credentials are cleared by logoutUser even on API failure.
      if (!(error instanceof ApiError)) {
        console.error("Logout request failed", error);
      }
    } finally {
      setIsAuthenticated(false);
      setEmail(null);
    }
  }, []);

  return (
    <AuthContext.Provider
      value={{
        isAuthenticated,
        isLoading,
        email,
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);

  if (!context) {
    throw new Error("useAuth must be used inside AuthProvider");
  }

  return context;
}
