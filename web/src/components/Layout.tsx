import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import {
  Briefcase,
  ChevronRight,
  ClipboardList,
  FileText,
  LayoutDashboard,
  LogOut,
  Menu,
  Mic,
  MonitorSmartphone,
  PanelLeftClose,
  PanelLeftOpen,
  X,
} from "lucide-react";
import { useAuth } from "../auth";
import { usePrefs } from "../prefs";
import { rolLegible } from "../format";
import Logo from "./Logo";
import AccesibilidadMenu from "./AccesibilidadMenu";

const principal = [
  { to: "/", texto: "Panel", Icono: LayoutDashboard, end: true },
  { to: "/casos", texto: "Casos", Icono: ClipboardList, end: false },
  { to: "/puestos", texto: "Puestos", Icono: Briefcase, end: false },
];

const proximamente = [
  { Icono: Mic, texto: "Entrevistas" },
  { Icono: MonitorSmartphone, texto: "Estaciones" },
  { Icono: FileText, texto: "Informes" },
];

function migas(ruta: string): { texto: string; to?: string }[] {
  if (ruta.startsWith("/casos/") && ruta.endsWith("/ficha")) {
    const base = ruta.replace(/\/ficha$/, "");
    return [{ texto: "Casos", to: "/casos" }, { texto: "Caso", to: base }, { texto: "Ficha funcional (CIF)" }];
  }
  if (ruta.startsWith("/casos/")) return [{ texto: "Casos", to: "/casos" }, { texto: "Detalle del caso" }];
  if (ruta === "/casos") return [{ texto: "Casos" }];
  if (ruta === "/puestos") return [{ texto: "Puestos" }];
  return [{ texto: "Panel" }];
}

export default function Layout() {
  const { usuario, logout } = useAuth();
  const { colapsado, setColapsado } = usePrefs();
  const [movil, setMovil] = useState(false);
  const { pathname } = useLocation();
  const ruta = migas(pathname);

  // Cierra el menú móvil al navegar y con Escape
  useEffect(() => setMovil(false), [pathname]);
  useEffect(() => {
    if (!movil) return;
    const tecla = (e: KeyboardEvent) => e.key === "Escape" && setMovil(false);
    document.addEventListener("keydown", tecla);
    return () => document.removeEventListener("keydown", tecla);
  }, [movil]);

  const compacto = colapsado && !movil;

  return (
    <div className="app" data-colapsado={compacto} data-movil={movil}>
      <a href="#contenido" className="saltar">
        Saltar al contenido
      </a>

      <aside className="lateral" id="menu-lateral" aria-label="Barra lateral">
        <div className="lateral-marca">
          <Link to="/" aria-label="INCLULAB-AI, ir al panel">
            <Logo compacto={compacto} />
          </Link>
          <button
            type="button"
            className="icono icono-lateral solo-escritorio"
            onClick={() => setColapsado(!colapsado)}
            aria-label={colapsado ? "Expandir menú lateral" : "Contraer menú lateral"}
            aria-expanded={!colapsado}
            aria-controls="menu-lateral"
          >
            {colapsado ? <PanelLeftOpen size={18} aria-hidden="true" /> : <PanelLeftClose size={18} aria-hidden="true" />}
          </button>
          <button
            type="button"
            className="icono icono-lateral solo-movil"
            onClick={() => setMovil(false)}
            aria-label="Cerrar menú"
          >
            <X size={18} aria-hidden="true" />
          </button>
        </div>

        <nav aria-label="Principal">
          <p className="nav-titulo">Menú</p>
          {principal.map(({ to, texto, Icono, end }) => (
            <NavLink key={to} to={to} end={end} className="nav-item" title={compacto ? texto : undefined}>
              <Icono size={19} aria-hidden="true" />
              <span className="nav-texto">{texto}</span>
            </NavLink>
          ))}

          <p className="nav-titulo">Próximamente</p>
          {proximamente.map(({ Icono, texto }) => (
            <span key={texto} className="nav-item nav-off" aria-disabled="true" title={compacto ? texto : undefined}>
              <Icono size={19} aria-hidden="true" />
              <span className="nav-texto">{texto}</span>
              <span className="nav-pronto nav-texto">Pronto</span>
            </span>
          ))}
        </nav>

        <div className="lateral-pie">
          <div className="usuario" title={compacto ? usuario?.email : undefined}>
            <span className="avatar" aria-hidden="true">
              {usuario?.email.charAt(0).toUpperCase()}
            </span>
            <div className="nav-texto">
              <div className="usuario-email">{usuario?.email}</div>
              <div className="usuario-rol">{usuario ? rolLegible(usuario.rol) : ""}</div>
            </div>
          </div>
          <button
            className="btn btn-fantasma btn-block btn-salir"
            onClick={logout}
            title={compacto ? "Cerrar sesión" : undefined}
          >
            <LogOut size={16} aria-hidden="true" />
            <span className="nav-texto">Cerrar sesión</span>
            {compacto && <span className="solo-lector">Cerrar sesión</span>}
          </button>
        </div>
      </aside>

      {movil && <div className="velo" onClick={() => setMovil(false)} aria-hidden="true" />}

      <div className="columna">
        <header className="barra">
          <button
            type="button"
            className="icono solo-movil"
            onClick={() => setMovil(true)}
            aria-label="Abrir menú"
            aria-expanded={movil}
            aria-controls="menu-lateral"
          >
            <Menu size={22} aria-hidden="true" />
          </button>

          <nav aria-label="Ruta de navegación" className="migas">
            <ol>
              {ruta.map((m, i) => (
                <li key={m.texto}>
                  {i > 0 && <ChevronRight size={14} aria-hidden="true" />}
                  {m.to && i < ruta.length - 1 ? (
                    <Link to={m.to}>{m.texto}</Link>
                  ) : (
                    <span aria-current="page">{m.texto}</span>
                  )}
                </li>
              ))}
            </ol>
          </nav>

          <div className="barra-acciones">
            <AccesibilidadMenu />
          </div>
        </header>

        <main id="contenido" className="contenido" tabIndex={-1}>
          <Outlet />
        </main>
      </div>
    </div>
  );
}
