import { useCallback, useEffect, useMemo, useState } from "react";
import { Lightbulb, Search } from "lucide-react";
import { api } from "../api";
import { etiqueta } from "../components/Datos";
import { Cargando, ErrorMsg, Vacio } from "../components/Estado";

type Ajuste = {
  id: string;
  dimension: string;
  limitacion: string;
  descripcion: string;
  costo_estimado: string | null;
  referencia: string | null;
  activo: boolean;
};

export default function Ajustes() {
  const [ajustes, setAjustes] = useState<Ajuste[] | null>(null);
  const [error, setError] = useState("");
  const [buscar, setBuscar] = useState("");
  const [dimension, setDimension] = useState("");

  const cargar = useCallback(async () => {
    setError("");
    try {
      setAjustes(await api<Ajuste[]>("/ajustes"));
    } catch (e) {
      setError(e instanceof Error ? e.message : "No se pudo cargar la biblioteca");
    }
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  const dimensiones = useMemo(() => [...new Set((ajustes ?? []).map((a) => a.dimension))].sort(), [ajustes]);
  const visibles = useMemo(
    () =>
      (ajustes ?? []).filter(
        (a) =>
          (!dimension || a.dimension === dimension) &&
          `${a.descripcion} ${a.limitacion} ${a.dimension}`.toLowerCase().includes(buscar.trim().toLowerCase())
      ),
    [ajustes, buscar, dimension]
  );

  return (
    <>
      <header className="cabecera">
        <div>
          <h1>Ajustes razonables</h1>
          <p className="suave">
            Adaptaciones del puesto o del entorno que permiten a la persona desempeñarlo, por dimensión y limitación.
          </p>
        </div>
      </header>

      <section className="tarjeta">
        <div className="filtros">
          <div className="buscador">
            <Search size={16} aria-hidden="true" />
            <label htmlFor="buscara" className="solo-lector">
              Buscar ajuste
            </label>
            <input id="buscara" type="search" placeholder="Buscar por descripción o limitación" value={buscar} onChange={(e) => setBuscar(e.target.value)} />
          </div>
          <div>
            <label htmlFor="dim" className="solo-lector">
              Dimensión
            </label>
            <select id="dim" value={dimension} onChange={(e) => setDimension(e.target.value)}>
              <option value="">Todas las dimensiones</option>
              {dimensiones.map((d) => (
                <option key={d} value={d}>
                  {etiqueta(d)}
                </option>
              ))}
            </select>
          </div>
        </div>

        {error && <ErrorMsg mensaje={error} onReintentar={cargar} />}
        {!error && !ajustes && <Cargando />}
        {ajustes && visibles.length === 0 && (
          <Vacio
            titulo={ajustes.length === 0 ? "La biblioteca está vacía" : "Sin resultados"}
            texto={ajustes.length === 0 ? "Coordinación irá agregando ajustes razonables." : "Prueba con otro término o dimensión."}
          />
        )}
        {visibles.length > 0 && (
          <ul className="rejilla-puestos">
            {visibles.map((a) => (
              <li key={a.id} className="puesto">
                <div className="puesto-cab">
                  <span className="chip">{etiqueta(a.dimension)}</span>
                  <Lightbulb size={18} aria-hidden="true" className="suave" />
                </div>
                <p className="ajuste-desc">{a.descripcion}</p>
                <p className="suave ajuste-lim">
                  Limitación: <strong>{a.limitacion}</strong>
                </p>
                <div className="puesto-pie">
                  {a.costo_estimado && <span className="badge b-teal">Costo: {a.costo_estimado}</span>}
                  {a.referencia && <span className="suave">Ref.: {a.referencia}</span>}
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>
    </>
  );
}
