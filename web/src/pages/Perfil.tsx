import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, BadgeCheck, ExternalLink } from "lucide-react";
import { api } from "../api";
import { etiqueta, txt } from "../components/Datos";
import { Cargando, ErrorMsg } from "../components/Estado";

type Dimension = { valor?: number; fuente?: string; [k: string]: unknown };
type PerfilT = {
  perfil_id: string;
  caso_id: string;
  version: number;
  dimensiones: Record<string, Dimension>;
  texto_borrador: string | null;
  aprobado: boolean;
};

const FUENTES: Record<string, { texto: string; ruta: (id: string) => string }> = {
  ficha_cif: { texto: "Ficha CIF", ruta: (id) => `/casos/${id}/ficha` },
  entrevista: { texto: "Entrevista", ruta: (id) => `/casos/${id}/entrevista` },
  estacion_jetson: { texto: "Estación", ruta: () => `/estaciones` },
};

export default function Perfil() {
  const { id = "" } = useParams();
  const [perfil, setPerfil] = useState<PerfilT | null>(null);
  const [error, setError] = useState("");
  const [aviso, setAviso] = useState<{ tipo: "ok" | "error"; texto: string } | null>(null);
  const [texto, setTexto] = useState("");
  const [trabajando, setTrabajando] = useState(false);

  const cargar = useCallback(async () => {
    setError("");
    try {
      const p = await api<PerfilT>(`/perfiles/${id}`);
      setPerfil(p);
      setTexto(p.texto_borrador ?? "");
    } catch (e) {
      setError(e instanceof Error ? e.message : "No se pudo cargar el perfil");
    }
  }, [id]);

  useEffect(() => {
    cargar();
  }, [cargar]);

  async function aprobar() {
    if (!perfil) return;
    setTrabajando(true);
    setAviso(null);
    try {
      await api(`/perfiles/${id}/aprobar`, { method: "POST", body: { texto_editado: texto } });
      setAviso({ tipo: "ok", texto: "Perfil aprobado. Ya puede pasar a compatibilidad." });
      await cargar();
    } catch (e) {
      setAviso({ tipo: "error", texto: e instanceof Error ? e.message : "No se pudo aprobar el perfil" });
    } finally {
      setTrabajando(false);
    }
  }

  const dims: [string, Dimension][] = perfil ? Object.entries(perfil.dimensiones) : [];

  return (
    <>
      <Link to={`/casos/${id}`} className="volver">
        <ArrowLeft size={16} aria-hidden="true" /> Volver al caso
      </Link>
      <header className="cabecera">
        <div>
          <h1>Perfil funcional-laboral</h1>
          <p className="suave">Integra la ficha, la entrevista y las estaciones. Cada valor enlaza a su fuente.</p>
        </div>
        {perfil && (
          <span className={`badge ${perfil.aprobado ? "b-verde" : "b-ambar"}`}>
            {perfil.aprobado ? "Aprobado" : "Pendiente de aprobación"} · v{perfil.version}
          </span>
        )}
      </header>

      <div aria-live="polite">
        {aviso && <div className={`alerta ${aviso.tipo === "ok" ? "alerta-ok" : "alerta-error"}`}>{aviso.texto}</div>}
      </div>

      {error && <ErrorMsg mensaje={error} onReintentar={cargar} />}
      {!perfil && !error && <Cargando texto="Integrando perfil..." />}

      {perfil && (
        <>
          <section className="tarjeta">
            <h2>Dimensiones</h2>
            {dims.length === 0 ? (
              <p className="suave">Aún no hay datos. Completa la ficha CIF, la entrevista o una estación.</p>
            ) : (
              <ul className="barras barras-perfil">
                {dims.map(([nombre, d]) => {
                  const fuente = d.fuente ? FUENTES[d.fuente] : undefined;
                  const valor = typeof d.valor === "number" ? d.valor : 0;
                  return (
                    <li key={nombre}>
                      <span className="barra-etiqueta">{nombre.toUpperCase() === nombre ? nombre : etiqueta(nombre)}</span>
                      <span className="barra-pista" aria-hidden="true">
                        <span className="barra-relleno" style={{ width: `${Math.max(0, Math.min(100, valor))}%` }} />
                      </span>
                      <span className="barra-valor">{valor}%</span>
                      <span className="fuente">
                        {fuente ? (
                          <Link to={fuente.ruta(id)}>
                            {fuente.texto} <ExternalLink size={12} aria-hidden="true" />
                          </Link>
                        ) : (
                          <span className="suave">{txt(d.fuente)}</span>
                        )}
                      </span>
                    </li>
                  );
                })}
              </ul>
            )}
          </section>

          <section className="tarjeta">
            <h2>Texto del perfil</h2>
            <p className="suave">
              Borrador redactado por la IA. Edítalo libremente: nada se publica sin tu aprobación.
            </p>
            <label htmlFor="texto-perfil" className="solo-lector">
              Texto del perfil
            </label>
            <textarea
              id="texto-perfil"
              className="area"
              rows={9}
              value={texto}
              onChange={(e) => setTexto(e.target.value)}
              disabled={perfil.aprobado}
              placeholder="Fortalezas, apoyos necesarios y preferencias…"
            />
            <div className="acciones-fila">
              {!perfil.aprobado ? (
                <button className="btn btn-primario" onClick={aprobar} disabled={trabajando}>
                  <BadgeCheck size={16} aria-hidden="true" /> {trabajando ? "Aprobando..." : "Aprobar perfil"}
                </button>
              ) : (
                <Link to={`/casos/${id}/compatibilidad`} className="btn btn-primario">
                  Ver compatibilidad
                </Link>
              )}
            </div>
          </section>
        </>
      )}
    </>
  );
}
