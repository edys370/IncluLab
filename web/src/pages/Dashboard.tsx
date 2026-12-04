import { useCallback, useEffect, useState, type CSSProperties } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Briefcase, CheckCircle2, ClipboardList, Hourglass, MonitorSmartphone, Plus, UserCheck } from "lucide-react";
import { api } from "../api";
import { useAuth } from "../auth";
import { hace, rolLegible } from "../format";
import { FLUJO, REVOCADO, type Caso } from "../types";
import Badge from "../components/Badge";
import { Cargando, ErrorMsg, Vacio } from "../components/Estado";

const ACCION: Record<string, { texto: string; ruta: (id: string) => string }> = {
  Registrado: { texto: "Registrar consentimiento", ruta: (id) => `/casos/${id}` },
  "Con consentimiento": { texto: "Completar la ficha funcional", ruta: (id) => `/casos/${id}/ficha` },
  "En evaluación": { texto: "Realizar la entrevista", ruta: (id) => `/casos/${id}/entrevista` },
  "Perfil aprobado": { texto: "Calcular compatibilidad", ruta: (id) => `/casos/${id}/compatibilidad` },
  "Informe aprobado": { texto: "Preparar la entrega", ruta: (id) => `/casos/${id}/informe` },
};

function saludo(): string {
  const h = new Date().getHours();
  return h < 12 ? "Buenos días" : h < 19 ? "Buenas tardes" : "Buenas noches";
}

function nombreVisible(email: string): string {
  const base = email.split("@")[0].replace(/[._-]+/g, " ");
  return base.charAt(0).toUpperCase() + base.slice(1);
}

export default function Dashboard() {
  const { usuario } = useAuth();
  const [casos, setCasos] = useState<Caso[] | null>(null);
  const [error, setError] = useState("");

  const cargar = useCallback(async () => {
    setError("");
    try {
      const d = await api<{ items: Caso[]; total: number }>("/casos?size=100");
      setCasos(d.items);
    } catch (e) {
      setError(e instanceof Error ? e.message : "No se pudo cargar el panel");
    }
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  if (error) return <ErrorMsg mensaje={error} onReintentar={cargar} />;
  if (!casos) return <Cargando texto="Preparando tu panel..." />;

  const por = (e: string) => casos.filter((c) => c.estado === e).length;
  const activos = casos.filter((c) => c.estado !== REVOCADO);
  const enProceso = por("Con consentimiento") + por("En evaluación");
  const aprobados = por("Perfil aprobado") + por("Informe aprobado");
  const entregados = por("Entrega");
  const pct = activos.length ? Math.round((entregados / activos.length) * 100) : 0;
  const max = Math.max(1, ...[...FLUJO, REVOCADO].map(por));
  const ordenados = [...casos].sort((a, b) => +new Date(b.actualizado_en) - +new Date(a.actualizado_en));
  const atencion = ordenados.filter((c) => ACCION[c.estado]).slice(0, 5);
  const recientes = ordenados.slice(0, 5);

  const kpis = [
    { icono: ClipboardList, valor: casos.length, texto: "Casos registrados", clase: "k-azul" },
    { icono: Hourglass, valor: enProceso, texto: "En evaluación", clase: "k-ambar" },
    { icono: UserCheck, valor: aprobados, texto: "Con perfil o informe aprobado", clase: "k-teal" },
    { icono: CheckCircle2, valor: entregados, texto: "Evaluaciones entregadas", clase: "k-verde" },
  ];

  return (
    <>
      <section className="hero-panel" aria-label="Bienvenida">
        <div>
          <p className="hero-rol">{usuario ? rolLegible(usuario.rol) : ""}</p>
          <h1>
            {saludo()}, {usuario ? nombreVisible(usuario.email) : ""}
          </h1>
          <p>
            {atencion.length > 0
              ? `Tienes ${atencion.length} ${atencion.length === 1 ? "caso" : "casos"} esperando tu siguiente paso.`
              : "Todo al día. Crea un caso para iniciar una nueva evaluación."}
          </p>
        </div>
        <div className="hero-acciones">
          <Link to="/casos" className="btn btn-hero">
            <Plus size={16} aria-hidden="true" /> Nuevo caso
          </Link>
          <Link to="/puestos" className="btn btn-hero-sec">
            <Briefcase size={16} aria-hidden="true" /> Ver puestos
          </Link>
          <Link to="/estaciones" className="btn btn-hero-sec">
            <MonitorSmartphone size={16} aria-hidden="true" /> Estaciones
          </Link>
        </div>
      </section>

      <section className="kpis" aria-label="Indicadores">
        {kpis.map(({ icono: Icono, valor, texto, clase }) => (
          <div key={texto} className={`kpi ${clase}`}>
            <span className="kpi-icono" aria-hidden="true">
              <Icono size={20} />
            </span>
            <div>
              <div className="kpi-valor">{valor}</div>
              <div className="kpi-texto">{texto}</div>
            </div>
          </div>
        ))}
      </section>

      <div className="rejilla-2">
        <section className="tarjeta">
          <h2>Requieren tu atención</h2>
          {atencion.length === 0 ? (
            <Vacio titulo="Nada pendiente" texto="Cuando un caso necesite tu acción aparecerá aquí." />
          ) : (
            <ul className="lista">
              {atencion.map((c) => (
                <li key={c.id}>
                  <Link to={ACCION[c.estado].ruta(c.id)} className="fila-atencion">
                    <span>
                      <strong>{c.codigo_seudonimo}</strong>
                      <span className="suave">{ACCION[c.estado].texto}</span>
                    </span>
                    <Badge estado={c.estado} />
                    <ArrowRight size={16} aria-hidden="true" />
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="tarjeta">
          <h2>Avance de las evaluaciones</h2>
          {casos.length === 0 ? (
            <Vacio titulo="Aún no hay casos" texto="Crea el primer caso desde la sección Casos." />
          ) : (
            <div className="avance">
              <div
                className="donut"
                style={{ "--pct": `${pct}%` } as CSSProperties}
                role="img"
                aria-label={`${pct} % de las evaluaciones entregadas`}
              >
                <span>{pct}%</span>
                <small>entregado</small>
              </div>
              <ul className="barras">
                {[...FLUJO, REVOCADO].map((e) => (
                  <li key={e}>
                    <span className="barra-etiqueta">{e}</span>
                    <span className="barra-pista" aria-hidden="true">
                      <span className="barra-relleno" style={{ width: `${(por(e) / max) * 100}%` }} />
                    </span>
                    <span className="barra-valor">{por(e)}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </section>
      </div>

      <section className="tarjeta">
        <h2>Actividad reciente</h2>
        {recientes.length === 0 ? (
          <Vacio titulo="Sin actividad todavía" />
        ) : (
          <ul className="lista">
            {recientes.map((c) => (
              <li key={c.id}>
                <Link to={`/casos/${c.id}`} className="fila-link">
                  <strong>{c.codigo_seudonimo}</strong>
                  <Badge estado={c.estado} />
                  <span className="suave">{hace(c.actualizado_en)}</span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>
    </>
  );
}
