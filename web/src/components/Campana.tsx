import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { Bell, CheckCheck } from "lucide-react";
import { api } from "../api";
import { hace } from "../format";
import { useToast } from "./Toast";

type Alerta = {
  alerta_id: string;
  entrevista_id: string;
  caso_id: string;
  mensaje: string;
  creado_en: string;
  atendida: boolean;
};

export default function Campana() {
  const { avisar } = useToast();
  const [alertas, setAlertas] = useState<Alerta[]>([]);
  const [abierto, setAbierto] = useState(false);
  const previas = useRef(0);
  const caja = useRef<HTMLDivElement>(null);

  const cargar = useCallback(async () => {
    try {
      const a = await api<Alerta[]>("/entrevistas/ayudas-pendientes");
      const pendientes = a.filter((x) => !x.atendida);
      if (pendientes.length > previas.current) {
        avisar("info", "Una persona está pidiendo ayuda durante su entrevista.");
      }
      previas.current = pendientes.length;
      setAlertas(pendientes);
    } catch {
      /* si falla, se reintenta en el siguiente ciclo */
    }
  }, [avisar]);

  useEffect(() => {
    cargar();
    const t = window.setInterval(() => {
      if (!document.hidden) cargar();
    }, 8000);
    return () => window.clearInterval(t);
  }, [cargar]);

  useEffect(() => {
    if (!abierto) return;
    const fuera = (e: MouseEvent) => caja.current && !caja.current.contains(e.target as Node) && setAbierto(false);
    const esc = (e: KeyboardEvent) => e.key === "Escape" && setAbierto(false);
    document.addEventListener("mousedown", fuera);
    document.addEventListener("keydown", esc);
    return () => {
      document.removeEventListener("mousedown", fuera);
      document.removeEventListener("keydown", esc);
    };
  }, [abierto]);

  async function atender(id: string) {
    try {
      await api(`/entrevistas/ayudas/${id}/atender`, { method: "POST" });
      avisar("ok", "Solicitud marcada como atendida.");
      await cargar();
    } catch (e) {
      avisar("error", e instanceof Error ? e.message : "No se pudo marcar como atendida");
    }
  }

  return (
    <div className="campana" ref={caja}>
      <button
        type="button"
        className="icono"
        onClick={() => setAbierto(!abierto)}
        aria-expanded={abierto}
        aria-label={alertas.length ? `Solicitudes de ayuda: ${alertas.length} pendientes` : "Solicitudes de ayuda: ninguna pendiente"}
      >
        <Bell size={20} aria-hidden="true" />
        {alertas.length > 0 && <span className="campana-punto">{alertas.length}</span>}
      </button>
      {abierto && (
        <div className="campana-panel" role="region" aria-label="Solicitudes de ayuda">
          <h2>Solicitudes de ayuda</h2>
          {alertas.length === 0 ? (
            <p className="suave">Nadie está pidiendo ayuda en este momento.</p>
          ) : (
            <ul className="lista">
              {alertas.map((a) => (
                <li key={a.alerta_id} className="campana-item">
                  <div>
                    <strong>{a.mensaje || "Necesita ayuda"}</strong>
                    <div className="suave">{hace(a.creado_en)}</div>
                    <Link to={`/casos/${a.caso_id}`} onClick={() => setAbierto(false)}>
                      Abrir el caso
                    </Link>
                  </div>
                  <button className="btn btn-pequeno btn-fantasma" onClick={() => atender(a.alerta_id)}>
                    <CheckCheck size={14} aria-hidden="true" /> Atendida
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
