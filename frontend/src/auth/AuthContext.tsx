/* eslint-disable react-refresh/only-export-components */

import {
  createContext,
  useContext,
  useEffect,
  useState,
} from "react";

import type { ReactNode } from "react";

import api, { TOKEN_KEY } from "../api/client";

import type {
  User,
  LoginRequest,
  LoginResponse,
} from "../types/auth";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  isAuthenticated: boolean;
  login: (credentials: LoginRequest) => Promise<User>;
  logout: () => void;
}

const AuthContext =
  createContext<AuthContextValue | undefined>(
    undefined
  );

export function AuthProvider({
  children,
}: {
  children: ReactNode;
}) {
  const [user, setUser] = useState<User | null>(null);

  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;

    async function restoreSession() {
      const token = sessionStorage.getItem(TOKEN_KEY);

      if (!token) {
        if (active) setLoading(false);
        return;
      }

      try {
        const response = await api.get<User>("/auth/me");

        if (active) {
          setUser(response.data);
        }
      } catch {
        if (active) {
          sessionStorage.removeItem(TOKEN_KEY);
          setUser(null);
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    function handleUnauthorized() {
      setUser(null);
      setLoading(false);
    }

    window.addEventListener(
      "erp:unauthorized",
      handleUnauthorized
    );

    void restoreSession();

    return () => {
      active = false;

      window.removeEventListener(
        "erp:unauthorized",
        handleUnauthorized
      );
    };
  }, []);

  async function login(credentials: LoginRequest) {
    const response = await api.post<LoginResponse>(
      "/auth/login",
      credentials
    );

    const data = response.data;

    sessionStorage.setItem(
      TOKEN_KEY,
      data.access_token
    );

    setUser(data.user);

    return data.user;
  }

  function logout() {
    sessionStorage.removeItem(TOKEN_KEY);
    setUser(null);
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        isAuthenticated: user !== null,
        login,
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
    throw new Error(
      "useAuth must be used within AuthProvider."
    );
  }

  return context;
}