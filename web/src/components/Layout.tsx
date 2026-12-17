import { useEffect, useRef, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import {
  BarChart3,
  Briefcase,
  ChevronRight,
  ClipboardList,
  LayoutDashboard,
  Library,
  Lightbulb,
  LifeBuoy,
  LogOut,
  Menu,
  MonitorSmartphone,
  PanelLeftClose,
  PanelLeftOpen,
  Search,
  ScrollText,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "../auth";
import { usePrefs } from "../prefs";
import { rolLegible } from "../format";
import Logo from "./Logo";
import AccesibilidadMenu from "./AccesibilidadMenu";
import Paleta from "./Paleta";
import Campana from "./Campana";
import SesionInactiva from "./SesionInactiva";

const principal = [
  { to: "/", texto: "Panel", Icono: LayoutDashboard, end: true },
  { to: "/casos", texto: "Casos", Icono: ClipboardList, end: false },
  { to: "/puestos", texto: "Puestos", Icono: Briefcase, end: false },
  { to: "/estaciones", texto: "Estaciones", Icono: MonitorSmartphone, end: false },
  { to: "/ajustes", texto: "Ajustes razonables", Icono: Lightbulb, end: false },
  { to: "/ayuda", texto: "Centro de ayuda", Icono: LifeBuoy, end: false },
];

const administracion = [
  { to: "/contenido", texto: "Consola de contenido", Icono: Library, roles: ["coordinador", "admin"] },
  { to: "/estadisticas", texto: "Estadísticas", Icono: BarChart3, roles: ["coordinador", "admin"] },
  { to: "/usuarios", texto: "Usuarios", Icono: Users, roles: ["admin"] },
  { to: "/auditoria", texto: "Auditoría", Icono: ScrollText, roles: ["admin"] },
];


const SUBPAGINAS: Record<string, string> = {
  ficha: "Ficha funcional (CIF)",
  entrevista: "Entrevista",
  perfil: "Perfil",
  compatibilidad: "Compatibilidad",
  informe: "Informe",
};

function migas(ruta: string): { texto: string; to?: string }[] {
  const m = ruta.match(/^(\/casos\/[^/]+)\/([a-z]+)$/);
  if (m && SUBPAGINAS[m[2]]) {
    return [{ texto: "Casos", to: "/casos" }, { texto: "Caso", to: m[1] }, { texto: SUBPAGINAS[m[2]] }];
  }
  if (ruta.startsWith("/casos/")) return [{ texto: "Casos", to: "/casos" }, { texto: "Detalle del caso" }];
  if (ruta === "/casos") return [{ texto: "Casos" }];
  if (ruta === "/puestos") return [{ texto: "Puestos" }];
  if (ruta === "/estaciones") return [{ texto: "Estaciones" }];
  if (ruta === "/ayuda") return [{ texto: "Centro de ayuda" }];
  if (ruta === "/contenido") return [{ texto: "Consola de contenido" }];
  if (ruta === "/ajustes") return [{ texto: "Ajustes razonables" }];
  if (ruta === "/estadisticas") return [{ texto: "Estadísticas" }];
  if (ruta === "/usuarios") return [{ texto: "Usuarios" }];
  if (ruta === "/auditoria") return [{ texto: "Auditoría" }];
  return [{ texto: "Panel" }];
}

export default function Layout() {
  const { usuario, logout } = useAuth();
  const { colapsado, setColapsado } = usePrefs();
  const [movil, setMovil] = useState(false);
  const [buscando, setBuscando] = useState(false);
  const { pathname } = useLocation();
  const ruta = migas(pathname);

  // Título de la pestaña y foco al cambiar de pantalla (accesibilidad)
  const primera = useRef(true);
  useEffect(() => {
    document.title = `${ruta[ruta.length - 1].texto} · INCLULAB-AI`;
    if (primera.current) {
      primera.current = false;
      return;
    }
    window.scrollTo(0, 0);
    document.getElementById("contenido")?.focus({ preventScroll: true });
  }, [pathname]); // eslint-disable-line react-hooks/exhaustive-deps

  // Atajo Ctrl/Cmd + K para la búsqueda rápida
  useEffect(() => {
    const tecla = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setBuscando((b) => !b);
      }
    };
    document.addEventListener("keydown", tecla);
    return () => document.removeEventListener("keydown", tecla);
  }, []);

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

          {administracion.some((a) => usuario && a.roles.includes(usuario.rol)) && (
            <>
              <p className="nav-titulo">Administración</p>
              {administracion
                .filter((a) => usuario && a.roles.includes(usuario.rol))
                .map(({ to, texto, Icono }) => (
                  <NavLink key={to} to={to} className="nav-item" title={compacto ? texto : undefined}>
                    <Icono size={19} aria-hidden="true" />
                    <span className="nav-texto">{texto}</span>
                  </NavLink>
                ))}
            </>
          )}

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
            <button type="button" className="btn-buscar" onClick={() => setBuscando(true)} aria-label="Búsqueda rápida (Ctrl K)">
              <Search size={16} aria-hidden="true" />
              <span>Buscar...</span>
              <kbd>Ctrl K</kbd>
            </button>
            <Campana />
            <AccesibilidadMenu />
          </div>
        </header>

        <main id="contenido" className="contenido" tabIndex={-1}>
          <Outlet />
        </main>
        <footer className="pie-pagina">
          <span>INCLULAB-AI · Inclusión laboral con apoyo de IA</span>
          <span>La IA propone; el especialista decide.</span>
        </footer>
      </div>
      <SesionInactiva />
      {buscando && <Paleta onClose={() => setBuscando(false)} />}
    </div>
  );
}
