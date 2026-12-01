import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Plus, Search } from "lucide-react";
import { api } from "../api";
import { hace } from "../format";
import { FLUJO, REVOCADO, type Caso } from "../types";
import Badge from "../components/Badge";
import Modal from "../components/Modal";
import { Cargando, ErrorMsg, Vacio } from "../components/Estado";

export default function Casos() {
  const navegar = useNavigate();
  const [casos, setCasos] = useState<Caso[] | null>(null);
  const [error, setError] = useState("");
  const [estado, setEstado] = useState("");
  const [buscar, setBuscar] = useState("");
  const [nuevo, setNuevo] = useState(false);

  const cargar = useCallback(async () => {
    setError("");
    setCasos(null);
    try {
      const q = estado ? `&estado=${encodeURIComponent(estado)}` : "";
      const d = await api<{ items: Caso[]; total: number }>(`/casos?size=100${q}`);
      setCasos(d.items);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Error al cargar");
    }
  }, [estado]);

  useEffect(() => {
    cargar();
  }, [cargar]);

  const visibles = useMemo(
    () => (casos ?? []).filter((c) => c.codigo_seudonimo.toLowerCase().includes(buscar.trim().toLowerCase())),
    [casos, buscar]
  );

  return (
    <>
      <header className="cabecera">
        <div>
          <h1>Casos</h1>
          <p className="suave">Personas evaluadas, identificadas solo por su código seudónimo.</p>
        </div>
        <button className="btn btn-primario" onClick={() => setNuevo(true)}>
          <Plus size={16} aria-hidden="true" /> Nuevo caso
        </button>
      </header>

      <section className="tarjeta">
        <div className="filtros">
          <div className="buscador">
            <Search size={16} aria-hidden="true" />
            <label htmlFor="buscar" className="solo-lector">
              Buscar por código
            </label>
            <input
              id="buscar"
              type="search"
              placeholder="Buscar por código (CASO-...)"
              value={buscar}
              onChange={(e) => setBuscar(e.target.value)}
            />
          </div>
          <div>
            <label htmlFor="estado" className="solo-lector">
              Filtrar por estado
            </label>
            <select id="estado" value={estado} onChange={(e) => setEstado(e.target.value)}>
              <option value="">Todos los estados</option>
              {[...FLUJO, REVOCADO].map((e) => (
                <option key={e} value={e}>
                  {e}
                </option>
              ))}
            </select>
          </div>
        </div>

        {error && <ErrorMsg mensaje={error} onReintentar={cargar} />}
        {!error && !casos && <Cargando />}
        {casos && visibles.length === 0 && (
          <Vacio
            titulo={casos.length === 0 ? "Aún no hay casos" : "Sin resultados"}
            texto={casos.length === 0 ? "Crea el primer caso para iniciar una evaluación." : "Prueba con otro código o estado."}
          />
        )}
        {casos && visibles.length > 0 && (
          <div className="tabla-scroll">
            <table className="tabla">
              <caption className="solo-lector">Lista de casos</caption>
              <thead>
                <tr>
                  <th scope="col">Código</th>
                  <th scope="col">Estado</th>
                  <th scope="col">Última actualización</th>
                  <th scope="col">
                    <span className="solo-lector">Acciones</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {visibles.map((c) => (
                  <tr key={c.id}>
                    <th scope="row">
                      <Link to={`/casos/${c.id}`}>{c.codigo_seudonimo}</Link>
                    </th>
                    <td>
                      <Badge estado={c.estado} />
                    </td>
                    <td className="suave">{hace(c.actualizado_en)}</td>
                    <td className="derecha">
                      <Link to={`/casos/${c.id}`} className="btn btn-pequeno btn-fantasma" aria-label={`Abrir ${c.codigo_seudonimo}`}>
                        Abrir
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {nuevo && <NuevoCaso onClose={() => setNuevo(false)} onCreado={(id) => navegar(`/casos/${id}`)} />}
    </>
  );
}

function NuevoCaso({ onClose, onCreado }: { onClose: () => void; onCreado: (id: string) => void }) {
  const [nombre, setNombre] = useState("");
  const [documento, setDocumento] = useState("");
  const [error, setError] = useState("");
  const [enviando, setEnviando] = useState(false);

  async function enviar(e: FormEvent) {
    e.preventDefault();
    setError("");
    setEnviando(true);
    try {
      const c = await api<{ id: string }>("/casos", {
        method: "POST",
        body: { nombre_completo: nombre.trim(), documento: documento.trim() },
      });
      onCreado(c.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo crear el caso");
      setEnviando(false);
    }
  }

  return (
    <Modal titulo="Nuevo caso" onClose={onClose}>
      <form onSubmit={enviar}>
        <p className="suave">
          Se generará un código seudónimo. Solo los especialistas asignados verán el nombre.
        </p>
        {error && (
          <div className="alerta alerta-error" role="alert">
            {error}
          </div>
        )}
        <label htmlFor="nombre">Nombre completo</label>
        <input id="nombre" required value={nombre} onChange={(e) => setNombre(e.target.value)} autoComplete="off" />
        <label htmlFor="documento">Cédula o documento</label>
        <input
          id="documento"
          required
          inputMode="numeric"
          value={documento}
          onChange={(e) => setDocumento(e.target.value)}
          autoComplete="off"
        />
        <div className="modal-pie">
          <button type="button" className="btn btn-fantasma" onClick={onClose}>
            Cancelar
          </button>
          <button type="submit" className="btn btn-primario" disabled={enviando || !nombre.trim() || !documento.trim()}>
            {enviando ? "Creando..." : "Crear caso"}
          </button>
        </div>
      </form>
    </Modal>
  );
}
