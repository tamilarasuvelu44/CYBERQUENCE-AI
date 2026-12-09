"use client";

import { createContext, useContext, useEffect, useState, ReactNode } from "react";
import { api, TokenResponse, User } from "./api";

interface AuthCtx {
  user: User | null;
  loading: boolean;
  updateUser: (user: User) => void;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, full_name: string, password: string, accept_terms: boolean) => Promise<void>;
  logout: () => void;
}

const Ctx = createContext<AuthCtx>(null!);
export const useAuth = () => useContext(Ctx);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api<User>("/auth/me")   // the session cookie (if any) is sent automatically
      .then(setUser)
      .catch(() => setUser(null))
      .finally(() => setLoading(false));
  }, []);

  const finish = (r: TokenResponse) => setUser(r.user);

  const value: AuthCtx = {
    user,
    loading,
    updateUser: (nextUser) => setUser(nextUser),
    login: async (email, password) =>
      finish(await api<TokenResponse>("/auth/login", { method: "POST", body: JSON.stringify({ email, password }) })),
    register: async (email, full_name, password, accept_terms) =>
      finish(
        await api<TokenResponse>("/auth/register", {
          method: "POST",
          body: JSON.stringify({ email, full_name, password, accept_terms }),
        })
      ),
    logout: () => {
      api("/auth/logout", { method: "POST" }).catch(() => undefined);
      setUser(null);
    },
  };
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}
