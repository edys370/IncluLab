import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { CheckCircle2, Plus, Power } from "lucide-react";
import { api } from "../api";
import { useAuth } from "../auth";
import { useToast } from "../components/Toast";
import { fechaCorta } from "../format";
import { Registro, txt } from "../components/Datos";
import Modal from "../components/Modal";
import FilasClaveValor, { paresAObjeto, type Par } from "../components/FilasClaveValor";
import { ErrorMsg, Vacio } from "../components/Estado";

type Escenario = { escenario_id: string; nombre: string; duracion_seg: number; instrucciones: Record<string, unknown>; activo: boolean };
type Version = { id: string; tipo: string; version: number; datos: Record<string, unknown>; created_at: string; activo: boolean };
type Cif = { codigo: string; descripcion: string; dominio: string };

const TIPOS: Record<string, string> = {
  pregunta: "Preguntas de la entrevista",
  rubrica: "Rúbricas",
  escenario: "Escenarios",
  puesto: "Puestos",
  ajuste: "Ajustes razonables",
  peso: "Pesos de compatibilidad",
  esquema_ficha: "Estructura de la ficha",
};

const VACIO: Par[] = [{ clave: "", valor: "" }];

export default function Contenido() {
  const { usuario } = useAuth();
  const esAdmin = usuario?.rol === "admin";
  const [tab, setTab] = useState<"escenarios" | "versiones" | "cif">("escenarios");

  return (
    <>
      <header className="cabecera">
        <div>
          <h1>Consola de contenido</h1>
          <p className="suave">Escenarios, preguntas, rúbricas y catálogo de la ficha. Cada cambio queda con su versión.</p>
        </div>
      </header>

      <div className="vista-toggle" role="tablist" aria-label="Secciones" style={{ marginBottom: 18 }}>
        {(
          [
            ["escenarios", "Escenarios"],
            ["versiones", "Versiones de contenido"],
            ["cif", "Catálogo de la ficha"],
          ] as const
        ).map(([id, texto]) => (
          <button key={id} type="button" role="tab" aria-selected={tab === id} aria-pressed={tab === id} onClick={() => setTab(id)}>
            {texto}
          </button>
        ))}
      </div>

      {tab === "escenarios" && <Escenarios />}
      {tab === "versiones" && <Versiones esAdmin={esAdmin} />}
      {tab === "cif" && <CatalogoCif />}
    </>
  );
}

/* ---------------- Escenarios ---------------- */
function Escenarios() {
  const { avisar } = useToast();
  const [lista, setLista] = useState<Escenario[] | null>(null);
  const [error, setError] = useState("");
  const [nuevo, setNuevo] = useState(false);

  const cargar = useCallback(async () => {
    setError("");
    try {
      setLista(await api<Escenario[]>("/estaciones/escenarios"));
    } catch (e) {
      setError(e instanceof Error ? e.message : "No se pudieron cargar los escenarios");
    }
  }, []);
  useEffect(() => {
    cargar();
  }, [cargar]);

  async function alternar(e: Escenario) {
    try {
      await api(`/estaciones/escenarios/${e.escenario_id}`, { method: "PATCH", body: { activo: !e.activo } });
      avisar("ok", e.activo ? "Escenario desactivado." : "Escenario activado.");
      await cargar();
    } catch (err) {
      avisar("error", err instanceof Error ? err.message : "No se pudo actualizar");
    }
  }

  return (
    <section className="tarjeta">
      <div className="cabecera" style={{ marginBottom: 14 }}>
        <h2 style={{ margin: 0 }}>Escenarios de estación</h2>
        <button className="btn btn-primario" onClick={() => setNuevo(true)}>
          <Plus size={16} aria-hidden="true" /> Nuevo escenario
        </button>
      </div>
      {error && <ErrorMsg mensaje={error} onReintentar={cargar} />}
      {lista && lista.length === 0 && <Vacio titulo="Aún no hay escenarios" texto="Crea el primero para poder asignarlo a una estación." />}
      {lista && lista.length > 0 && (
        <ul className="rejilla-puestos">
          {lista.map((e) => (
            <li key={e.escenario_id} className="puesto">
              <div className="puesto-cab">
                <h3>{e.nombre}</h3>
                <span className={`badge ${e.activo ? "b-verde" : "b-gris"}`}>{e.activo ? "Activo" : "Inactivo"}</span>
              </div>
              <p className="suave">{typeof e.instrucciones?.texto === "string" ? e.instrucciones.texto : txt(e.instrucciones)}</p>
              <div className="puesto-pie">
                <span className="suave">{Math.max(1, Math.round(e.duracion_seg / 60))} min</span>
                <button className="btn btn-pequeno btn-fantasma" onClick={() => alternar(e)}>
                  <Power size={14} aria-hidden="true" /> {e.activo ? "Desactivar" : "Activar"}
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
      {nuevo && (
        <FormEscenario
          onClose={() => setNuevo(false)}
          onListo={async () => {
            setNuevo(false);
            avisar("ok", "Escenario creado.");
            await cargar();
          }}
        />
      )}
    </section>
  );
}

function FormEscenario({ onClose, onListo }: { onClose: () => void; onListo: () => void }) {
  const [nombre, setNombre] = useState("");
  const [minutos, setMinutos] = useState("5");
  const [texto, setTexto] = useState("");
  const [seguridad, setSeguridad] = useState("");
  const [mediciones, setMediciones] = useState<Par[]>(VACIO);
  const [error, setError] = useState("");

  async function enviar(e: FormEvent) {
    e.preventDefault();
    setError("");
    try {
      await api("/estaciones/escenarios", {
        method: "POST",
        body: {
          nombre: nombre.trim(),
          duracion_seg: Math.max(10, Math.round(Number(minutos) * 60)),
          instrucciones: { texto: texto.trim() },
          mediciones: paresAObjeto(mediciones),
          reglas_seguridad: seguridad.trim() ? { texto: seguridad.trim() } : null,
          activo: true,
        },
      });
      onListo();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo crear el escenario");
    }
  }

  return (
    <Modal titulo="Nuevo escenario" onClose={onClose}>
      <form onSubmit={enviar}>
        {error && <div className="alerta alerta-error" role="alert">{error}</div>}
        <label htmlFor="e-nombre">Nombre</label>
        <input id="e-nombre" type="text" required value={nombre} onChange={(e) => setNombre(e.target.value)} placeholder="Ej.: Clasificar piezas por color" />
        <label htmlFor="e-min">Duración (minutos)</label>
        <input id="e-min" type="number" min={1} required value={minutos} onChange={(e) => setMinutos(e.target.value)} />
        <label htmlFor="e-txt">Instrucciones para la persona</label>
        <textarea id="e-txt" className="area" rows={3} required value={texto} onChange={(e) => setTexto(e.target.value)} />
        <label htmlFor="e-seg">Reglas de seguridad (opcional)</label>
        <textarea id="e-seg" className="area" rows={2} value={seguridad} onChange={(e) => setSeguridad(e.target.value)} />
        <FilasClaveValor titulo="Qué se mide" pares={mediciones} onChange={setMediciones} etiquetaClave="Medición" etiquetaValor="Unidad o descripción" />
        <div className="modal-pie">
          <button type="button" className="btn btn-fantasma" onClick={onClose}>Cancelar</button>
          <button type="submit" className="btn btn-primario" disabled={!nombre.trim() || !texto.trim()}>Crear escenario</button>
        </div>
      </form>
    </Modal>
  );
}

/* ---------------- Versiones de contenido ---------------- */
function Versiones({ esAdmin }: { esAdmin: boolean }) {
  const { avisar } = useToast();
  const [lista, setLista] = useState<Version[] | null>(null);
  const [tipo, setTipo] = useState("");
  const [error, setError] = useState("");
  const [nuevo, setNuevo] = useState(false);

  const cargar = useCallback(async () => {
    setError("");
    try {
      setLista(await api<Version[]>(`/admin/contenido${tipo ? `?tipo=${tipo}` : ""}`));
    } catch (e) {
      setError(e instanceof Error ? e.message : "No se pudo cargar el contenido");
    }
  }, [tipo]);
  useEffect(() => {
    cargar();
  }, [cargar]);

  async function activar(v: Version) {
    try {
      await api(`/admin/contenido/${v.id}/activar`, { method: "POST" });
      avisar("ok", `Versión ${v.version} activada.`);
      await cargar();
    } catch (e) {
      avisar("error", e instanceof Error ? e.message : "No se pudo activar");
    }
  }

  const grupos = useMemo(() => {
    const g: Record<string, Version[]> = {};
    (lista ?? []).forEach((v) => (g[v.tipo] = [...(g[v.tipo] ?? []), v]));
    return g;
  }, [lista]);

  return (
    <section className="tarjeta">
      <div className="filtros">
        <div>
          <label htmlFor="c-tipo" className="solo-lector">Tipo de contenido</label>
          <select id="c-tipo" value={tipo} onChange={(e) => setTipo(e.target.value)}>
            <option value="">Todos los tipos</option>
            {Object.entries(TIPOS).map(([k, v]) => (
              <option key={k} value={k}>{v}</option>
            ))}
          </select>
        </div>
        {esAdmin && (
          <button className="btn btn-primario" onClick={() => setNuevo(true)}>
            <Plus size={16} aria-hidden="true" /> Nueva versión
          </button>
        )}
      </div>
      {error && <ErrorMsg mensaje={error} onReintentar={cargar} />}
      {lista && lista.length === 0 && <Vacio titulo="Todavía no hay versiones" texto={esAdmin ? "Crea la primera con «Nueva versión»." : "Administración aún no ha publicado contenido."} />}
      {Object.entries(grupos).map(([t, vs]) => (
        <div key={t} style={{ marginBottom: 20 }}>
          <h2>{TIPOS[t] ?? t}</h2>
          <ul className="lista">
            {vs.map((v) => (
              <li key={v.id} style={{ padding: "12px 4px" }}>
                <div className="fila-form">
                  <strong>Versión {v.version}</strong>
                  <span className="suave">{fechaCorta(v.created_at)}</span>
                  {v.activo ? (
                    <span className="badge b-verde"><CheckCircle2 size={12} aria-hidden="true" /> En uso</span>
                  ) : esAdmin ? (
                    <button className="btn btn-pequeno btn-fantasma" onClick={() => activar(v)}>Usar esta versión</button>
                  ) : (
                    <span className="badge b-gris">Anterior</span>
                  )}
                </div>
                <Registro datos={v.datos} />
              </li>
            ))}
          </ul>
        </div>
      ))}
      {nuevo && (
        <FormVersion
          onClose={() => setNuevo(false)}
          onListo={async () => {
            setNuevo(false);
            avisar("ok", "Nueva versión guardada.");
            await cargar();
          }}
        />
      )}
    </section>
  );
}

function FormVersion({ onClose, onListo }: { onClose: () => void; onListo: () => void }) {
  const [tipo, setTipo] = useState("pregunta");
  const [datos, setDatos] = useState<Par[]>(VACIO);
  const [activo, setActivo] = useState(false);
  const [error, setError] = useState("");

  async function enviar(e: FormEvent) {
    e.preventDefault();
    setError("");
    try {
      await api("/admin/contenido", { method: "POST", body: { tipo, datos: paresAObjeto(datos), activo } });
      onListo();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo guardar");
    }
  }

  return (
    <Modal titulo="Nueva versión de contenido" onClose={onClose}>
      <form onSubmit={enviar}>
        {error && <div className="alerta alerta-error" role="alert">{error}</div>}
        <label htmlFor="v-tipo">Tipo de contenido</label>
        <select id="v-tipo" value={tipo} onChange={(e) => setTipo(e.target.value)}>
          {Object.entries(TIPOS).map(([k, v]) => (
            <option key={k} value={k}>{v}</option>
          ))}
        </select>
        <FilasClaveValor titulo="Contenido" pares={datos} onChange={setDatos} etiquetaClave="Campo" etiquetaValor="Contenido" ayuda="Cada fila es un campo del contenido. Se numera sola como una versión nueva." />
        <label className="opcion">
          <input type="checkbox" checked={activo} onChange={(e) => setActivo(e.target.checked)} />
          Usar esta versión desde ahora
        </label>
        <div className="modal-pie">
          <button type="button" className="btn btn-fantasma" onClick={onClose}>Cancelar</button>
          <button type="submit" className="btn btn-primario" disabled={!datos.some((d) => d.clave.trim())}>Guardar versión</button>
        </div>
      </form>
    </Modal>
  );
}

/* ---------------- Catálogo de la ficha ---------------- */
function CatalogoCif() {
  const { avisar } = useToast();
  const [lista, setLista] = useState<Cif[] | null>(null);
  const [buscar, setBuscar] = useState("");
  const [codigo, setCodigo] = useState("");
  const [descripcion, setDescripcion] = useState("");
  const [dominio, setDominio] = useState("");
  const [error, setError] = useState("");

  const cargar = useCallback(async () => {
    try {
      setLista(await api<Cif[]>("/cif/esquema"));
    } catch (e) {
      setError(e instanceof Error ? e.message : "No se pudo cargar el catálogo");
    }
  }, []);
  useEffect(() => {
    cargar();
  }, [cargar]);

  async function agregar(e: FormEvent) {
    e.preventDefault();
    try {
      await api("/cif/codigos", { method: "POST", body: { codigo: codigo.trim(), descripcion: descripcion.trim(), dominio: dominio.trim() } });
      avisar("ok", "Código agregado. Ya aparece al llenar una ficha.");
      setCodigo("");
      setDescripcion("");
      setDominio("");
      await cargar();
    } catch (err) {
      avisar("error", err instanceof Error ? err.message : "No se pudo agregar el código");
    }
  }

  const visibles = (lista ?? []).filter((c) => `${c.codigo} ${c.descripcion} ${c.dominio}`.toLowerCase().includes(buscar.trim().toLowerCase()));

  return (
    <div className="rejilla-2">
      <section className="tarjeta">
        <h2>Agregar un código</h2>
        <form onSubmit={agregar}>
          <label htmlFor="k-cod">Código</label>
          <input id="k-cod" type="text" required value={codigo} onChange={(e) => setCodigo(e.target.value)} placeholder="Ej.: d450" />
          <label htmlFor="k-desc">Descripción</label>
          <input id="k-desc" type="text" required value={descripcion} onChange={(e) => setDescripcion(e.target.value)} placeholder="Ej.: Andar" />
          <label htmlFor="k-dom">Dominio</label>
          <input id="k-dom" type="text" required value={dominio} onChange={(e) => setDominio(e.target.value)} placeholder="Ej.: Movilidad" />
          {error && <div className="alerta alerta-error" role="alert" style={{ marginTop: 12 }}>{error}</div>}
          <button type="submit" className="btn btn-primario" style={{ marginTop: 18 }} disabled={!codigo.trim() || !descripcion.trim() || !dominio.trim()}>
            <Plus size={16} aria-hidden="true" /> Agregar al catálogo
          </button>
        </form>
      </section>
      <section className="tarjeta">
        <h2>Códigos disponibles {lista && <span className="suave">({lista.length})</span>}</h2>
        <label htmlFor="k-buscar" className="solo-lector">Buscar código</label>
        <input id="k-buscar" type="search" placeholder="Buscar por código o descripción" value={buscar} onChange={(e) => setBuscar(e.target.value)} />
        <ul className="lista" style={{ maxHeight: 340, overflowY: "auto", marginTop: 10 }}>
          {visibles.slice(0, 80).map((c) => (
            <li key={c.codigo} style={{ padding: "8px 4px", display: "flex", gap: 10 }}>
              <span className="codigo">{c.codigo}</span>
              <span>{c.descripcion}</span>
              <span className="suave" style={{ marginLeft: "auto" }}>{c.dominio}</span>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
