import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, History, Plus, Save, Search, Trash2 } from "lucide-react";
import { api, ApiError } from "../api";
import { fechaHora } from "../format";
import { Cargando, ErrorMsg } from "../components/Estado";

type CifItem = { codigo: string; descripcion: string; dominio: string };
type Factor = { codigo: string; tipo: "facilitador" | "barrera"; descripcion: string };
type Interes = { tipo: "texto" | "voz" | "pictograma"; contenido: string };
type FichaResp = {
  version: number;
  datos: {
    cif_codes?: Record<string, number>;
    cif_descripciones?: Record<string, string>;
    observaciones?: string;
  };
  factores_entorno: { codigo: string; tipo: string; descripcion: string | null }[];
  intereses: { tipo: string; contenido: string }[];
  created_at: string;
};
type Version = { ficha_id: string; version: number; created_at: string };

const CALIFICADORES = [
  "0 · Sin dificultad",
  "1 · Dificultad ligera",
  "2 · Dificultad moderada",
  "3 · Dificultad grave",
  "4 · Dificultad completa",
];

export default function Ficha() {
  const { id } = useParams();
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState("");
  const [aviso, setAviso] = useState<{ tipo: "ok" | "error"; texto: string } | null>(null);
  const [version, setVersion] = useState(0);
  const [versiones, setVersiones] = useState<Version[]>([]);
  const [codigos, setCodigos] = useState<Record<string, number>>({});
  const [descr, setDescr] = useState<Record<string, string>>({});
  const [factores, setFactores] = useState<Factor[]>([]);
  const [intereses, setIntereses] = useState<Interes[]>([]);
  const [obs, setObs] = useState("");
  const [q, setQ] = useState("");
  const [resultados, setResultados] = useState<CifItem[] | null>(null);
  const [guardando, setGuardando] = useState(false);

  const cargar = useCallback(async () => {
    setError("");
    try {
      try {
        const f = await api<FichaResp>(`/fichas/${id}`);
        setVersion(f.version);
        setCodigos(f.datos.cif_codes ?? {});
        setDescr(f.datos.cif_descripciones ?? {});
        setObs(f.datos.observaciones ?? "");
        setFactores(
          f.factores_entorno.map((x) => ({
            codigo: x.codigo,
            tipo: x.tipo as Factor["tipo"],
            descripcion: x.descripcion ?? "",
          }))
        );
        setIntereses(f.intereses.map((x) => ({ tipo: x.tipo as Interes["tipo"], contenido: x.contenido })));
      } catch (e) {
        if (!(e instanceof ApiError && e.status === 404)) throw e;
        setVersion(0);
      }
      setVersiones(await api<Version[]>(`/fichas/${id}/versiones`).catch(() => []));
    } catch (e) {
      setError(e instanceof Error ? e.message : "No se pudo cargar la ficha");
    } finally {
      setCargando(false);
    }
  }, [id]);

  useEffect(() => {
    cargar();
  }, [cargar]);

  async function buscar(e: FormEvent) {
    e.preventDefault();
    if (!q.trim()) return;
    try {
      setResultados(await api<CifItem[]>(`/cif/buscar?q=${encodeURIComponent(q.trim())}`));
    } catch (err) {
      setAviso({ tipo: "error", texto: err instanceof Error ? err.message : "Error en la búsqueda" });
    }
  }

  function agregarCodigo(c: CifItem) {
    setCodigos((p) => (c.codigo in p ? p : { ...p, [c.codigo]: 0 }));
    setDescr((p) => ({ ...p, [c.codigo]: c.descripcion }));
  }

  function quitarCodigo(c: string) {
    setCodigos((p) => {
      const n = { ...p };
      delete n[c];
      return n;
    });
  }

  async function guardar() {
    setAviso(null);
    setGuardando(true);
    try {
      await api(`/fichas/${id}`, {
        method: "PUT",
        body: {
          datos: { cif_codes: codigos, cif_descripciones: descr, observaciones: obs },
          factores_entorno: factores.filter((f) => f.codigo.trim()),
          intereses: intereses.filter((i) => i.contenido.trim()),
        },
      });
      setAviso({ tipo: "ok", texto: "Ficha guardada como nueva versión." });
      await cargar();
    } catch (e) {
      setAviso({ tipo: "error", texto: e instanceof Error ? e.message : "No se pudo guardar" });
    } finally {
      setGuardando(false);
    }
  }

  if (cargando) return <Cargando />;
  if (error) return <ErrorMsg mensaje={error} />;

  return (
    <>
      <Link to={`/casos/${id}`} className="volver">
        <ArrowLeft size={16} aria-hidden="true" /> Volver al caso
      </Link>
      <header className="cabecera">
        <div>
          <h1>Ficha funcional (CIF)</h1>
          <p className="suave">
            {version ? "Tus cambios se guardan con su historial: siempre puedes ver quién cambió qué y cuándo." : "Aún no hay ficha. Se creará al guardar."}
          </p>
        </div>
        <button className="btn btn-primario" onClick={guardar} disabled={guardando}>
          <Save size={16} aria-hidden="true" /> {guardando ? "Guardando…" : "Guardar versión"}
        </button>
      </header>

      <div aria-live="polite">
        {aviso && <div className={`alerta ${aviso.tipo === "ok" ? "alerta-ok" : "alerta-error"}`}>{aviso.texto}</div>}
      </div>

      <section className="tarjeta">
        <h2>Capacidades y códigos CIF</h2>
        <form onSubmit={buscar} className="fila-form" role="search">
          <label htmlFor="cif-q" className="solo-lector">Buscar código CIF</label>
          <input id="cif-q" className="buscador" placeholder="Buscar en español: caminar, atención, ruido…" value={q} onChange={(e) => setQ(e.target.value)} />
          <button className="btn btn-fantasma" type="submit">
            <Search size={16} aria-hidden="true" /> Buscar
          </button>
        </form>

        {resultados && (
          <ul className="lista" aria-label="Resultados de búsqueda">
            {resultados.length === 0 && <li className="suave">Sin resultados.</li>}
            {resultados.map((r) => (
              <li key={r.codigo} className="fila-form">
                <span><span className="codigo">{r.codigo}</span> {r.descripcion} <span className="chip">{r.dominio}</span></span>
                <button className="btn btn-pequeno btn-fantasma" type="button" onClick={() => agregarCodigo(r)} disabled={r.codigo in codigos}>
                  <Plus size={14} aria-hidden="true" /> {r.codigo in codigos ? "Agregado" : "Agregar"}
                </button>
              </li>
            ))}
          </ul>
        )}

        <h3>Calificadores asignados</h3>
        {Object.keys(codigos).length === 0 ? (
          <p className="suave">Busca y agrega códigos para calificar el funcionamiento de la persona.</p>
        ) : (
          <ul className="lista">
            {Object.entries(codigos).map(([cod, val]) => (
              <li key={cod} className="fila-form">
                <span><span className="codigo">{cod}</span> {descr[cod]}</span>
                <span className="fila-form">
                  <label htmlFor={`cal-${cod}`} className="solo-lector">Calificador de {cod}</label>
                  <select id={`cal-${cod}`} value={val} onChange={(e) => setCodigos((p) => ({ ...p, [cod]: Number(e.target.value) }))}>
                    {CALIFICADORES.map((t, i) => (
                      <option key={i} value={i}>{t}</option>
                    ))}
                  </select>
                  <button className="btn btn-pequeno btn-fantasma" type="button" onClick={() => quitarCodigo(cod)} aria-label={`Quitar ${cod}`}>
                    <Trash2 size={14} aria-hidden="true" />
                  </button>
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <div className="rejilla-2">
        <section className="tarjeta">
          <h2>Factores del entorno</h2>
          {factores.map((f, i) => (
            <div key={i} className="fila-form">
              <input aria-label="Código del factor" placeholder="Código (ej. e250)" value={f.codigo} onChange={(e) => setFactores((p) => p.map((x, j) => (j === i ? { ...x, codigo: e.target.value } : x)))} />
              <select aria-label="Tipo de factor" value={f.tipo} onChange={(e) => setFactores((p) => p.map((x, j) => (j === i ? { ...x, tipo: e.target.value as Factor["tipo"] } : x)))}>
                <option value="facilitador">Facilitador</option>
                <option value="barrera">Barrera</option>
              </select>
              <input aria-label="Descripción del factor" placeholder="Descripción" value={f.descripcion} onChange={(e) => setFactores((p) => p.map((x, j) => (j === i ? { ...x, descripcion: e.target.value } : x)))} />
              <button className="btn btn-pequeno btn-fantasma" type="button" onClick={() => setFactores((p) => p.filter((_, j) => j !== i))} aria-label="Quitar factor">
                <Trash2 size={14} aria-hidden="true" />
              </button>
            </div>
          ))}
          <button className="btn btn-fantasma btn-pequeno" type="button" onClick={() => setFactores((p) => [...p, { codigo: "", tipo: "facilitador", descripcion: "" }])}>
            <Plus size={14} aria-hidden="true" /> Agregar factor
          </button>
        </section>

        <section className="tarjeta">
          <h2>Intereses laborales</h2>
          {intereses.map((x, i) => (
            <div key={i} className="fila-form">
              <select aria-label="Formato del interés" value={x.tipo} onChange={(e) => setIntereses((p) => p.map((y, j) => (j === i ? { ...y, tipo: e.target.value as Interes["tipo"] } : y)))}>
                <option value="texto">Texto</option>
                <option value="voz">Voz</option>
                <option value="pictograma">Pictograma</option>
              </select>
              <input aria-label="Interés laboral" placeholder="Ej. trabajo con plantas, atención al público…" value={x.contenido} onChange={(e) => setIntereses((p) => p.map((y, j) => (j === i ? { ...y, contenido: e.target.value } : y)))} />
              <button className="btn btn-pequeno btn-fantasma" type="button" onClick={() => setIntereses((p) => p.filter((_, j) => j !== i))} aria-label="Quitar interés">
                <Trash2 size={14} aria-hidden="true" />
              </button>
            </div>
          ))}
          <button className="btn btn-fantasma btn-pequeno" type="button" onClick={() => setIntereses((p) => [...p, { tipo: "texto", contenido: "" }])}>
            <Plus size={14} aria-hidden="true" /> Agregar interés
          </button>
        </section>
      </div>

      <section className="tarjeta">
        <h2>Observaciones del especialista</h2>
        <label htmlFor="obs" className="solo-lector">Observaciones</label>
        <textarea id="obs" rows={4} className="area" value={obs} onChange={(e) => setObs(e.target.value)} placeholder="Notas relevantes para la evaluación…" />
      </section>

      <section className="tarjeta">
        <h2><History size={18} aria-hidden="true" /> Historial de versiones</h2>
        {versiones.length === 0 ? (
          <p className="suave">Todavía no hay versiones guardadas.</p>
        ) : (
          <ul className="lista">
            {versiones.map((v) => (
              <li key={v.ficha_id}>
                <strong>v{v.version}</strong> <span className="suave">· {fechaHora(v.created_at)}</span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </>
  );
}
