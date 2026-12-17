import { useEffect, useRef, useState } from "react";
import { useAuth } from "../auth";
import Modal from "./Modal";

const LIMITE_MIN = 20; // minutos sin actividad
const AVISO_SEG = 60; // segundos de aviso antes de cerrar

/** Cierra la sesión tras un rato sin actividad para proteger los datos de las personas evaluadas. */
export default function SesionInactiva() {
  const { logout } = useAuth();
  const [restante, setRestante] = useState<number | null>(null);
  const ultimo = useRef(Date.now());

  useEffect(() => {
    const marcar = () => {
      if (Date.now() - ultimo.current < (LIMITE_MIN * 60 - AVISO_SEG) * 1000) ultimo.current = Date.now();
    };
    const eventos = ["mousemove", "keydown", "click", "scroll", "touchstart"];
    eventos.forEach((e) => window.addEventListener(e, marcar, { passive: true }));
    const t = window.setInterval(() => {
      const faltan = Math.ceil((LIMITE_MIN * 60000 - (Date.now() - ultimo.current)) / 1000);
      if (faltan <= 0) {
        window.clearInterval(t);
        logout();
      } else if (faltan <= AVISO_SEG) setRestante(faltan);
      else setRestante(null);
    }, 1000);
    return () => {
      eventos.forEach((e) => window.removeEventListener(e, marcar));
      window.clearInterval(t);
    };
  }, [logout]);

  function seguir() {
    ultimo.current = Date.now();
    setRestante(null);
  }

  if (restante === null) return null;
  return (
    <Modal titulo="¿Sigues ahí?" onClose={seguir}>
      <p>
        Por seguridad, cerraremos tu sesión en <strong>{restante} s</strong> por inactividad.
      </p>
      <div className="modal-pie">
        <button className="btn btn-fantasma" onClick={logout}>
          Cerrar sesión
        </button>
        <button className="btn btn-primario" onClick={seguir}>
          Seguir trabajando
        </button>
      </div>
    </Modal>
  );
}
