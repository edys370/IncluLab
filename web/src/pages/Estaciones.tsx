import { useCallback, useEffect, useState, type FormEvent } from "react";
import { OctagonX, Play, Plus, PencilLine, Trash2 } from "lucide-react";
import { api } from "../api";
import { hace } from "../format";
import type { Caso, Estacion } from "../types";
import Modal from "../components/Modal";
import { Cargando, ErrorMsg, Vacio } from "../components/Estado";

type Fila = { clave: string; valor: string };
type Escenario = { escenario_id: string; nombre: string; duracion_seg: number; activo: boolean };

export default function Estaciones() {
  const [estaciones, setEstaciones] = useState<Estacion[] | null>(null);
  const [casos, setCasos] = useState<Caso[]>([]);
  const [escenarios, setEscenarios] = useState<Escenario[]>([]);
  const [error, setError] = useState("");
  const [aviso, setAviso] = useState<{ tipo: "ok" | "error"; texto: string } | null>(null);
  const [ejecuciones, setEjecuciones] = useState<Record<string, string>>({});

  const [asignar, setAsignar] = useState<Estacion | null>(null);
  const [casoId, setCasoId] = useState("");
  const [escenarioId, setEscenarioId] = useState("");
  const [video, setVideo] = useState(false);

  const [manual, setManual] = useState<Estacion | null>(null);
  const [ejecucionId, setEjecucionId] = useState("");
  const [filas, setFilas] = useState<Fila[]>([{ clave: "", valor: "" }]);

  const [parada, setParada] = useState<Estacion | null>(null);

  const cargar = useCallback(async () => {
    setError("");
    try {
      setEstaciones(await api<Estacion[]>("/estaciones"));
    } catch (e) {
      setError(e instanceof Error ? e.message : "No se pudieron cargar las estaciones");
    }
  }, []);

  useEffect(() => {
    cargar();
    api<{ items: Caso[] }>("/casos?size=100")
      .then((d) => setCasos(d.items))
      .catch(() => undefined);
    api<Escenario[]>("/estaciones/escenarios")
      .then((d) => setEscenarios(d.filter((x) => x.activo)))
      .catch(() => undefined);
  }, [cargar]);

  const enLinea = (e: Estacion) => e.estado === "online";

  async function confirmarAsignar(ev: FormEvent) {
    ev.preventDefault();
    if (!asignar) return;
    try {
      const r = await api<{ ejecucion_id: string; estado: string }>(`/estaciones/${asignar.id}/escenario/asignar`, {
        method: "POST",
        body: { caso_id: casoId, escenario_id: escenarioId.trim(), consentimiento_video: video },
      });
      setEjecuciones((p) => ({ ...p, [asignar.id]: r.ejecucion_id }));
      setAviso({ tipo: "ok", texto: `Escenario asignado a ${asignar.nombre}.` });
      setAsignar(null);
      setEscenarioId("");
      setVideo(false);
    } catch (e) {
      setAviso({ tipo: "error", texto: e instanceof Error ? e.message : "No se pudo asignar el escenario" });
      setAsignar(null);
    }
  }

  async function confirmarParada() {
    if (!parada) return;
    try {
      await api(`/estaciones/${parada.id}/parada`, { method: "POST" });
      setAviso({ tipo: "ok", texto: `Parada enviada a ${parada.nombre}.` });
    } catch (e) {
      setAviso({ tipo: "error", texto: e instanceof Error ? e.message : "No se pudo detener la estación" });
    }
    setParada(null);
  }

  async function guardarManual(ev: FormEvent) {
    ev.preventDefault();
    if (!manual) return;
    const mediciones: Record<string, string | number> = {};
    for (const f of filas) {
      const k = f.clave.trim();
      if (!k) continue;
      const n = Number(f.valor.replace(",", "."));
      mediciones[k] = f.valor.trim() !== "" && !Number.isNaN(n) ? n : f.valor;
    }
    try {
      await api(`/estaciones/${manual.id}/mediciones`, {
        method: "POST",
        body: { ejecucion_id: ejecucionId.trim(), mediciones },
      });
      setAviso({ tipo: "ok", texto: "Mediciones guardadas." });
      setManual(null);
      setFilas([{ clave: "", valor: "" }]);
    } catch (e) {
      setAviso({ tipo: "error", texto: e instanceof Error ? e.message : "No se pudieron guardar las mediciones" });
    }
  }

  return (
    <>
      <header className="cabecera">
        <div>
          <h1>Estaciones</h1>
          <p className="suave">Estaciones prácticas del laboratorio. Si una no está disponible, registra las mediciones a mano.</p>
        </div>
        <button className="btn btn-fantasma" onClick={cargar}>
          Actualizar
        </button>
      </header>

      <div aria-live="polite">
        {aviso && <div className={`alerta ${aviso.tipo === "ok" ? "alerta-ok" : "alerta-error"}`}>{aviso.texto}</div>}
      </div>

      {error && <ErrorMsg mensaje={error} onReintentar={cargar} />}
      {!estaciones && !error && <Cargando texto="Cargando estaciones..." />}
      {estaciones && estaciones.length === 0 && (
        <section className="tarjeta">
          <Vacio titulo="Ninguna estación registrada" texto="Cuando una estación del laboratorio se conecte, aparecerá aquí." />
        </section>
      )}

      {estaciones && estaciones.length > 0 && (
        <ul className="rejilla-puestos">
          {estaciones.map((e) => (
            <li key={e.id} className="puesto">
              <div className="puesto-cab">
                <h2>{e.nombre}</h2>
                <span className={`badge ${enLinea(e) ? "b-verde" : "b-gris"}`}>{enLinea(e) ? "En línea" : "Sin conexión"}</span>
              </div>
              <p className="suave">
                Última conexión: {e.ultimo_heartbeat ? hace(e.ultimo_heartbeat) : "sin registro"}
              </p>
              <div className="acciones-fila">
                <button
                  className="btn btn-primario btn-pequeno"
                  onClick={() => {
                    setCasoId(casos[0]?.id ?? "");
                    setEscenarioId(escenarios[0]?.escenario_id ?? "");
                    setAsignar(e);
                  }}
                >
                  <Play size={14} aria-hidden="true" /> Asignar escenario
                </button>
                <button
                  className="btn btn-fantasma btn-pequeno"
                  onClick={() => {
                    setEjecucionId(ejecuciones[e.id] ?? "");
                    setManual(e);
                  }}
                >
                  <PencilLine size={14} aria-hidden="true" /> Registro manual
                </button>
                <button className="btn btn-peligro btn-pequeno" onClick={() => setParada(e)}>
                  <OctagonX size={14} aria-hidden="true" /> Parada
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}

      {asignar && (
        <Modal titulo={`Asignar escenario · ${asignar.nombre}`} onClose={() => setAsignar(null)}>
          <form onSubmit={confirmarAsignar}>
            <label htmlFor="caso">Caso</label>
            <select id="caso" value={casoId} onChange={(e) => setCasoId(e.target.value)} required>
              {casos.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.codigo_seudonimo}
                </option>
              ))}
            </select>
            <label htmlFor="escenario">Escenario</label>
            {escenarios.length > 0 ? (
              <select id="escenario" value={escenarioId} onChange={(e) => setEscenarioId(e.target.value)} required>
                {escenarios.map((x) => (
                  <option key={x.escenario_id} value={x.escenario_id}>
                    {x.nombre} · {Math.round(x.duracion_seg / 60)} min
                  </option>
                ))}
              </select>
            ) : (
              <input id="escenario" type="text" required value={escenarioId} onChange={(e) => setEscenarioId(e.target.value)} />
            )}
            <p className="suave nota">Escenario práctico definido por INCLULAB que la persona va a realizar.</p>
            <label className="opcion">
              <input type="checkbox" checked={video} onChange={(e) => setVideo(e.target.checked)} />
              La persona consintió guardar el video (por defecto solo se guardan mediciones)
            </label>
            <div className="modal-pie">
              <button type="button" className="btn btn-fantasma" onClick={() => setAsignar(null)}>
                Cancelar
              </button>
              <button type="submit" className="btn btn-primario" disabled={!casoId || !escenarioId.trim()}>
                Iniciar escenario
              </button>
            </div>
          </form>
        </Modal>
      )}

      {manual && (
        <Modal titulo={`Registro manual · ${manual.nombre}`} onClose={() => setManual(null)}>
          <form onSubmit={guardarManual}>
            <label htmlFor="ejec">Código de la ejecución</label>
            <input id="ejec" type="text" required value={ejecucionId} onChange={(e) => setEjecucionId(e.target.value)} />
            <fieldset>
              <legend>Mediciones y observaciones</legend>
              {filas.map((f, i) => (
                <div key={i} className="fila-form">
                  <input
                    aria-label={`Nombre de la medición ${i + 1}`}
                    placeholder="Ej.: tiempo_segundos"
                    value={f.clave}
                    onChange={(e) => setFilas(filas.map((x, j) => (j === i ? { ...x, clave: e.target.value } : x)))}
                  />
                  <input
                    aria-label={`Valor de la medición ${i + 1}`}
                    placeholder="Valor"
                    value={f.valor}
                    onChange={(e) => setFilas(filas.map((x, j) => (j === i ? { ...x, valor: e.target.value } : x)))}
                  />
                  <button
                    type="button"
                    className="icono"
                    aria-label={`Quitar medición ${i + 1}`}
                    onClick={() => setFilas(filas.length > 1 ? filas.filter((_, j) => j !== i) : filas)}
                  >
                    <Trash2 size={16} aria-hidden="true" />
                  </button>
                </div>
              ))}
              <button type="button" className="btn btn-fantasma btn-pequeno" onClick={() => setFilas([...filas, { clave: "", valor: "" }])}>
                <Plus size={14} aria-hidden="true" /> Agregar medición
              </button>
            </fieldset>
            <div className="modal-pie">
              <button type="button" className="btn btn-fantasma" onClick={() => setManual(null)}>
                Cancelar
              </button>
              <button type="submit" className="btn btn-primario" disabled={!ejecucionId.trim()}>
                Guardar
              </button>
            </div>
          </form>
        </Modal>
      )}

      {parada && (
        <Modal titulo="Parada de emergencia" onClose={() => setParada(null)}>
          <p>
            Se detendrá de inmediato el escenario en <strong>{parada.nombre}</strong>.
          </p>
          <div className="modal-pie">
            <button className="btn btn-fantasma" onClick={() => setParada(null)}>
              Cancelar
            </button>
            <button className="btn btn-peligro" onClick={confirmarParada}>
              <OctagonX size={16} aria-hidden="true" /> Detener ahora
            </button>
          </div>
        </Modal>
      )}
    </>
  );
}
