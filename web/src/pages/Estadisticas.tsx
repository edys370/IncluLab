import { useCallback, useEffect, useState } from "react";
import { Download } from "lucide-react";
import { api, descargar } from "../api";
import { etiqueta, txt } from "../components/Datos";
import { Cargando, ErrorMsg, Vacio } from "../components/Estado";
import { useAuth } from "../auth";

type Resp = { tipo: string; periodo: string; grupos: Record<string, unknown>[]; total_registros: number };

export default function Estadisticas() {
  const { usuario } = useAuth();
  const [tipo, setTipo] = useState("evaluaciones");
  const [periodo, setPeriodo] = useState("mensual");
  const [datos, setDatos] = useState<Resp | null>(null);
  const [error, setError] = useState("");
  const [aviso, setAviso] = useState("");

  const cargar = useCallback(async () => {
    setError("");
    setDatos(null);
    try {
      setDatos(await api<Resp>(`/admin/estadisticas?tipo=${encodeURIComponent(tipo)}&periodo=${encodeURIComponent(periodo)}`));
    } catch (e) {
      setError(e instanceof Error ? e.message : "No se pudieron cargar las estadísticas");
    }
  }, [tipo, periodo]);

  useEffect(() => {
    cargar();
  }, [cargar]);

  async function exportar() {
    setAviso("");
    try {
      await descargar("/admin/export.csv", "inclulab-anonimizado.csv");
      setAviso("Exportación lista. No incluye nombres, cédulas ni audio o video.");
    } catch (e) {
      setAviso(e instanceof Error ? e.message : "No se pudo exportar");
    }
  }

  const columnas = datos && datos.grupos.length > 0 ? Object.keys(datos.grupos[0]) : [];
  const numerica = columnas.find((c) => datos?.grupos.every((g) => typeof g[c] === "number"));
  const max = numerica && datos ? Math.max(1, ...datos.grupos.map((g) => Number(g[numerica]))) : 1;

  return (
    <>
      <header className="cabecera">
        <div>
          <h1>Estadísticas</h1>
          <p className="suave">Datos agregados y anonimizados. Ningún grupo muestra menos de 5 personas.</p>
        </div>
        {usuario?.rol === "admin" && (
          <button className="btn btn-fantasma" onClick={exportar}>
            <Download size={16} aria-hidden="true" /> Exportar CSV
          </button>
        )}
      </header>
      {aviso && (
        <div className="alerta alerta-ok" role="status">
          {aviso}
        </div>
      )}

      <section className="tarjeta">
        <div className="filtros">
          <div>
            <label htmlFor="e-tipo">Indicador</label>
            <select id="e-tipo" value={tipo} onChange={(e) => setTipo(e.target.value)}>
              <option value="evaluaciones">Evaluaciones</option>
              <option value="tiempos">Tiempos</option>
              <option value="sugerencias">Sugerencias aceptadas y corregidas</option>
            </select>
          </div>
          <div>
            <label htmlFor="e-periodo">Periodo</label>
            <select id="e-periodo" value={periodo} onChange={(e) => setPeriodo(e.target.value)}>
              <option value="semanal">Semanal</option>
              <option value="mensual">Mensual</option>
              <option value="trimestral">Trimestral</option>
            </select>
          </div>
        </div>

        {error && <ErrorMsg mensaje={error} onReintentar={cargar} />}
        {!datos && !error && <Cargando texto="Calculando..." />}
        {datos && datos.grupos.length === 0 && (
          <Vacio titulo="Sin datos suficientes" texto="Se muestran solo grupos de 5 personas o más." />
        )}
        {datos && datos.grupos.length > 0 && (
          <>
            <p className="suave">
              {datos.total_registros} registros · {etiqueta(datos.periodo)}
            </p>
            {numerica && (
              <ul className="barras">
                {datos.grupos.map((g, i) => {
                  const nombre = columnas.find((c) => c !== numerica) ?? numerica;
                  const valor = Number(g[numerica]);
                  return (
                    <li key={i}>
                      <span className="barra-etiqueta">{txt(g[nombre])}</span>
                      <span className="barra-pista" aria-hidden="true">
                        <span className="barra-relleno" style={{ width: `${(valor / max) * 100}%` }} />
                      </span>
                      <span className="barra-valor">{valor}</span>
                    </li>
                  );
                })}
              </ul>
            )}
            <div className="tabla-scroll espacio-sup">
              <table className="tabla">
                <caption className="solo-lector">Detalle de estadísticas</caption>
                <thead>
                  <tr>
                    {columnas.map((c) => (
                      <th key={c} scope="col">
                        {etiqueta(c)}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {datos.grupos.map((g, i) => (
                    <tr key={i}>
                      {columnas.map((c) => (
                        <td key={c}>{txt(g[c])}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </section>
    </>
  );
}
