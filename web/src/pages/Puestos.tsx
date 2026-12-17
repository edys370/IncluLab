import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { Download, Plus, Rocket, Search, Trash2 } from "lucide-react";
import { api } from "../api";
import { useAuth } from "../auth";
import type { Puesto } from "../types";
import { etiqueta } from "../components/Datos";
import { useToast } from "../components/Toast";
import FilasClaveValor, { paresAObjeto, type Par } from "../components/FilasClaveValor";
import Modal from "../components/Modal";
import { Cargando, ErrorMsg, Vacio } from "../components/Estado";

type Fila = { dim: string; nivel: string };

export default function Puestos() {
  const { usuario } = useAuth();
  const { avisar } = useToast();
  const [onet, setOnet] = useState(false);
  const [oCodigo, setOCodigo] = useState("");
  const [oTitulo, setOTitulo] = useState("");
  const [oHab, setOHab] = useState<Par[]>([{ clave: "", valor: "" }]);
  const [oCap, setOCap] = useState<Par[]>([{ clave: "", valor: "" }]);
  const [oCtx, setOCtx] = useState<Par[]>([{ clave: "", valor: "" }]);
  const puedeCrear = usuario?.rol === "coordinador" || usuario?.rol === "admin";
  const [puestos, setPuestos] = useState<Puesto[] | null>(null);
  const [error, setError] = useState("");
  const [aviso, setAviso] = useState<{ tipo: "ok" | "error"; texto: string } | null>(null);
  const [buscar, setBuscar] = useState("");
  const [nuevo, setNuevo] = useState(false);
  const [codigo, setCodigo] = useState("");
  const [nombre, setNombre] = useState("");
  const [fuente, setFuente] = useState("");
  const [filas, setFilas] = useState<Fila[]>([{ dim: "", nivel: "50" }]);

  const cargar = useCallback(async () => {
    setError("");
    try {
      setPuestos(await api<Puesto[]>("/puestos"));
    } catch (e) {
      setError(e instanceof Error ? e.message : "No se pudo cargar el catálogo");
    }
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  const visibles = useMemo(
    () =>
      (puestos ?? []).filter((p) =>
        `${p.nombre} ${p.codigo}`.toLowerCase().includes(buscar.trim().toLowerCase())
      ),
    [puestos, buscar]
  );

  async function publicar(p: Puesto) {
    try {
      await api(`/puestos/${p.id}`, { method: "PATCH", body: { estado: "activo" } });
      avisar("ok", `«${p.nombre}» ya está disponible para la compatibilidad.`);
      await cargar();
    } catch (err) {
      avisar("error", err instanceof Error ? err.message : "No se pudo publicar el puesto");
    }
  }

  async function importar(e: FormEvent) {
    e.preventDefault();
    try {
      await api("/puestos/importar-onet", {
        method: "POST",
        body: {
          items: [
            {
              onet_code: oCodigo.trim(),
              title: oTitulo.trim(),
              skills: paresAObjeto(oHab),
              abilities: paresAObjeto(oCap),
              work_context: paresAObjeto(oCtx),
            },
          ],
        },
      });
      setOnet(false);
      setOCodigo("");
      setOTitulo("");
      setOHab([{ clave: "", valor: "" }]);
      setOCap([{ clave: "", valor: "" }]);
      setOCtx([{ clave: "", valor: "" }]);
      avisar("ok", "Puesto importado. Queda en preparación hasta que lo revises y publiques.");
      await cargar();
    } catch (err) {
      avisar("error", err instanceof Error ? err.message : "No se pudo importar el puesto");
    }
  }

  async function crear(e: FormEvent) {
    e.preventDefault();
    const demandas: Record<string, number> = {};
    for (const f of filas) {
      const k = f.dim.trim().toLowerCase().replace(/\s+/g, "_");
      const n = Number(f.nivel);
      if (k && !Number.isNaN(n)) demandas[k] = Math.max(0, Math.min(100, n));
    }
    try {
      await api("/puestos", {
        method: "POST",
        body: { codigo: codigo.trim(), nombre: nombre.trim(), demandas, fuente: fuente.trim() || null },
      });
      setNuevo(false);
      setCodigo("");
      setNombre("");
      setFuente("");
      setFilas([{ dim: "", nivel: "50" }]);
      setAviso({ tipo: "ok", texto: "Puesto agregado al catálogo." });
      await cargar();
    } catch (err) {
      setAviso({ tipo: "error", texto: err instanceof Error ? err.message : "No se pudo crear el puesto" });
      setNuevo(false);
    }
  }

  return (
    <>
      <header className="cabecera">
        <div>
          <h1>Catálogo de puestos</h1>
          <p className="suave">Puestos de trabajo y lo que cada uno exige a la persona.</p>
        </div>
        {puedeCrear && (
          <div className="hero-acciones">
            <button className="btn btn-fantasma" onClick={() => setOnet(true)}>
              <Download size={16} aria-hidden="true" /> Importar de O*NET
            </button>
            <button className="btn btn-primario" onClick={() => setNuevo(true)}>
              <Plus size={16} aria-hidden="true" /> Nuevo puesto
            </button>
          </div>
        )}
      </header>

      <div aria-live="polite">
        {aviso && <div className={`alerta ${aviso.tipo === "ok" ? "alerta-ok" : "alerta-error"}`}>{aviso.texto}</div>}
      </div>

      <section className="tarjeta">
        <div className="filtros">
          <div className="buscador">
            <Search size={16} aria-hidden="true" />
            <label htmlFor="buscarp" className="solo-lector">
              Buscar puesto
            </label>
            <input
              id="buscarp"
              type="search"
              placeholder="Buscar por nombre o código"
              value={buscar}
              onChange={(e) => setBuscar(e.target.value)}
            />
          </div>
          {puestos && <span className="contador suave">{visibles.length} puestos</span>}
        </div>

        {error && <ErrorMsg mensaje={error} onReintentar={cargar} />}
        {!error && !puestos && <Cargando />}
        {puestos && visibles.length === 0 && (
          <Vacio
            titulo={puestos.length === 0 ? "El catálogo está vacío" : "Sin resultados"}
            texto={
              puestos.length === 0
                ? puedeCrear
                  ? "Agrega el primer puesto con el botón «Nuevo puesto»."
                  : "Coordinación aún no ha cargado puestos."
                : "Prueba con otro término."
            }
          />
        )}
        {visibles.length > 0 && (
          <ul className="rejilla-puestos">
            {visibles.map((p) => {
              const demandas = Object.entries(p.demandas);
              return (
                <li key={p.id} className="puesto">
                  <div className="puesto-cab">
                    <h3>{p.nombre}</h3>
                    <span className="codigo">{p.codigo}</span>
                  </div>
                  {demandas.length === 0 ? (
                    <span className="suave">Sin demandas definidas</span>
                  ) : (
                    <ul className="demandas">
                      {demandas.map(([k, v]) => (
                        <li key={k}>
                          <span>{etiqueta(k)}</span>
                          {typeof v === "number" ? (
                            <>
                              <span className="barra-pista" aria-hidden="true">
                                <span className="barra-relleno" style={{ width: `${Math.max(0, Math.min(100, v))}%` }} />
                              </span>
                              <strong>{v}</strong>
                            </>
                          ) : (
                            <strong className="demanda-texto">{String(v)}</strong>
                          )}
                        </li>
                      ))}
                    </ul>
                  )}
                  <div className="puesto-pie">
                    <span className={`badge ${p.estado === "activo" ? "b-verde" : "b-gris"}`}>
                      {p.estado === "activo" ? "Disponible" : etiqueta(p.estado)}
                    </span>
                    {p.estado !== "activo" && puedeCrear && (
                      <button className="btn btn-pequeno btn-fantasma" onClick={() => publicar(p)}>
                        <Rocket size={14} aria-hidden="true" /> Publicar
                      </button>
                    )}
                    {p.fuente && <span className="suave">Fuente: {p.fuente}</span>}
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </section>

      {onet && (
        <Modal titulo="Importar puesto de O*NET" onClose={() => setOnet(false)}>
          <form onSubmit={importar}>
            <label htmlFor="o-cod">Código O*NET</label>
            <input id="o-cod" type="text" required value={oCodigo} onChange={(e) => setOCodigo(e.target.value)} placeholder="Ej.: 43-4051.00" />
            <label htmlFor="o-tit">Nombre del puesto</label>
            <input id="o-tit" type="text" required value={oTitulo} onChange={(e) => setOTitulo(e.target.value)} />
            <FilasClaveValor titulo="Habilidades" pares={oHab} onChange={setOHab} etiquetaClave="Habilidad" etiquetaValor="Nivel" />
            <FilasClaveValor titulo="Capacidades" pares={oCap} onChange={setOCap} etiquetaClave="Capacidad" etiquetaValor="Nivel" />
            <FilasClaveValor titulo="Contexto de trabajo" pares={oCtx} onChange={setOCtx} etiquetaClave="Condición" etiquetaValor="Detalle" />
            <p className="suave nota">El puesto queda en preparación hasta que INCLULAB lo revise y lo publique.</p>
            <div className="modal-pie">
              <button type="button" className="btn btn-fantasma" onClick={() => setOnet(false)}>
                Cancelar
              </button>
              <button type="submit" className="btn btn-primario" disabled={!oCodigo.trim() || !oTitulo.trim()}>
                Importar
              </button>
            </div>
          </form>
        </Modal>
      )}

      {nuevo && (
        <Modal titulo="Nuevo puesto" onClose={() => setNuevo(false)}>
          <form onSubmit={crear}>
            <label htmlFor="p-cod">Código</label>
            <input id="p-cod" type="text" required value={codigo} onChange={(e) => setCodigo(e.target.value)} placeholder="Ej.: PUE-031" />
            <label htmlFor="p-nom">Nombre del puesto</label>
            <input id="p-nom" type="text" required value={nombre} onChange={(e) => setNombre(e.target.value)} />
            <label htmlFor="p-fuente">Fuente de la información (opcional)</label>
            <input id="p-fuente" type="text" value={fuente} onChange={(e) => setFuente(e.target.value)} />
            <fieldset>
              <legend>Demandas del puesto (0 a 100)</legend>
              {filas.map((f, i) => (
                <div key={i} className="fila-form">
                  <input
                    aria-label={`Dimensión ${i + 1}`}
                    placeholder="Ej.: manipulación fina"
                    value={f.dim}
                    onChange={(e) => setFilas(filas.map((x, j) => (j === i ? { ...x, dim: e.target.value } : x)))}
                  />
                  <input
                    aria-label={`Nivel exigido ${i + 1}`}
                    type="number"
                    min={0}
                    max={100}
                    value={f.nivel}
                    onChange={(e) => setFilas(filas.map((x, j) => (j === i ? { ...x, nivel: e.target.value } : x)))}
                  />
                  <button
                    type="button"
                    className="icono"
                    aria-label={`Quitar dimensión ${i + 1}`}
                    onClick={() => setFilas(filas.length > 1 ? filas.filter((_, j) => j !== i) : filas)}
                  >
                    <Trash2 size={16} aria-hidden="true" />
                  </button>
                </div>
              ))}
              <button type="button" className="btn btn-fantasma btn-pequeno" onClick={() => setFilas([...filas, { dim: "", nivel: "50" }])}>
                <Plus size={14} aria-hidden="true" /> Agregar dimensión
              </button>
            </fieldset>
            <div className="modal-pie">
              <button type="button" className="btn btn-fantasma" onClick={() => setNuevo(false)}>
                Cancelar
              </button>
              <button type="submit" className="btn btn-primario" disabled={!codigo.trim() || !nombre.trim()}>
                Guardar puesto
              </button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
