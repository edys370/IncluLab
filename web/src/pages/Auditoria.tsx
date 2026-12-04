import { useCallback, useEffect, useState, type FormEvent } from "react";
import { api } from "../api";
import { fechaHora } from "../format";
import { txt } from "../components/Datos";
import { Cargando, ErrorMsg, Vacio } from "../components/Estado";

type Registro = {
  id: string;
  usuario_id: string;
  accion: string;
  entidad: string;
  entidad_id: string;
  detalle: Record<string, unknown> | null;
  timestamp: string;
};

export default function Auditoria() {
  const [filas, setFilas] = useState<Registro[] | null>(null);
  const [error, setError] = useState("");
  const [entidad, setEntidad] = useState("");
  const [desde, setDesde] = useState("");
  const [hasta, setHasta] = useState("");

  const cargar = useCallback(async () => {
    setError("");
    setFilas(null);
    const q = new URLSearchParams();
    if (entidad.trim()) q.set("entidad", entidad.trim());
    if (desde) q.set("desde", new Date(desde).toISOString());
    if (hasta) q.set("hasta", new Date(`${hasta}T23:59:59`).toISOString());
    try {
      setFilas(await api<Registro[]>(`/admin/auditoria${q.toString() ? `?${q}` : ""}`));
    } catch (e) {
      setError(e instanceof Error ? e.message : "No se pudo cargar la bitácora");
    }
  }, [entidad, desde, hasta]);

  useEffect(() => {
    cargar();
    // solo al abrir; luego se filtra con el botón
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function filtrar(e: FormEvent) {
    e.preventDefault();
    cargar();
  }

  return (
    <>
      <header className="cabecera">
        <div>
          <h1>Bitácora de auditoría</h1>
          <p className="suave">Quién vio, cambió o exportó qué y cuándo. No se puede editar desde la aplicación.</p>
        </div>
      </header>

      <section className="tarjeta">
        <form className="filtros" onSubmit={filtrar}>
          <div>
            <label htmlFor="f-entidad">Entidad</label>
            <input id="f-entidad" type="text" placeholder="caso, ficha…" value={entidad} onChange={(e) => setEntidad(e.target.value)} />
          </div>
          <div>
            <label htmlFor="f-desde">Desde</label>
            <input id="f-desde" type="date" value={desde} onChange={(e) => setDesde(e.target.value)} />
          </div>
          <div>
            <label htmlFor="f-hasta">Hasta</label>
            <input id="f-hasta" type="date" value={hasta} onChange={(e) => setHasta(e.target.value)} />
          </div>
          <div className="filtro-boton">
            <button className="btn btn-primario" type="submit">
              Filtrar
            </button>
          </div>
        </form>

        {error && <ErrorMsg mensaje={error} onReintentar={cargar} />}
        {!filas && !error && <Cargando texto="Cargando bitácora..." />}
        {filas && filas.length === 0 && <Vacio titulo="Sin registros" texto="Prueba con otros filtros." />}
        {filas && filas.length > 0 && (
          <div className="tabla-scroll">
            <table className="tabla">
              <caption className="solo-lector">Registros de auditoría</caption>
              <thead>
                <tr>
                  <th scope="col">Fecha</th>
                  <th scope="col">Acción</th>
                  <th scope="col">Entidad</th>
                  <th scope="col">Detalle</th>
                </tr>
              </thead>
              <tbody>
                {filas.map((r) => (
                  <tr key={r.id}>
                    <td className="suave">{fechaHora(r.timestamp)}</td>
                    <th scope="row">{r.accion}</th>
                    <td>
                      {r.entidad}
                      <br />
                      <span className="codigo">{r.entidad_id.slice(0, 8)}</span>
                    </td>
                    <td className="suave detalle-celda">{r.detalle ? txt(r.detalle) : "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  );
}
