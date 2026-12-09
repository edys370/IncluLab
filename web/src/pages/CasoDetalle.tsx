import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, BarChart3, Check, ChevronRight, ClipboardList, FileSignature, FileText, MessageSquare, Repeat, ShieldOff, UserRound } from "lucide-react";
import { api } from "../api";
import { useAuth } from "../auth";
import { fechaHora } from "../format";
import { FLUJO, REVOCADO, SIGUIENTE, type CasoDetalle as Detalle } from "../types";
import Badge from "../components/Badge";
import Modal from "../components/Modal";
import { Cargando, ErrorMsg } from "../components/Estado";

export default function CasoDetalle() {
  const { id } = useParams();
  const { usuario } = useAuth();
  const puedeReasignar = usuario?.rol === "coordinador" || usuario?.rol === "admin";
  const [caso, setCaso] = useState<Detalle | null>(null);
  const [error, setError] = useState("");
  const [aviso, setAviso] = useState<{ tipo: "ok" | "error"; texto: string } | null>(null);
  const [trabajando, setTrabajando] = useState(false);
  const [consentimiento, setConsentimiento] = useState(false);
  const [revocar, setRevocar] = useState(false);
  const [reasignar, setReasignar] = useState(false);

  const cargar = useCallback(async () => {
    setError("");
    try {
      setCaso(await api<Detalle>(`/casos/${id}`));
    } catch (e) {
      setError(e instanceof Error ? e.message : "No se pudo cargar el caso");
    }
  }, [id]);

  useEffect(() => {
    cargar();
  }, [cargar]);

  async function avanzar(destino: string) {
    setAviso(null);
    setTrabajando(true);
    try {
      await api(`/casos/${id}/estado`, { method: "PATCH", body: { estado_destino: destino } });
      setAviso({ tipo: "ok", texto: `Caso actualizado a "${destino}".` });
      await cargar();
    } catch (e) {
      setAviso({ tipo: "error", texto: e instanceof Error ? e.message : "No se pudo cambiar el estado" });
    } finally {
      setTrabajando(false);
    }
  }

  async function confirmarRevocar() {
    setRevocar(false);
    setAviso(null);
    setTrabajando(true);
    try {
      await api(`/casos/${id}/consentimiento/revocar`, { method: "POST" });
      setAviso({ tipo: "ok", texto: "Consentimiento revocado. El caso quedó bloqueado." });
      await cargar();
    } catch (e) {
      setAviso({ tipo: "error", texto: e instanceof Error ? e.message : "No se pudo revocar" });
    } finally {
      setTrabajando(false);
    }
  }

  if (error) return <ErrorMsg mensaje={error} onReintentar={cargar} />;
  if (!caso) return <Cargando texto="Cargando caso..." />;

  const revocado = caso.estado === REVOCADO;
  const idx = FLUJO.indexOf(caso.estado as (typeof FLUJO)[number]);
  const siguiente = SIGUIENTE[caso.estado];
  const puedeRevocar = !revocado && caso.estado !== "Registrado";
  const h = caso.ultimo_historial;

  return (
    <>
      <Link to="/casos" className="volver">
        <ArrowLeft size={16} aria-hidden="true" /> Volver a casos
      </Link>

      <header className="cabecera">
        <div>
          <h1>{caso.codigo_seudonimo}</h1>
          <p className="suave">Creado el {fechaHora(caso.created_at)}</p>
        </div>
        <Badge estado={caso.estado} />
      </header>

      <div aria-live="polite">
        {aviso && <div className={`alerta ${aviso.tipo === "ok" ? "alerta-ok" : "alerta-error"}`}>{aviso.texto}</div>}
      </div>

      <section className="tarjeta" aria-label="Avance del caso">
        <h2>Avance de la evaluación</h2>
        {revocado ? (
          <div className="alerta alerta-error">
            <ShieldOff size={18} aria-hidden="true" /> El consentimiento fue revocado: no se puede continuar con este
            caso y queda marcado para eliminación.
          </div>
        ) : (
          <ol className="pasos">
            {FLUJO.map((e, i) => {
              const clase = i < idx ? "hecho" : i === idx ? "actual" : "";
              return (
                <li key={e} className={`paso ${clase}`} aria-current={i === idx ? "step" : undefined}>
                  <span className="paso-num" aria-hidden="true">
                    {i < idx ? <Check size={14} /> : i + 1}
                  </span>
                  <span className="paso-texto">{e}</span>
                </li>
              );
            })}
          </ol>
        )}
      </section>

      <div className="rejilla-2">
        <section className="tarjeta">
          <h2>Acciones</h2>
          {revocado && <p className="suave">Este caso ya no admite acciones.</p>}
          {!revocado && (
            <nav className="modulos" aria-label="Módulos de la evaluación">
              <Link to={`/casos/${id}/ficha`} className="modulo">
                <ClipboardList size={20} aria-hidden="true" />
                <span>Ficha funcional (CIF)</span>
              </Link>
              <Link to={`/casos/${id}/entrevista`} className="modulo">
                <MessageSquare size={20} aria-hidden="true" />
                <span>Entrevista simulada</span>
              </Link>
              <Link to={`/casos/${id}/perfil`} className="modulo">
                <UserRound size={20} aria-hidden="true" />
                <span>Perfil funcional-laboral</span>
              </Link>
              <Link to={`/casos/${id}/compatibilidad`} className="modulo">
                <BarChart3 size={20} aria-hidden="true" />
                <span>Compatibilidad</span>
              </Link>
              <Link to={`/casos/${id}/informe`} className="modulo">
                <FileText size={20} aria-hidden="true" />
                <span>Informe</span>
              </Link>
            </nav>
          )}

          {caso.estado === "Registrado" && (
            <>
              <p className="suave">Antes de iniciar la evaluación se debe registrar el consentimiento informado.</p>
              <button className="btn btn-primario" onClick={() => setConsentimiento(true)} disabled={trabajando}>
                <FileSignature size={16} aria-hidden="true" /> Registrar consentimiento
              </button>
            </>
          )}

          {!revocado && caso.estado !== "Registrado" && siguiente && (
            <>
              <p className="suave">
                Siguiente paso: <strong>{siguiente}</strong>. Avanza cuando hayas confirmado que el paso actual está completo.
              </p>
              <button className="btn btn-primario" onClick={() => avanzar(siguiente)} disabled={trabajando}>
                Avanzar a "{siguiente}" <ChevronRight size={16} aria-hidden="true" />
              </button>
            </>
          )}

          {!revocado && caso.estado === "Entrega" && <p className="suave">La evaluación está completa.</p>}

          {puedeReasignar && !revocado && (
            <div className="acciones-fila">
              <button className="btn btn-fantasma" onClick={() => setReasignar(true)} disabled={trabajando}>
                <Repeat size={16} aria-hidden="true" /> Reasignar especialista
              </button>
            </div>
          )}

          {puedeRevocar && (
            <div className="zona-peligro">
              <button className="btn btn-peligro" onClick={() => setRevocar(true)} disabled={trabajando}>
                <ShieldOff size={16} aria-hidden="true" /> Revocar consentimiento
              </button>
            </div>
          )}
        </section>

        <section className="tarjeta">
          <h2>Último movimiento</h2>
          {h ? (
            <dl className="datos">
              <dt>De</dt>
              <dd>{h.estado_origen ?? "—"}</dd>
              <dt>A</dt>
              <dd>
                <Badge estado={h.estado_destino} />
              </dd>
              <dt>Fecha</dt>
              <dd>{fechaHora(h.timestamp)}</dd>
              {h.detalle && Object.keys(h.detalle).length > 0 && (
                <>
                  <dt>Detalle</dt>
                  <dd>
                    {Object.entries(h.detalle)
                      .map(([k, v]) => `${k}: ${String(v)}`)
                      .join(", ")}
                  </dd>
                </>
              )}
            </dl>
          ) : (
            <p className="suave">Sin movimientos registrados.</p>
          )}
        </section>
      </div>

      {consentimiento && (
        <FormConsentimiento
          casoId={caso.id}
          onClose={() => setConsentimiento(false)}
          onListo={async () => {
            setConsentimiento(false);
            setAviso({ tipo: "ok", texto: "Consentimiento registrado. El caso pasó a \"Con consentimiento\"." });
            await cargar();
          }}
        />
      )}

      {reasignar && (
        <FormReasignar
          casoId={caso.id}
          actual={caso.especialista_id}
          esAdmin={usuario?.rol === "admin"}
          onClose={() => setReasignar(false)}
          onListo={async () => {
            setReasignar(false);
            setAviso({ tipo: "ok", texto: "Caso reasignado. El cambio quedó en la auditoría." });
            await cargar();
          }}
        />
      )}

      {revocar && (
        <Modal titulo="Revocar consentimiento" onClose={() => setRevocar(false)}>
          <p>
            Se bloqueará todo uso del caso y quedará marcado para eliminación. Esta acción no se puede deshacer.
          </p>
          <div className="modal-pie">
            <button className="btn btn-fantasma" onClick={() => setRevocar(false)}>
              Cancelar
            </button>
            <button className="btn btn-peligro" onClick={confirmarRevocar}>
              Sí, revocar
            </button>
          </div>
        </Modal>
      )}
    </>
  );
}

type EspecialistaOpt = { id: string; email: string; rol: string; activo: boolean };

function FormReasignar({
  casoId,
  actual,
  esAdmin,
  onClose,
  onListo,
}: {
  casoId: string;
  actual: string | null;
  esAdmin: boolean;
  onClose: () => void;
  onListo: () => void;
}) {
  const [lista, setLista] = useState<EspecialistaOpt[]>([]);
  const [destino, setDestino] = useState("");
  const [motivo, setMotivo] = useState("");
  const [error, setError] = useState("");
  const [enviando, setEnviando] = useState(false);

  useEffect(() => {
    if (!esAdmin) return;
    api<EspecialistaOpt[]>("/admin/usuarios")
      .then((u) => {
        const esp = u.filter((x) => x.rol === "especialista" && x.activo && x.id !== actual);
        setLista(esp);
        setDestino(esp[0]?.id ?? "");
      })
      .catch(() => undefined);
  }, [esAdmin, actual]);

  async function enviar(e: FormEvent) {
    e.preventDefault();
    setError("");
    setEnviando(true);
    try {
      await api(`/casos/${casoId}/reasignar`, {
        method: "POST",
        body: { nuevo_especialista_id: destino.trim(), motivo: motivo.trim() },
      });
      onListo();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo reasignar");
      setEnviando(false);
    }
  }

  return (
    <Modal titulo="Reasignar especialista" onClose={onClose}>
      <form onSubmit={enviar}>
        {error && (
          <div className="alerta alerta-error" role="alert">
            {error}
          </div>
        )}
        <label htmlFor="destino">Nuevo especialista</label>
        {esAdmin && lista.length > 0 ? (
          <select id="destino" value={destino} onChange={(e) => setDestino(e.target.value)} required>
            {lista.map((u) => (
              <option key={u.id} value={u.id}>
                {u.email}
              </option>
            ))}
          </select>
        ) : (
          <>
            <input id="destino" required value={destino} onChange={(e) => setDestino(e.target.value)} />
            <p className="suave nota">Pega el identificador del especialista que recibirá el caso.</p>
          </>
        )}
        <label htmlFor="motivo">Motivo</label>
        <textarea id="motivo" required rows={3} value={motivo} onChange={(e) => setMotivo(e.target.value)} />
        <div className="modal-pie">
          <button type="button" className="btn btn-fantasma" onClick={onClose}>
            Cancelar
          </button>
          <button type="submit" className="btn btn-primario" disabled={enviando || !destino.trim() || !motivo.trim()}>
            {enviando ? "Guardando..." : "Reasignar"}
          </button>
        </div>
      </form>
    </Modal>
  );
}

function FormConsentimiento({
  casoId,
  onClose,
  onListo,
}: {
  casoId: string;
  onClose: () => void;
  onListo: () => void;
}) {
  const [version, setVersion] = useState("v1.0");
  const [tipo, setTipo] = useState("texto");
  const [por, setPor] = useState("persona");
  const [grabacion, setGrabacion] = useState(false);
  const [investigacion, setInvestigacion] = useState(false);
  const [error, setError] = useState("");
  const [enviando, setEnviando] = useState(false);

  async function enviar(e: FormEvent) {
    e.preventDefault();
    setError("");
    setEnviando(true);
    try {
      await api(`/casos/${casoId}/consentimiento`, {
        method: "POST",
        body: {
          version,
          tipo_documento: tipo,
          aceptado_por: por,
          alcance: { evaluacion: true, grabacion_audio_video: grabacion, investigacion },
        },
      });
      onListo();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo registrar");
      setEnviando(false);
    }
  }

  return (
    <Modal titulo="Consentimiento informado" onClose={onClose}>
      <form onSubmit={enviar}>
        {error && (
          <div className="alerta alerta-error" role="alert">
            {error}
          </div>
        )}
        <label htmlFor="version">Versión del documento</label>
        <input id="version" required value={version} onChange={(e) => setVersion(e.target.value)} />

        <label htmlFor="tipo">Formato presentado</label>
        <select id="tipo" value={tipo} onChange={(e) => setTipo(e.target.value)}>
          <option value="texto">Texto</option>
          <option value="lectura_facil">Lectura fácil</option>
          <option value="audio">Audio</option>
          <option value="video_lsec">Video con intérprete de LSEC</option>
        </select>

        <fieldset>
          <legend>Aceptado por</legend>
          <label className="opcion">
            <input type="radio" name="por" checked={por === "persona"} onChange={() => setPor("persona")} /> La persona
            evaluada
          </label>
          <label className="opcion">
            <input type="radio" name="por" checked={por === "representante"} onChange={() => setPor("representante")} />{" "}
            Su representante legal
          </label>
        </fieldset>

        <fieldset>
          <legend>Alcance del consentimiento</legend>
          <label className="opcion">
            <input type="checkbox" checked disabled /> Evaluación (obligatorio)
          </label>
          <label className="opcion">
            <input type="checkbox" checked={grabacion} onChange={(e) => setGrabacion(e.target.checked)} /> Grabación de
            audio y video
          </label>
          <label className="opcion">
            <input type="checkbox" checked={investigacion} onChange={(e) => setInvestigacion(e.target.checked)} /> Uso
            anonimizado para investigación
          </label>
        </fieldset>

        <div className="modal-pie">
          <button type="button" className="btn btn-fantasma" onClick={onClose}>
            Cancelar
          </button>
          <button type="submit" className="btn btn-primario" disabled={enviando || !version.trim()}>
            {enviando ? "Guardando..." : "Registrar"}
          </button>
        </div>
      </form>
    </Modal>
  );
}
