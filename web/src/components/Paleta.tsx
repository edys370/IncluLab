import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Briefcase, ClipboardList, CornerDownLeft, LayoutDashboard, Lightbulb, MonitorSmartphone, Search, ScrollText, Users, BarChart3 } from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { api } from "../api";
import { useAuth } from "../auth";
import type { Caso, Puesto } from "../types";

type Item = { grupo: string; texto: string; detalle?: string; to: string; Icono: LucideIcon };

const PAGINAS: (Item & { roles?: string[] })[] = [
  { grupo: "Ir a", texto: "Panel", to: "/", Icono: LayoutDashboard },
  { grupo: "Ir a", texto: "Casos", to: "/casos", Icono: ClipboardList },
  { grupo: "Ir a", texto: "Puestos", to: "/puestos", Icono: Briefcase },
  { grupo: "Ir a", texto: "Estaciones", to: "/estaciones", Icono: MonitorSmartphone },
  { grupo: "Ir a", texto: "Ajustes razonables", to: "/ajustes", Icono: Lightbulb },
  { grupo: "Ir a", texto: "Estadísticas", to: "/estadisticas", Icono: BarChart3, roles: ["coordinador", "admin"] },
  { grupo: "Ir a", texto: "Usuarios", to: "/usuarios", Icono: Users, roles: ["admin"] },
  { grupo: "Ir a", texto: "Auditoría", to: "/auditoria", Icono: ScrollText, roles: ["admin"] },
];

export default function Paleta({ onClose }: { onClose: () => void }) {
  const navegar = useNavigate();
  const { usuario } = useAuth();
  const [q, setQ] = useState("");
  const [sel, setSel] = useState(0);
  const [casos, setCasos] = useState<Caso[]>([]);
  const [puestos, setPuestos] = useState<Puesto[]>([]);
  const entrada = useRef<HTMLInputElement>(null);

  useEffect(() => {
    entrada.current?.focus();
    api<{ items: Caso[] }>("/casos?size=100").then((d) => setCasos(d.items)).catch(() => undefined);
    api<Puesto[]>("/puestos").then(setPuestos).catch(() => undefined);
  }, []);

  const items = useMemo(() => {
    const t = q.trim().toLowerCase();
    const paginas = PAGINAS.filter((p) => !p.roles || (usuario && p.roles.includes(usuario.rol)));
    const lc: Item[] = casos.map((c) => ({
      grupo: "Casos", texto: c.codigo_seudonimo, detalle: c.estado, to: `/casos/${c.id}`, Icono: ClipboardList,
    }));
    const lp: Item[] = puestos.map((p) => ({
      grupo: "Puestos", texto: p.nombre, detalle: p.codigo, to: "/puestos", Icono: Briefcase,
    }));
    const todos = [...paginas, ...lc, ...lp];
    const f = t ? todos.filter((i) => `${i.texto} ${i.detalle ?? ""}`.toLowerCase().includes(t)) : paginas;
    return f.slice(0, 12);
  }, [q, casos, puestos, usuario]);

  useEffect(() => setSel(0), [q]);

  function ir(i: Item) {
    onClose();
    navegar(i.to);
  }

  function teclas(e: React.KeyboardEvent) {
    if (e.key === "Escape") onClose();
    else if (e.key === "ArrowDown") { e.preventDefault(); setSel((s) => Math.min(items.length - 1, s + 1)); }
    else if (e.key === "ArrowUp") { e.preventDefault(); setSel((s) => Math.max(0, s - 1)); }
    else if (e.key === "Enter" && items[sel]) ir(items[sel]);
  }

  let grupoActual = "";
  return (
    <div className="paleta-fondo" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="paleta" role="dialog" aria-modal="true" aria-label="Búsqueda rápida" onKeyDown={teclas}>
        <div className="paleta-entrada">
          <Search size={18} aria-hidden="true" />
          <label htmlFor="paleta-q" className="solo-lector">Buscar casos, puestos o pantallas</label>
          <input id="paleta-q" ref={entrada} type="text" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Buscar casos, puestos o pantallas..." autoComplete="off" role="combobox" aria-expanded="true" aria-controls="paleta-lista" />
        </div>
        <ul className="paleta-lista" id="paleta-lista" role="listbox">
          {items.length === 0 && <li className="col-vacia">Sin resultados para “{q}”.</li>}
          {items.map((i, idx) => {
            const cab = i.grupo !== grupoActual;
            grupoActual = i.grupo;
            return (
              <li key={`${i.to}-${i.texto}-${idx}`} role="presentation">
                {cab && <div className="paleta-grupo">{i.grupo}</div>}
                <button type="button" role="option" aria-selected={idx === sel} className="paleta-item" onMouseEnter={() => setSel(idx)} onClick={() => ir(i)}>
                  <i.Icono size={17} aria-hidden="true" />
                  <span>{i.texto}</span>
                  {i.detalle && <small>{i.detalle}</small>}
                </button>
              </li>
            );
          })}
        </ul>
        <div className="paleta-pie">
          <span><kbd>↑</kbd> <kbd>↓</kbd> navegar</span>
          <span><kbd><CornerDownLeft size={10} aria-hidden="true" /></kbd> abrir</span>
          <span><kbd>Esc</kbd> cerrar</span>
        </div>
      </div>
    </div>
  );
}
