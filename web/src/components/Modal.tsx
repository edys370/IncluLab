import { useEffect, useRef, type ReactNode } from "react";
import { X } from "lucide-react";

type Props = { titulo: string; onClose: () => void; children: ReactNode };

export default function Modal({ titulo, onClose, children }: Props) {
  const ref = useRef<HTMLDivElement>(null);
  const cerrar = useRef(onClose);
  cerrar.current = onClose; // evita re-ejecutar el efecto (y robar el foco) en cada render

  useEffect(() => {
    const previo = document.activeElement as HTMLElement | null;
    const foco = ref.current?.querySelector<HTMLElement>("input, select, textarea, button");
    foco?.focus();

    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") cerrar.current();
      if (e.key === "Tab" && ref.current) {
        const items = ref.current.querySelectorAll<HTMLElement>(
          'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
        );
        if (!items.length) return;
        const primero = items[0];
        const ultimo = items[items.length - 1];
        if (e.shiftKey && document.activeElement === primero) {
          e.preventDefault();
          ultimo.focus();
        } else if (!e.shiftKey && document.activeElement === ultimo) {
          e.preventDefault();
          primero.focus();
        }
      }
    }
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("keydown", onKey);
      previo?.focus();
    };
  }, []);

  return (
    <div className="modal-fondo" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="modal" role="dialog" aria-modal="true" aria-label={titulo} ref={ref}>
        <div className="modal-cab">
          <h2>{titulo}</h2>
          <button className="icono" onClick={onClose} aria-label="Cerrar">
            <X size={18} aria-hidden="true" />
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}
