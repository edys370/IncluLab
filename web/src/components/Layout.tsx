import { NavLink, Outlet } from "react-router-dom";
import { Briefcase, ClipboardList, LayoutDashboard, LogOut, Mic, MonitorSmartphone, FileText } from "lucide-react";
import { useAuth } from "../auth";
import { rolLegible } from "../format";
import Logo from "./Logo";

const proximamente = [
  { icono: Mic, texto: "Entrevistas" },
  { icono: MonitorSmartphone, texto: "Estaciones" },
  { icono: FileText, texto: "Informes" },
];

export default function Layout() {
  const { usuario, logout } = useAuth();

  return (
    <div className="app">
      <a href="#contenido" className="saltar">
        Saltar al contenido
      </a>

      <aside className="lateral">
        <div className="lateral-marca">
          <Logo />
        </div>
        <nav aria-label="Principal">
          <NavLink to="/" end className="nav-item">
            <LayoutDashboard size={18} aria-hidden="true" /> Panel
          </NavLink>
          <NavLink to="/casos" className="nav-item">
            <ClipboardList size={18} aria-hidden="true" /> Casos
          </NavLink>
          <NavLink to="/puestos" className="nav-item">
            <Briefcase size={18} aria-hidden="true" /> Puestos
          </NavLink>

          <p className="nav-titulo">Próximamente</p>
          {proximamente.map(({ icono: Icono, texto }) => (
            <span key={texto} className="nav-item nav-off" aria-disabled="true">
              <Icono size={18} aria-hidden="true" /> {texto}
            </span>
          ))}
        </nav>
        <div className="lateral-pie">
          <div className="usuario">
            <span className="avatar" aria-hidden="true">
              {usuario?.email.charAt(0).toUpperCase()}
            </span>
            <div>
              <div className="usuario-email">{usuario?.email}</div>
              <div className="usuario-rol">{usuario ? rolLegible(usuario.rol) : ""}</div>
            </div>
          </div>
          <button className="btn btn-fantasma btn-block" onClick={logout}>
            <LogOut size={16} aria-hidden="true" /> Cerrar sesión
          </button>
        </div>
      </aside>

      <main id="contenido" className="contenido" tabIndex={-1}>
        <Outlet />
      </main>
    </div>
  );
}
