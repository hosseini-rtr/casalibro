import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { tokens } from "../api/client";
import { authApi, usersApi } from "../api/services";
import type { TokenPair, User } from "../types";

interface RegisterInput {
  username: string;
  email: string;
  password: string;
  first_name: string;
  last_name: string;
  phone_number?: string;
  birthday?: string;
}

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  login: (username: string, password: string) => Promise<void>;
  register: (data: RegisterInput) => Promise<void>;
  loginWithGoogle: () => Promise<void>;
  completeGoogleCallback: (pair: TokenPair) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshUser = useCallback(async () => {
    const me = await usersApi.me();
    setUser(me);
  }, []);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      if (!tokens.access && !tokens.refresh) {
        setLoading(false);
        return;
      }
      try {
        const me = await usersApi.me();
        if (!cancelled) setUser(me);
      } catch {
        if (!cancelled) setUser(null);
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const afterAuth = useCallback(
    async (pair: TokenPair) => {
      tokens.save(pair);
      await refreshUser();
    },
    [refreshUser],
  );

  const login = useCallback(
    async (username: string, password: string) => {
      const pair = await authApi.login(username, password);
      await afterAuth(pair);
    },
    [afterAuth],
  );

  const register = useCallback(
    async (data: RegisterInput) => {
      const pair = await authApi.register(data);
      await afterAuth(pair);
    },
    [afterAuth],
  );

  const loginWithGoogle = useCallback(async () => {
    const { authorization_url } = await authApi.googleAuthorizationUrl();
    window.location.href = authorization_url;
  }, []);

  const completeGoogleCallback = useCallback(
    async (pair: TokenPair) => {
      await afterAuth(pair);
    },
    [afterAuth],
  );

  const logout = useCallback(async () => {
    try {
      await authApi.logout();
    } catch {
      // Local cleanup below is enough if the server call fails.
    }
    tokens.clear();
    setUser(null);
  }, []);

  const value = useMemo(
    () => ({
      user,
      loading,
      login,
      register,
      loginWithGoogle,
      completeGoogleCallback,
      logout,
      refreshUser,
    }),
    [user, loading, login, register, loginWithGoogle, completeGoogleCallback, logout, refreshUser],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside AuthProvider");
  return context;
}
