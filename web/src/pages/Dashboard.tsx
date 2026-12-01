import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, CheckCircle2, ClipboardList, Hourglass, UserCheck } from "lucide-react";
import { api } from "../api";
import { useAuth } from "../auth";
import { hace } from "../format";
import { FLUJO, REVOCADO, type Caso } from "../types";
import Badge from "../components/Badge";
import { Cargando, ErrorMsg, Vacio } from "../components/Estado";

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
      setError(e instanceof Error ? e.message : "Error al cargar");
    }
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  const nombre = usuario?.email.split("@")[0] ?? "";

  if (error) return <ErrorMsg mensaje={error} onReintentar={cargar} />;
  if (!casos) return <Cargando texto="Cargando panel..." />;

  const por = (e: string) => casos.filter((c) => c.estado === e).length;
  const enProceso = por("Con consentimiento") + por("En evaluación");
  const porAprobar = por("Perfil aprobado") + por("Informe aprobado");
  const max = Math.max(1, ...[...FLUJO, REVOCADO].map(por));
  const recientes = [...casos].sort((a, b) => +new Date(b.actualizado_en) - +new Date(a.actualizado_en)).slice(0, 5);

  const kpis = [
    { icono: ClipboardList, valor: casos.length, texto: "Casos totales", clase: "k-azul" },
    { icono: Hourglass, valor: enProceso, texto: "En proceso", clase: "k-ambar" },
    { icono: UserCheck, valor: porAprobar, texto: "Aprobados por el especialista", clase: "k-teal" },
    { icono: CheckCircle2, valor: por("Entrega"), texto: "Entregados", clase: "k-verde" },
  ];

  return (
    <>
      <header className="cabecera">
        <div>
          <h1>Hola, {nombre}</h1>
          <p className="suave">Resumen de las evaluaciones en curso.</p>
        </div>
        <Link to="/casos" className="btn btn-primario">
          Ver casos <ArrowRight size={16} aria-hidden="true" />
        </Link>
      </header>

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
          <h2>Casos por estado</h2>
          {casos.length === 0 ? (
            <Vacio titulo="Aún no hay casos" texto="Crea el primer caso desde la sección Casos." />
          ) : (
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
          )}
        </section>

        <section className="tarjeta">
          <h2>Actividad reciente</h2>
          {recientes.length === 0 ? (
            <Vacio titulo="Sin actividad" />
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
      </div>
    </>
  );
}
