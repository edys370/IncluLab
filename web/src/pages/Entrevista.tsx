import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Bot, HandHelping, Mic, Pause, Play, RotateCcw, Send, Square, Type, Volume2 } from "lucide-react";
import { api, obtenerAudioUrl, subirAudio } from "../api";
import { fechaHora } from "../format";
import type { Pregunta } from "../types";
import Modal from "../components/Modal";
import { Cargando, ErrorMsg } from "../components/Estado";

type Modalidad = "texto" | "voz" | "lectura_facil";
type EstadoEnt = "sin_iniciar" | "en_curso" | "en_pausa" | "completada";
type Transcripcion = {
  turno_id: string;
  pregunta_id: string;
  transcript: string | null;
  timestamp_inicio: string;
  cita: string | null;
  resumen: string | null;
};
type Guardado = { entrevistaId: string; modalidad: Modalidad; estado: EstadoEnt; pregunta: Pregunta | null };

const MODALIDADES: { valor: Modalidad; titulo: string; texto: string }[] = [
  { valor: "texto", titulo: "Texto", texto: "La persona lee las preguntas y escribe sus respuestas." },
  { valor: "voz", titulo: "Voz", texto: "Las preguntas se escuchan y la persona responde hablando (o escribiendo si prefiere)." },
  { valor: "lectura_facil", titulo: "Lectura fácil", texto: "Letra grande y frases cortas, con más espacio." },
];

const FASES: Record<string, string> = {
  apertura: "Apertura",
  experiencia: "Experiencia",
  situaciones: "Situaciones laborales",
  cierre: "Cierre",
};

const puedeGrabar = typeof navigator !== "undefined" && !!navigator.mediaDevices?.getUserMedia && typeof MediaRecorder !== "undefined";

function extensionDe(mime: string): string {
  if (mime.includes("ogg")) return ".ogg";
  if (mime.includes("mp4")) return ".m4a";
  return ".webm";
}

/** Lee en voz alta solo con voces locales del dispositivo (nunca voces en la nube). */
function leerLocal(texto: string) {
  if (!("speechSynthesis" in window)) return;
  const voz = window.speechSynthesis.getVoices().find((v) => v.lang.toLowerCase().startsWith("es") && v.localService);
  if (!voz) return;
  window.speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(texto);
  u.voice = voz;
  u.lang = voz.lang;
  window.speechSynthesis.speak(u);
}

export default function Entrevista() {
  const { id } = useParams();
  const clave = `entrevista:${id}`;
  const [guardado, setGuardado] = useState<Guardado | null>(() => {
    try {
      const raw = sessionStorage.getItem(clave);
      return raw ? (JSON.parse(raw) as Guardado) : null;
    } catch {
      return null;
    }
  });
  const [modalidad, setModalidad] = useState<Modalidad>("texto");
  const [respuesta, setRespuesta] = useState("");
  const [revisando, setRevisando] = useState(false);
  const [inicio, setInicio] = useState(() => new Date().toISOString());
  const [historial, setHistorial] = useState<Transcripcion[]>([]);
  const [ultimo, setUltimo] = useState<{ transcript: string | null; resumen: string | null; cita: string | null } | null>(null);
  const [error, setError] = useState("");
  const [aviso, setAviso] = useState("");
  const [trabajando, setTrabajando] = useState(false);
  const [ayuda, setAyuda] = useState(false);
  const [mensajeAyuda, setMensajeAyuda] = useState("");

  // Voz
  const [responderCon, setResponderCon] = useState<"voz" | "texto">("voz");
  const [grabando, setGrabando] = useState(false);
  const [audioBlob, setAudioBlob] = useState<Blob | null>(null);
  const [audioLocal, setAudioLocal] = useState<string | null>(null);
  const [audioPregunta, setAudioPregunta] = useState<string | null>(null);
  const grabador = useRef<MediaRecorder | null>(null);
  const flujo = useRef<MediaStream | null>(null);
  const trozos = useRef<Blob[]>([]);
  const reproductor = useRef<HTMLAudioElement | null>(null);

  const guardar = useCallback(
    (g: Guardado | null) => {
      setGuardado(g);
      try {
        if (g) sessionStorage.setItem(clave, JSON.stringify(g));
        else sessionStorage.removeItem(clave);
      } catch {
        /* sin almacenamiento */
      }
    },
    [clave]
  );

  const cargarHistorial = useCallback(async (entId: string) => {
    try {
      setHistorial(await api<Transcripcion[]>(`/entrevistas/${entId}/transcripcion`));
    } catch {
      /* el historial es opcional */
    }
  }, []);

  useEffect(() => {
    if (guardado) cargarHistorial(guardado.entrevistaId);
  }, [guardado?.entrevistaId, cargarHistorial]); // eslint-disable-line react-hooks/exhaustive-deps

  const estado = guardado?.estado ?? "sin_iniciar";
  const pregunta = guardado?.pregunta ?? null;
  const modo = guardado?.modalidad ?? modalidad;
  const conVoz = modo === "voz" && responderCon === "voz" && puedeGrabar;

  function soltarMicrofono() {
    flujo.current?.getTracks().forEach((t) => t.stop());
    flujo.current = null;
  }

  function descartarGrabacion() {
    if (audioLocal) URL.revokeObjectURL(audioLocal);
    setAudioLocal(null);
    setAudioBlob(null);
  }

  // Limpieza al salir de la pantalla
  useEffect(
    () => () => {
      soltarMicrofono();
      window.speechSynthesis?.cancel();
    },
    []
  );

  // Audio de la pregunta (generado en el servidor) cuando la modalidad es voz
  useEffect(() => {
    let activo = true;
    let url: string | null = null;
    setAudioPregunta(null);
    descartarGrabacion();
    if (modo === "voz" && pregunta && estado === "en_curso") {
      if (pregunta.audio_url) {
        obtenerAudioUrl(pregunta.audio_url)
          .then((u) => {
            url = u;
            if (activo) setAudioPregunta(u);
            else URL.revokeObjectURL(u);
          })
          .catch(() => leerLocal(pregunta.texto));
      } else {
        leerLocal(pregunta.texto);
      }
    }
    return () => {
      activo = false;
      if (url) URL.revokeObjectURL(url);
    };
  }, [pregunta?.pregunta_id, estado, modo]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (audioPregunta && reproductor.current) reproductor.current.play().catch(() => undefined);
  }, [audioPregunta]);

  async function iniciarGrabacion() {
    setError("");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      flujo.current = stream;
      const rec = new MediaRecorder(stream);
      trozos.current = [];
      rec.ondataavailable = (e) => e.data.size > 0 && trozos.current.push(e.data);
      rec.onstop = () => {
        const blob = new Blob(trozos.current, { type: rec.mimeType || "audio/webm" });
        soltarMicrofono();
        setAudioBlob(blob);
        setAudioLocal(URL.createObjectURL(blob));
      };
      grabador.current = rec;
      descartarGrabacion();
      rec.start();
      setGrabando(true);
    } catch {
      setError("No pudimos usar el micrófono. Permite el acceso en el navegador o responde escribiendo.");
      setResponderCon("texto");
    }
  }

  function detenerGrabacion() {
    grabador.current?.stop();
    setGrabando(false);
  }

  async function iniciar() {
    setError("");
    setTrabajando(true);
    try {
      const r = await api<{ entrevista_id: string; modalidad: Modalidad; primera_pregunta: Pregunta | null }>(
        `/entrevistas/${id}/iniciar`,
        { method: "POST", body: { modalidad } }
      );
      guardar({ entrevistaId: r.entrevista_id, modalidad: r.modalidad, estado: "en_curso", pregunta: r.primera_pregunta });
      setInicio(new Date().toISOString());
      setUltimo(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "No se pudo iniciar la entrevista.");
    } finally {
      setTrabajando(false);
    }
  }

  async function enviar(e: FormEvent) {
    e.preventDefault();
    if (!guardado || !pregunta) return;
    setError("");
    setTrabajando(true);
    try {
      let cuerpo: Record<string, unknown> = { respuesta_texto: respuesta.trim() };
      if (conVoz) {
        if (!audioBlob) return;
        const nombre = `respuesta${extensionDe(audioBlob.type)}`;
        const subida = await subirAudio(audioBlob, nombre);
        cuerpo = { respuesta_audio_path: subida.audio_path };
      }
      const r = await api<{
        transcript: string | null;
        resumen: string | null;
        cita: string | null;
        siguiente_pregunta: Pregunta | null;
      }>(`/entrevistas/${guardado.entrevistaId}/turnos`, {
        method: "POST",
        body: {
          pregunta_id: pregunta.pregunta_id,
          ...cuerpo,
          timestamp_inicio: inicio,
          timestamp_fin: new Date().toISOString(),
        },
      });
      setUltimo({ transcript: r.transcript, resumen: r.resumen, cita: r.cita });
      setRespuesta("");
      setRevisando(false);
      descartarGrabacion();
      setInicio(new Date().toISOString());
      guardar({
        ...guardado,
        pregunta: r.siguiente_pregunta,
        estado: r.siguiente_pregunta ? "en_curso" : "completada",
      });
      if (!r.siguiente_pregunta) setAviso("No quedan más preguntas. Puedes terminar la entrevista.");
      cargarHistorial(guardado.entrevistaId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo registrar la respuesta.");
    } finally {
      setTrabajando(false);
    }
  }

  async function cambiar(accion: "pausar" | "retomar" | "terminar", nuevo: EstadoEnt) {
    if (!guardado) return;
    setError("");
    setTrabajando(true);
    try {
      await api(`/entrevistas/${guardado.entrevistaId}/${accion}`, { method: "POST" });
      guardar({ ...guardado, estado: nuevo });
      setAviso(
        accion === "pausar"
          ? "Entrevista en pausa. Puede retomarse cuando la persona quiera."
          : accion === "retomar"
            ? "Entrevista retomada."
            : "Entrevista terminada."
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo cambiar el estado.");
    } finally {
      setTrabajando(false);
    }
  }

  async function pedirAyuda(e: FormEvent) {
    e.preventDefault();
    if (!guardado) return;
    try {
      await api(`/entrevistas/${guardado.entrevistaId}/ayuda`, {
        method: "POST",
        body: { mensaje: mensajeAyuda.trim() || "La persona pide ayuda." },
      });
      setAviso("Se avisó al especialista.");
      setAyuda(false);
      setMensajeAyuda("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo enviar el aviso.");
    }
  }

  function reiniciar() {
    guardar(null);
    setHistorial([]);
    setUltimo(null);
    setAviso("");
  }

  function escucharPregunta() {
    if (!pregunta) return;
    if (reproductor.current && audioPregunta) {
      reproductor.current.currentTime = 0;
      reproductor.current.play().catch(() => undefined);
    } else {
      leerLocal(pregunta.texto);
    }
  }

  return (
    <>
      <Link to={`/casos/${id}`} className="volver">
        <ArrowLeft size={16} aria-hidden="true" /> Volver al caso
      </Link>
      <header className="cabecera">
        <div>
          <h1>Entrevista simulada</h1>
          <p className="suave">Entrevista laboral de práctica conducida con apoyo de IA.</p>
        </div>
        {guardado && (
          <span className={`badge ${estado === "en_curso" ? "b-ambar" : estado === "completada" ? "b-verde" : "b-gris"}`}>
            {estado === "en_curso" ? "En curso" : estado === "en_pausa" ? "En pausa" : "Completada"}
          </span>
        )}
      </header>

      <div className="alerta alerta-ok" role="note">
        <Bot size={18} aria-hidden="true" />
        <span>
          Estás conversando con una inteligencia artificial. Tus respuestas se guardan en el laboratorio y no salen a
          internet. Puedes pausar, corregir lo que escribas o pedir ayuda cuando quieras.
        </span>
      </div>

      <div aria-live="polite">
        {aviso && <div className="alerta alerta-ok">{aviso}</div>}
        {error && <ErrorMsg mensaje={error} />}
      </div>

      {!guardado && (
        <section className="tarjeta">
          <h2>Modalidad de la entrevista</h2>
          <p className="suave">El especialista confirma la modalidad que mejor se adapta a la persona.</p>
          <fieldset className="modalidades">
            <legend className="solo-lector">Modalidad</legend>
            {MODALIDADES.map((m) => (
              <label key={m.valor} className={`modalidad ${modalidad === m.valor ? "elegida" : ""}`}>
                <input type="radio" name="modalidad" checked={modalidad === m.valor} onChange={() => setModalidad(m.valor)} />
                <span>
                  <strong>{m.titulo}</strong>
                  <span className="suave">{m.texto}</span>
                </span>
              </label>
            ))}
          </fieldset>
          <button className="btn btn-primario" onClick={iniciar} disabled={trabajando}>
            <Play size={16} aria-hidden="true" /> {trabajando ? "Iniciando..." : "Iniciar entrevista"}
          </button>
          <p className="suave nota">Antes de iniciar, el caso debe tener el consentimiento informado registrado.</p>
        </section>
      )}

      {guardado && (
        <div className="rejilla-2 rejilla-entrevista">
          <section className={`tarjeta ${modo === "lectura_facil" ? "lectura-facil" : ""}`} aria-label="Pregunta actual">
            {estado === "completada" || !pregunta ? (
              <>
                <h2>Entrevista terminada</h2>
                <p>No hay más preguntas por responder.</p>
                <div className="acciones-fila">
                  <Link to={`/casos/${id}/perfil`} className="btn btn-primario">
                    Ver perfil
                  </Link>
                  <button className="btn btn-fantasma" onClick={reiniciar}>
                    Empezar otra
                  </button>
                </div>
              </>
            ) : (
              <>
                <p className="fase">{FASES[pregunta.fase] ?? pregunta.fase}</p>
                <div className="pregunta">
                  <h2 id="pregunta-texto">{pregunta.texto}</h2>
                  <button type="button" className="icono" onClick={escucharPregunta} aria-label="Escuchar la pregunta">
                    <Volume2 size={20} aria-hidden="true" />
                  </button>
                </div>
                {audioPregunta && (
                  // eslint-disable-next-line jsx-a11y/media-has-caption
                  <audio ref={reproductor} src={audioPregunta} className="audio-pregunta" controls aria-label="Audio de la pregunta">
                    <track kind="captions" />
                  </audio>
                )}

                {estado === "en_pausa" ? (
                  <div className="alerta alerta-ok">
                    La entrevista está en pausa. Sin límite de tiempo: retómala cuando quieras.
                  </div>
                ) : (
                  <>
                    {modo === "voz" && puedeGrabar && (
                      <div className="selector-respuesta" role="group" aria-label="Cómo responder">
                        <button
                          type="button"
                          className="segmento"
                          aria-pressed={responderCon === "voz"}
                          onClick={() => setResponderCon("voz")}
                          disabled={grabando}
                        >
                          <Mic size={15} aria-hidden="true" /> Hablar
                        </button>
                        <button
                          type="button"
                          className="segmento"
                          aria-pressed={responderCon === "texto"}
                          onClick={() => setResponderCon("texto")}
                          disabled={grabando}
                        >
                          <Type size={15} aria-hidden="true" /> Escribir
                        </button>
                      </div>
                    )}

                    {conVoz ? (
                      <form onSubmit={enviar} className="zona-voz">
                        {!audioBlob ? (
                          <>
                            <button
                              type="button"
                              className={`boton-grabar ${grabando ? "activo" : ""}`}
                              onClick={grabando ? detenerGrabacion : iniciarGrabacion}
                              aria-pressed={grabando}
                            >
                              {grabando ? <Square size={26} aria-hidden="true" /> : <Mic size={26} aria-hidden="true" />}
                              <span>{grabando ? "Detener" : "Responder hablando"}</span>
                            </button>
                            <p className="suave" role="status">
                              {grabando ? "Grabando… habla con calma, no hay límite de tiempo." : "Pulsa el botón y habla cuando estés listo."}
                            </p>
                          </>
                        ) : (
                          <>
                            <p className="suave">Escucha tu respuesta antes de enviarla:</p>
                            {audioLocal && <audio src={audioLocal} controls aria-label="Tu respuesta grabada" />}
                            <div className="acciones-fila">
                              <button className="btn btn-primario" type="submit" disabled={trabajando}>
                                <Send size={16} aria-hidden="true" /> {trabajando ? "Enviando…" : "Enviar respuesta"}
                              </button>
                              <button className="btn btn-fantasma" type="button" onClick={descartarGrabacion} disabled={trabajando}>
                                <RotateCcw size={16} aria-hidden="true" /> Grabar de nuevo
                              </button>
                            </div>
                          </>
                        )}
                      </form>
                    ) : !revisando ? (
                      <form
                        onSubmit={(e) => {
                          e.preventDefault();
                          if (respuesta.trim()) setRevisando(true);
                        }}
                      >
                        <label htmlFor="resp">Tu respuesta</label>
                        <textarea
                          id="resp"
                          className="area"
                          rows={modo === "lectura_facil" ? 6 : 5}
                          value={respuesta}
                          onChange={(e) => setRespuesta(e.target.value)}
                          aria-describedby="pregunta-texto"
                        />
                        <div className="acciones-fila">
                          <button className="btn btn-primario" type="submit" disabled={!respuesta.trim()}>
                            Revisar respuesta
                          </button>
                        </div>
                      </form>
                    ) : (
                      <form onSubmit={enviar}>
                        <p className="suave">Revisa lo que escribiste antes de enviarlo:</p>
                        <blockquote className="cita-resp">{respuesta}</blockquote>
                        <div className="acciones-fila">
                          <button className="btn btn-primario" type="submit" disabled={trabajando}>
                            <Send size={16} aria-hidden="true" /> {trabajando ? "Enviando..." : "Confirmar y enviar"}
                          </button>
                          <button className="btn btn-fantasma" type="button" onClick={() => setRevisando(false)}>
                            Corregir
                          </button>
                        </div>
                      </form>
                    )}
                  </>
                )}
              </>
            )}

            {estado !== "completada" && (
              <div className="barra-entrevista">
                {estado === "en_curso" ? (
                  <button className="btn btn-fantasma btn-pequeno" onClick={() => cambiar("pausar", "en_pausa")} disabled={trabajando || grabando}>
                    <Pause size={14} aria-hidden="true" /> Pausar
                  </button>
                ) : (
                  <button className="btn btn-primario btn-pequeno" onClick={() => cambiar("retomar", "en_curso")} disabled={trabajando}>
                    <Play size={14} aria-hidden="true" /> Retomar
                  </button>
                )}
                <button className="btn btn-fantasma btn-pequeno" onClick={() => setAyuda(true)}>
                  <HandHelping size={14} aria-hidden="true" /> Pedir ayuda
                </button>
                <button className="btn btn-peligro btn-pequeno" onClick={() => cambiar("terminar", "completada")} disabled={trabajando || grabando}>
                  <Square size={14} aria-hidden="true" /> Terminar
                </button>
              </div>
            )}
          </section>

          <section className="tarjeta" aria-label="Seguimiento para el especialista">
            <h2>Seguimiento del especialista</h2>
            {ultimo && (
              <div className="resumen-ia">
                <strong>Última respuesta (propuesto por la IA)</strong>
                {ultimo.transcript && <p>Transcripción: {ultimo.transcript}</p>}
                <p>{ultimo.resumen ?? "Sin resumen."}</p>
                {ultimo.cita && <blockquote className="cita-resp">“{ultimo.cita}”</blockquote>}
              </div>
            )}
            <h3 className="subtitulo">Transcripción</h3>
            {historial.length === 0 ? (
              <p className="suave">Aún no hay respuestas registradas.</p>
            ) : (
              <ol className="transcripcion">
                {historial.map((t) => (
                  <li key={t.turno_id}>
                    <span className="suave">{fechaHora(t.timestamp_inicio)}</span>
                    <p>{t.transcript ?? "—"}</p>
                    {t.resumen && <p className="suave">Resumen: {t.resumen}</p>}
                    {t.cita && <blockquote className="cita-resp">“{t.cita}”</blockquote>}
                  </li>
                ))}
              </ol>
            )}
          </section>
        </div>
      )}

      {trabajando && !guardado && <Cargando texto="Preparando la entrevista..." />}

      {ayuda && (
        <Modal titulo="Pedir ayuda al especialista" onClose={() => setAyuda(false)}>
          <form onSubmit={pedirAyuda}>
            <label htmlFor="msg-ayuda">¿Qué necesitas? (opcional)</label>
            <input id="msg-ayuda" type="text" value={mensajeAyuda} onChange={(e) => setMensajeAyuda(e.target.value)} />
            <div className="modal-pie">
              <button type="button" className="btn btn-fantasma" onClick={() => setAyuda(false)}>
                Cancelar
              </button>
              <button type="submit" className="btn btn-primario">
                Avisar
              </button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
