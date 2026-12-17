import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { ArrowRight, Columns3, FileDown, List, Plus, Search } from "lucide-react";
import { useAuth } from "../auth";
import { api } from "../api";
import { fechaHora, hace } from "../format";
import { FLUJO, REVOCADO, SIGUIENTE, type Caso } from "../types";
import { useToast } from "../components/Toast";
import Badge from "../components/Badge";
import Modal from "../components/Modal";
import { ErrorMsg, Vacio } from "../components/Estado";

export default function Casos() {
  const navegar = useNavigate();
  const { avisar } = useToast();
  const { usuario } = useAuth();
  const [soloMios, setSoloMios] = useState(false);
  const [params] = useSearchParams();
  const [vista, setVista] = useState<"lista" | "tablero">("lista");
  const [casos, setCasos] = useState<Caso[] | null>(null);
  const [error, setError] = useState("");
  const [estado, setEstado] = useState(params.get("estado") ?? "");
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
    () =>
      (casos ?? []).filter(
        (c) =>
          c.codigo_seudonimo.toLowerCase().includes(buscar.trim().toLowerCase()) &&
          (!soloMios || c.especialista_id === usuario?.id)
      ),
    [casos, buscar, soloMios, usuario]
  );

  function exportar() {
    const filas = [["Código", "Estado", "Última actualización"], ...visibles.map((c) => [c.codigo_seudonimo, c.estado, fechaHora(c.actualizado_en)])];
    const csv = "\ufeff" + filas.map((f) => f.map((x) => `"${x.replace(/"/g, '""')}"`).join(";")).join("\r\n");
    const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
    const a = document.createElement("a");
    a.href = url;
    a.download = "casos.csv";
    a.click();
    URL.revokeObjectURL(url);
    avisar("ok", "Lista de casos descargada.");
  }

  return (
    <>
      <header className="cabecera">
        <div>
          <h1>Casos</h1>
          <p className="suave">Personas evaluadas, identificadas solo por su código seudónimo.</p>
        </div>
        <div className="hero-acciones">
          <div className="vista-toggle" role="group" aria-label="Tipo de vista">
            <button type="button" aria-pressed={vista === "lista"} onClick={() => setVista("lista")}>
              <List size={16} aria-hidden="true" /> Lista
            </button>
            <button type="button" aria-pressed={vista === "tablero"} onClick={() => setVista("tablero")}>
              <Columns3 size={16} aria-hidden="true" /> Tablero
            </button>
          </div>
          <button className="btn btn-primario" onClick={() => setNuevo(true)}>
            <Plus size={16} aria-hidden="true" /> Nuevo caso
          </button>
        </div>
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
          <label className="opcion" style={{ margin: 0 }}>
            <input type="checkbox" checked={soloMios} onChange={(e) => setSoloMios(e.target.checked)} />
            Solo mis casos
          </label>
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
          <button type="button" className="btn btn-fantasma" onClick={exportar} disabled={visibles.length === 0}>
            <FileDown size={16} aria-hidden="true" /> Descargar lista
          </button>
        </div>

        {error && <ErrorMsg mensaje={error} onReintentar={cargar} />}
        {!error && !casos && <div className="esqueleto esq-tarjeta" role="status" aria-label="Cargando casos" />}
        {casos && visibles.length === 0 && (
          <Vacio
            titulo={casos.length === 0 ? "Aún no hay casos" : "Sin resultados"}
            texto={casos.length === 0 ? "Crea el primer caso para iniciar una evaluación." : "Prueba con otro código o estado."}
          />
        )}
        {casos && visibles.length > 0 && vista === "tablero" && (
          <div className="tablero">
            {[...FLUJO, REVOCADO].map((e) => {
              const col = visibles.filter((c) => c.estado === e);
              return (
                <section key={e} className="columna-tab" aria-label={e}>
                  <h3>
                    {e} <span>{col.length}</span>
                  </h3>
                  {col.length === 0 && <p className="col-vacia">Sin casos</p>}
                  {col.map((c) => (
                    <Link key={c.id} to={`/casos/${c.id}`} className="tarjeta-caso">
                      <strong>{c.codigo_seudonimo}</strong>
                      <small>{hace(c.actualizado_en)}</small>
                      {SIGUIENTE[c.estado] && (
                        <span className="siguiente">
                          Siguiente: {SIGUIENTE[c.estado]} <ArrowRight size={13} aria-hidden="true" />
                        </span>
                      )}
                    </Link>
                  ))}
                </section>
              );
            })}
          </div>
        )}
        {casos && visibles.length > 0 && vista === "lista" && (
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

      {nuevo && <NuevoCaso onClose={() => setNuevo(false)} onCreado={(id) => {
            avisar("ok", "Caso creado. Ahora registra el consentimiento informado.");
            navegar(`/casos/${id}`);
          }} />}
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
