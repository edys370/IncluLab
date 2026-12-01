import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { api, setUnauthorizedHandler } from "./api";
import type { Usuario } from "./types";

type AuthCtx = {
  usuario: Usuario | null;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
};

const Ctx = createContext<AuthCtx | null>(null);

function leerUsuario(): Usuario | null {
  try {
    const raw = sessionStorage.getItem("usuario");
    return raw ? (JSON.parse(raw) as Usuario) : null;
  } catch {
    return null;
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<Usuario | null>(leerUsuario);

  const limpiar = useCallback(() => {
    sessionStorage.removeItem("token");
    sessionStorage.removeItem("usuario");
    setUsuario(null);
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(limpiar);
  }, [limpiar]);

  const login = useCallback(async (email: string, password: string) => {
    const data = await api<{ access_token: string; usuario: Usuario }>("/auth/login", {
      method: "POST",
      body: { email, password },
    });
    sessionStorage.setItem("token", data.access_token);
    sessionStorage.setItem("usuario", JSON.stringify(data.usuario));
    setUsuario(data.usuario);
  }, []);

  const logout = useCallback(async () => {
    try {
      await api("/auth/logout", { method: "POST" });
    } catch {
      /* si falla igual cerramos la sesión local */
    }
    limpiar();
  }, [limpiar]);

  const valor = useMemo(() => ({ usuario, login, logout }), [usuario, login, logout]);
  return <Ctx.Provider value={valor}>{children}</Ctx.Provider>;
}

export function useAuth() {
  const c = useContext(Ctx);
  if (!c) throw new Error("useAuth fuera de AuthProvider");
  return c;
}
