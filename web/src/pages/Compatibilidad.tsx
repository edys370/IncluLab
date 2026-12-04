import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Calculator, ChevronDown, Ban } from "lucide-react";
import { api } from "../api";
import type { Puesto } from "../types";
import { ListaObjetos, Registro } from "../components/Datos";
import Modal from "../components/Modal";
import { Cargando, ErrorMsg, Vacio } from "../components/Estado";

type Item = {
  compatibilidad_id: string;
  puesto_id: string;
  puesto_nombre: string;
  puntaje: number;
  con_ajustes: boolean;
  desglose: Record<string, unknown>;
  brechas: Record<string, unknown>[];
  ajustes_sugeridos: Record<string, unknown>[];
  motivo_descarte: string | null;
};
type Grupo = { puesto_id: string; nombre: string; sin?: Item; con?: Item };

function clasePuntaje(p: number): string {
  return p >= 75 ? "b-verde" : p >= 50 ? "b-ambar" : "b-rojo";
}

export default function Compatibilidad() {
  const { id = "" } = useParams();
  const [items, setItems] = useState<Item[] | null>(null);
  const [error, setError] = useState("");
  const [aviso, setAviso] = useState<{ tipo: "ok" | "error"; texto: string } | null>(null);
  const [calculando, setCalculando] = useState(false);
  const [abierto, setAbierto] = useState<string | null>(null);
  const [descartar, setDescartar] = useState<Item | null>(null);
  const [motivo, setMotivo] = useState("");

  const cargar = useCallback(async () => {
    setError("");
    try {
      setItems(await api<Item[]>(`/compatibilidad/${id}`));
    } catch (e) {
      setError(e instanceof Error ? e.message : "No se pudo cargar el ranking");
    }
  }, [id]);

  useEffect(() => {
    cargar();
  }, [cargar]);

  const grupos = useMemo<Grupo[]>(() => {
    const mapa = new Map<string, Grupo>();
    for (const it of items ?? []) {
      const g: Grupo = mapa.get(it.puesto_id) ?? { puesto_id: it.puesto_id, nombre: it.puesto_nombre };
      if (it.con_ajustes) g.con = it;
      else g.sin = it;
      mapa.set(it.puesto_id, g);
    }
    const mejor = (g: Grupo) => Math.max(g.con?.puntaje ?? 0, g.sin?.puntaje ?? 0);
    return [...mapa.values()].sort((a, b) => mejor(b) - mejor(a));
  }, [items]);

  async function calcular() {
    setCalculando(true);
    setAviso(null);
    try {
      const perfil = await api<{ perfil_id: string; aprobado: boolean }>(`/perfiles/${id}`);
      if (!perfil.aprobado) {
        setAviso({ tipo: "error", texto: "Aprueba el perfil antes de calcular la compatibilidad." });
        return;
      }
      const puestos = await api<Puesto[]>("/puestos");
      if (puestos.length === 0) {
        setAviso({ tipo: "error", texto: "El catálogo de puestos está vacío." });
        return;
      }
      for (const p of puestos) {
        for (const con of [false, true]) {
          await api("/compatibilidad/calcular", {
            method: "POST",
            body: { perfil_id: perfil.perfil_id, puesto_id: p.id, con_ajustes: con },
          });
        }
      }
      setAviso({ tipo: "ok", texto: `Compatibilidad calculada para ${puestos.length} puestos.` });
      await cargar();
    } catch (e) {
      setAviso({ tipo: "error", texto: e instanceof Error ? e.message : "No se pudo calcular" });
    } finally {
      setCalculando(false);
    }
  }

  async function confirmarDescarte(e: FormEvent) {
    e.preventDefault();
    if (!descartar) return;
    try {
      await api(`/compatibilidad/${descartar.compatibilidad_id}/descartar`, {
        method: "POST",
        body: { motivo: motivo.trim() },
      });
      setDescartar(null);
      setMotivo("");
      setAviso({ tipo: "ok", texto: "Puesto descartado. El motivo quedó guardado." });
      await cargar();
    } catch (err) {
      setAviso({ tipo: "error", texto: err instanceof Error ? err.message : "No se pudo descartar" });
      setDescartar(null);
    }
  }

  return (
    <>
      <Link to={`/casos/${id}`} className="volver">
        <ArrowLeft size={16} aria-hidden="true" /> Volver al caso
      </Link>
      <header className="cabecera">
        <div>
          <h1>Compatibilidad laboral</h1>
          <p className="suave">
            Puntaje de 0 a 100 sin y con ajustes razonables. Solo cuentan el funcionamiento y las demandas del puesto:
            no se usan edad, sexo, tipo de discapacidad ni etnia.
          </p>
        </div>
        <button className="btn btn-primario" onClick={calcular} disabled={calculando}>
          <Calculator size={16} aria-hidden="true" /> {calculando ? "Calculando..." : "Calcular para todos los puestos"}
        </button>
      </header>

      <div aria-live="polite">
        {aviso && <div className={`alerta ${aviso.tipo === "ok" ? "alerta-ok" : "alerta-error"}`}>{aviso.texto}</div>}
      </div>

      {error && <ErrorMsg mensaje={error} onReintentar={cargar} />}
      {!items && !error && <Cargando texto="Cargando ranking..." />}

      {items && grupos.length === 0 && (
        <section className="tarjeta">
          <Vacio titulo="Aún no hay resultados" texto="Aprueba el perfil y pulsa «Calcular para todos los puestos»." />
        </section>
      )}

      {grupos.length > 0 && (
        <ol className="ranking">
          {grupos.map((g, i) => {
            const principal = g.con ?? g.sin!;
            const descartado = !!(g.con?.motivo_descarte || g.sin?.motivo_descarte);
            const abierta = abierto === g.puesto_id;
            return (
              <li key={g.puesto_id} className={`tarjeta ranking-item ${descartado ? "descartado" : ""}`}>
                <div className="ranking-cab">
                  <span className="ranking-pos" aria-hidden="true">
                    {i + 1}
                  </span>
                  <div className="ranking-titulo">
                    <h2>{g.nombre}</h2>
                    {descartado && (
                      <p className="suave">Descartado: {g.con?.motivo_descarte ?? g.sin?.motivo_descarte}</p>
                    )}
                  </div>
                  <div className="ranking-puntajes">
                    {g.sin && (
                      <span className={`badge ${clasePuntaje(g.sin.puntaje)}`} title="Sin ajustes razonables">
                        Sin ajustes: {g.sin.puntaje}
                      </span>
                    )}
                    {g.con && (
                      <span className={`badge ${clasePuntaje(g.con.puntaje)}`} title="Con ajustes razonables">
                        Con ajustes: {g.con.puntaje}
                      </span>
                    )}
                  </div>
                </div>
                <span className="barra-pista" aria-hidden="true">
                  <span className="barra-relleno" style={{ width: `${principal.puntaje}%` }} />
                </span>
                <div className="acciones-fila">
                  <button
                    className="btn btn-fantasma btn-pequeno"
                    aria-expanded={abierta}
                    aria-controls={`det-${g.puesto_id}`}
                    onClick={() => setAbierto(abierta ? null : g.puesto_id)}
                  >
                    <ChevronDown size={14} aria-hidden="true" className={abierta ? "gira" : ""} /> Ver explicación
                  </button>
                  {!descartado && (
                    <button className="btn btn-peligro btn-pequeno" onClick={() => setDescartar(principal)}>
                      <Ban size={14} aria-hidden="true" /> Descartar
                    </button>
                  )}
                </div>
                {abierta && (
                  <div id={`det-${g.puesto_id}`} className="detalle-comp">
                    <h3>Desglose por dimensión</h3>
                    <Registro datos={principal.desglose} />
                    <h3>Brechas</h3>
                    <ListaObjetos items={principal.brechas} vacio="Sin brechas." />
                    <h3>Ajustes razonables sugeridos</h3>
                    <ListaObjetos items={principal.ajustes_sugeridos} vacio="Sin ajuste conocido." />
                  </div>
                )}
              </li>
            );
          })}
        </ol>
      )}

      {descartar && (
        <Modal titulo={`Descartar «${descartar.puesto_nombre}»`} onClose={() => setDescartar(null)}>
          <form onSubmit={confirmarDescarte}>
            <label htmlFor="motivo">Motivo del descarte</label>
            <input id="motivo" type="text" required value={motivo} onChange={(e) => setMotivo(e.target.value)} />
            <p className="suave nota">El motivo queda guardado y visible en el informe interno.</p>
            <div className="modal-pie">
              <button type="button" className="btn btn-fantasma" onClick={() => setDescartar(null)}>
                Cancelar
              </button>
              <button type="submit" className="btn btn-peligro" disabled={!motivo.trim()}>
                Descartar
              </button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
