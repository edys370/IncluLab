import { AlertCircle, Inbox, Loader2 } from "lucide-react";
import type { ReactNode } from "react";

export function Cargando({ texto = "Cargando..." }: { texto?: string }) {
  return (
    <div className="estado" role="status">
      <Loader2 className="girar" size={22} aria-hidden="true" /> {texto}
    </div>
  );
}

export function ErrorMsg({ mensaje, onReintentar }: { mensaje: string; onReintentar?: () => void }) {
  return (
    <div className="alerta alerta-error" role="alert">
      <AlertCircle size={18} aria-hidden="true" />
      <span>{mensaje}</span>
      {onReintentar && (
        <button className="btn btn-pequeno btn-fantasma" onClick={onReintentar}>
          Reintentar
        </button>
      )}
    </div>
  );
}

export function Vacio({ titulo, texto, accion }: { titulo: string; texto?: string; accion?: ReactNode }) {
  return (
    <div className="vacio">
      <Inbox size={36} aria-hidden="true" />
      <h3>{titulo}</h3>
      {texto && <p>{texto}</p>}
      {accion}
    </div>
  );
}
