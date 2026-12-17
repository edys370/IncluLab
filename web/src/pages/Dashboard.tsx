import { useCallback, useEffect, useState, type CSSProperties } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Briefcase, CheckCircle2, ClipboardList, Hourglass, MonitorSmartphone, Plus, UserCheck } from "lucide-react";
import { api } from "../api";
import { useAuth } from "../auth";
import { hace, rolLegible } from "../format";
import { FLUJO, REVOCADO, type Caso } from "../types";
import Badge from "../components/Badge";
import { ErrorMsg, Vacio } from "../components/Estado";

const ACCION: Record<string, { texto: string; ruta: (id: string) => string }> = {
  Registrado: { texto: "Registrar consentimiento", ruta: (id) => `/casos/${id}` },
  "Con consentimiento": { texto: "Completar la ficha funcional", ruta: (id) => `/casos/${id}/ficha` },
  "En evaluación": { texto: "Realizar la entrevista", ruta: (id) => `/casos/${id}/entrevista` },
  "Perfil aprobado": { texto: "Calcular compatibilidad", ruta: (id) => `/casos/${id}/compatibilidad` },
  "Informe aprobado": { texto: "Preparar la entrega", ruta: (id) => `/casos/${id}/informe` },
};

const COLORES: Record<string, string> = {
  Registrado: "#94a3b8",
  "Con consentimiento": "#3b82f6",
  "En evaluación": "#f59e0b",
  "Perfil aprobado": "#8b5cf6",
  "Informe aprobado": "#10b981",
  Entrega: "#16a34a",
  Revocado: "#ef4444",
};

function Esqueleto() {
  return (
    <div role="status" aria-label="Preparando tu panel">
      <div className="esqueleto esq-hero" />
      <div className="esq-kpis">
        {[0, 1, 2, 3].map((i) => (
          <div key={i} className="esqueleto esq-kpi" />
        ))}
      </div>
      <div className="esqueleto esq-tarjeta" />
    </div>
  );
}

function Dona({ datos, total }: { datos: { nombre: string; valor: number; color: string }[]; total: number }) {
  const R = 52;
  const C = 2 * Math.PI * R;
  let acum = 0;
  return (
    <div className="dona-caja">
      <div className="dona-centro">
        <svg className="dona-svg" viewBox="0 0 140 140" role="img" aria-label={`Distribución de ${total} casos por estado`}>
          <circle cx="70" cy="70" r={R} fill="none" stroke="var(--borde)" strokeWidth="16" />
          {datos
            .filter((d) => d.valor > 0)
            .map((d) => {
              const largo = (d.valor / Math.max(1, total)) * C;
              const el = (
                <circle
                  key={d.nombre}
                  cx="70"
                  cy="70"
                  r={R}
                  fill="none"
                  stroke={d.color}
                  strokeWidth="16"
                  strokeDasharray={`${largo} ${C - largo}`}
                  strokeDashoffset={-acum}
                />
              );
              acum += largo;
              return el;
            })}
        </svg>
        <div className="dona-texto">
          <strong>{total}</strong>
          <small>casos</small>
        </div>
      </div>
      <ul className="leyenda">
        {datos.map((d) => (
          <li key={d.nombre}>
            <i style={{ background: d.color }} aria-hidden="true" />
            {d.nombre}
            <b>{d.valor}</b>
          </li>
        ))}
      </ul>
    </div>
  );
}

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
  if (!casos) return <Esqueleto />;

  const por = (e: string) => casos.filter((c) => c.estado === e).length;
  const enProceso = por("Con consentimiento") + por("En evaluación");
  const aprobados = por("Perfil aprobado") + por("Informe aprobado");
  const entregados = por("Entrega");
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
          <p className="hero-fecha">{new Date().toLocaleDateString("es-EC", { weekday: "long", day: "numeric", month: "long" })}</p>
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

      <section className="embudo" aria-label="Flujo de evaluación">
        {FLUJO.map((e) => (
          <Link key={e} to={`/casos?estado=${encodeURIComponent(e)}`} style={{ "--ancho": `${(por(e) / Math.max(1, casos.length)) * 100}%` } as CSSProperties}>
            <strong>{por(e)}</strong>
            <span>{e}</span>
          </Link>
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
          <h2>Casos por estado</h2>
          {casos.length === 0 ? (
            <Vacio titulo="Aún no hay casos" texto="Crea el primer caso desde la sección Casos." />
          ) : (
            <Dona
              total={casos.length}
              datos={[...FLUJO, REVOCADO].map((e) => ({ nombre: e, valor: por(e), color: COLORES[e] }))}
            />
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
