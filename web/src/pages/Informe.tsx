import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, BadgeCheck, Download, FileDown, Printer } from "lucide-react";
import { api, ApiError, descargar } from "../api";
import Badge from "../components/Badge";
import { Cargando, ErrorMsg, Vacio } from "../components/Estado";

type InformeT = {
  informe_id: string;
  caso_id: string;
  perfil_id: string;
  estado: string;
  contenido_html: string | null;
  pdf_path: string | null;
};

export default function Informe() {
  const { id = "" } = useParams();
  const [informe, setInforme] = useState<InformeT | null>(null);
  const [sinInforme, setSinInforme] = useState(false);
  const [error, setError] = useState("");
  const [aviso, setAviso] = useState<{ tipo: "ok" | "error"; texto: string } | null>(null);
  const [trabajando, setTrabajando] = useState(false);

  const cargar = useCallback(async () => {
    setError("");
    setSinInforme(false);
    try {
      setInforme(await api<InformeT>(`/informes/${id}`));
    } catch (e) {
      if (e instanceof ApiError && e.status === 404) setSinInforme(true);
      else setError(e instanceof Error ? e.message : "No se pudo cargar el informe");
    }
  }, [id]);

  useEffect(() => {
    cargar();
  }, [cargar]);

  async function bajarPdf() {
    setAviso(null);
    try {
      await descargar(`/informes/${id}/pdf`, `informe-${id.slice(0, 8)}.pdf`);
    } catch (e) {
      setAviso({ tipo: "error", texto: e instanceof Error ? e.message : "No se pudo descargar el PDF" });
    }
  }

  async function accion(ruta: string, exito: string, body?: unknown) {
    setTrabajando(true);
    setAviso(null);
    try {
      await api(`/informes/${id}/${ruta}`, { method: "POST", body: body ?? {} });
      setAviso({ tipo: "ok", texto: exito });
      await cargar();
    } catch (e) {
      setAviso({ tipo: "error", texto: e instanceof Error ? e.message : "No se pudo completar la acción" });
    } finally {
      setTrabajando(false);
    }
  }

  return (
    <>
      <Link to={`/casos/${id}`} className="volver">
        <ArrowLeft size={16} aria-hidden="true" /> Volver al caso
      </Link>
      <header className="cabecera">
        <div>
          <h1>Informe</h1>
          <p className="suave">Perfil, puestos compatibles y ajustes. Solo sale del sistema con tu aprobación.</p>
        </div>
        {informe && <Badge estado={informe.estado} />}
      </header>

      <div aria-live="polite">
        {aviso && <div className={`alerta ${aviso.tipo === "ok" ? "alerta-ok" : "alerta-error"}`}>{aviso.texto}</div>}
      </div>

      {error && <ErrorMsg mensaje={error} onReintentar={cargar} />}
      {!informe && !error && !sinInforme && <Cargando texto="Cargando informe..." />}
      {sinInforme && (
        <section className="tarjeta">
          <Vacio
            titulo="Aún no hay informe"
            texto="Se genera cuando el perfil está aprobado y la compatibilidad calculada."
            accion={
              <Link to={`/casos/${id}/perfil`} className="btn btn-fantasma">
                Ir al perfil
              </Link>
            }
          />
        </section>
      )}

      {informe && (
        <>
          <section className="tarjeta">
            <div className="acciones-fila acciones-sup">
              <button className="btn btn-fantasma" disabled={trabajando} onClick={() => accion("generar-pdf", "PDF accesible generado.")}>
                <FileDown size={16} aria-hidden="true" /> Generar PDF
              </button>
              <button
                className="btn btn-primario"
                disabled={trabajando}
                onClick={() => accion("aprobar", "Informe aprobado por el especialista.")}
              >
                <BadgeCheck size={16} aria-hidden="true" /> Aprobar informe
              </button>
            </div>
            {informe.pdf_path && (
              <div className="acciones-fila">
                <button className="btn btn-fantasma" onClick={() => window.print()}>
                  <Printer size={16} aria-hidden="true" /> Imprimir
                </button>
                <button className="btn btn-fantasma" onClick={bajarPdf}>
                  <Download size={16} aria-hidden="true" /> Descargar PDF
                </button>
                <p className="suave nota">El PDF accesible está listo para descargar.</p>
              </div>
            )}
          </section>

          <section className="tarjeta" aria-label="Vista del informe">
            <h2>Vista previa</h2>
            {informe.contenido_html ? (
              <iframe
                className="vista-informe"
                title="Vista previa del informe"
                sandbox=""
                srcDoc={informe.contenido_html}
              />
            ) : (
              <Vacio titulo="El informe no tiene contenido todavía" />
            )}
          </section>
        </>
      )}
    </>
  );
}
