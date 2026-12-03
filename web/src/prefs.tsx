import { createContext, useContext, useEffect, useState, type ReactNode } from "react";

export type Tema = "claro" | "oscuro" | "contraste";
export type Texto = "normal" | "grande" | "muygrande";

type Prefs = { tema: Tema; texto: Texto; colapsado: boolean };
type Ctx = Prefs & {
  setTema: (t: Tema) => void;
  setTexto: (t: Texto) => void;
  setColapsado: (c: boolean) => void;
};

const CLAVE = "inclulab-prefs";
const POR_DEFECTO: Prefs = { tema: "claro", texto: "normal", colapsado: false };

function leer(): Prefs {
  try {
    const bruto = localStorage.getItem(CLAVE);
    if (bruto) return { ...POR_DEFECTO, ...JSON.parse(bruto) };
  } catch {
    /* sin almacenamiento: se usan los valores por defecto */
  }
  return POR_DEFECTO;
}

const PrefsContext = createContext<Ctx | null>(null);

export function PrefsProvider({ children }: { children: ReactNode }) {
  const [prefs, setPrefs] = useState<Prefs>(leer);

  useEffect(() => {
    const raiz = document.documentElement;
    raiz.dataset.tema = prefs.tema;
    raiz.dataset.texto = prefs.texto;
    try {
      localStorage.setItem(CLAVE, JSON.stringify(prefs));
    } catch {
      /* ignorar */
    }
  }, [prefs]);

  const valor: Ctx = {
    ...prefs,
    setTema: (tema) => setPrefs((p) => ({ ...p, tema })),
    setTexto: (texto) => setPrefs((p) => ({ ...p, texto })),
    setColapsado: (colapsado) => setPrefs((p) => ({ ...p, colapsado })),
  };
  return <PrefsContext.Provider value={valor}>{children}</PrefsContext.Provider>;
}

export function usePrefs(): Ctx {
  const c = useContext(PrefsContext);
  if (!c) throw new Error("usePrefs debe usarse dentro de PrefsProvider");
  return c;
}
