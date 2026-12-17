import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";
import { CheckCircle2, Info, X, XCircle } from "lucide-react";

type Tipo = "ok" | "error" | "info";
type Aviso = { id: number; tipo: Tipo; texto: string };
type Ctx = { avisar: (tipo: Tipo, texto: string) => void };

const ToastCtx = createContext<Ctx>({ avisar: () => undefined });
export const useToast = () => useContext(ToastCtx);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [avisos, setAvisos] = useState<Aviso[]>([]);

  const quitar = useCallback((id: number) => setAvisos((a) => a.filter((x) => x.id !== id)), []);
  const avisar = useCallback(
    (tipo: Tipo, texto: string) => {
      const id = Date.now() + Math.random();
      setAvisos((a) => [...a.slice(-3), { id, tipo, texto }]);
      window.setTimeout(() => quitar(id), tipo === "error" ? 7000 : 4500);
    },
    [quitar]
  );
  const valor = useMemo(() => ({ avisar }), [avisar]);

  return (
    <ToastCtx.Provider value={valor}>
      {children}
      <div className="toasts" role="region" aria-label="Avisos" aria-live="polite">
        {avisos.map((a) => (
          <div key={a.id} className={`toast toast-${a.tipo}`} role={a.tipo === "error" ? "alert" : "status"}>
            {a.tipo === "ok" ? <CheckCircle2 size={18} aria-hidden="true" /> : a.tipo === "error" ? <XCircle size={18} aria-hidden="true" /> : <Info size={18} aria-hidden="true" />}
            <span>{a.texto}</span>
            <button type="button" onClick={() => quitar(a.id)} aria-label="Cerrar aviso">
              <X size={16} aria-hidden="true" />
            </button>
          </div>
        ))}
      </div>
    </ToastCtx.Provider>
  );
}
