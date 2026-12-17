import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { Lightbulb, Plus, Search } from "lucide-react";
import { useAuth } from "../auth";
import { useToast } from "../components/Toast";
import Modal from "../components/Modal";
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
  const { usuario } = useAuth();
  const { avisar } = useToast();
  const puedeCrear = usuario?.rol === "coordinador" || usuario?.rol === "admin";
  const [nuevo, setNuevo] = useState(false);
  const [f, setF] = useState({ dimension: "", limitacion: "", descripcion: "", costo: "", referencia: "" });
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

  async function crear(e: FormEvent) {
    e.preventDefault();
    try {
      await api("/ajustes", {
        method: "POST",
        body: {
          dimension: f.dimension.trim().toLowerCase().replace(/\s+/g, "_"),
          limitacion: f.limitacion.trim(),
          descripcion: f.descripcion.trim(),
          costo_estimado: f.costo.trim() || null,
          referencia: f.referencia.trim() || null,
          activo: true,
        },
      });
      setNuevo(false);
      setF({ dimension: "", limitacion: "", descripcion: "", costo: "", referencia: "" });
      avisar("ok", "Ajuste agregado a la biblioteca.");
      await cargar();
    } catch (err) {
      avisar("error", err instanceof Error ? err.message : "No se pudo agregar el ajuste");
    }
  }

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
        {puedeCrear && (
          <button className="btn btn-primario" onClick={() => setNuevo(true)}>
            <Plus size={16} aria-hidden="true" /> Nuevo ajuste
          </button>
        )}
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

      {nuevo && (
        <Modal titulo="Nuevo ajuste razonable" onClose={() => setNuevo(false)}>
          <form onSubmit={crear}>
            <label htmlFor="a-dim">Dimensión</label>
            <input id="a-dim" type="text" required value={f.dimension} onChange={(e) => setF({ ...f, dimension: e.target.value })} placeholder="Ej.: manipulación fina" />
            <label htmlFor="a-lim">Limitación que atiende</label>
            <input id="a-lim" type="text" required value={f.limitacion} onChange={(e) => setF({ ...f, limitacion: e.target.value })} />
            <label htmlFor="a-desc">Descripción del ajuste</label>
            <textarea id="a-desc" className="area" rows={3} required value={f.descripcion} onChange={(e) => setF({ ...f, descripcion: e.target.value })} />
            <label htmlFor="a-costo">Costo estimado (opcional)</label>
            <input id="a-costo" type="text" value={f.costo} onChange={(e) => setF({ ...f, costo: e.target.value })} />
            <label htmlFor="a-ref">Referencia (opcional)</label>
            <input id="a-ref" type="text" value={f.referencia} onChange={(e) => setF({ ...f, referencia: e.target.value })} />
            <div className="modal-pie">
              <button type="button" className="btn btn-fantasma" onClick={() => setNuevo(false)}>
                Cancelar
              </button>
              <button type="submit" className="btn btn-primario" disabled={!f.dimension.trim() || !f.limitacion.trim() || !f.descripcion.trim()}>
                Guardar ajuste
              </button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
