import { useEffect, useRef, useState } from "react";
import { Accessibility, Contrast, Moon, Sun, Type } from "lucide-react";
import { usePrefs, type Tema, type Texto } from "../prefs";

const TEMAS: { valor: Tema; texto: string; Icono: typeof Sun }[] = [
  { valor: "claro", texto: "Claro", Icono: Sun },
  { valor: "oscuro", texto: "Oscuro", Icono: Moon },
  { valor: "contraste", texto: "Alto contraste", Icono: Contrast },
];

const TEXTOS: { valor: Texto; texto: string }[] = [
  { valor: "normal", texto: "Normal" },
  { valor: "grande", texto: "Grande" },
  { valor: "muygrande", texto: "Muy grande" },
];

export default function AccesibilidadMenu() {
  const { tema, texto, setTema, setTexto } = usePrefs();
  const [abierto, setAbierto] = useState(false);
  const raiz = useRef<HTMLDivElement>(null);
  const boton = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!abierto) return;
    function fuera(e: MouseEvent) {
      if (raiz.current && !raiz.current.contains(e.target as Node)) setAbierto(false);
    }
    function tecla(e: KeyboardEvent) {
      if (e.key === "Escape") {
        setAbierto(false);
        boton.current?.focus();
      }
    }
    document.addEventListener("mousedown", fuera);
    document.addEventListener("keydown", tecla);
    return () => {
      document.removeEventListener("mousedown", fuera);
      document.removeEventListener("keydown", tecla);
    };
  }, [abierto]);

  return (
    <div className="a11y" ref={raiz}>
      <button
        ref={boton}
        type="button"
        className="btn btn-fantasma btn-pequeno"
        aria-expanded={abierto}
        aria-controls="panel-a11y"
        onClick={() => setAbierto(!abierto)}
      >
        <Accessibility size={16} aria-hidden="true" />
        <span className="oculta-movil">Accesibilidad</span>
        <span className="solo-lector oculta-escritorio">Opciones de accesibilidad</span>
      </button>

      {abierto && (
        <div id="panel-a11y" className="a11y-panel" role="group" aria-label="Opciones de accesibilidad">
          <fieldset>
            <legend>Tema</legend>
            <div className="segmentos">
              {TEMAS.map(({ valor, texto: t, Icono }) => (
                <button
                  key={valor}
                  type="button"
                  className="segmento"
                  aria-pressed={tema === valor}
                  onClick={() => setTema(valor)}
                >
                  <Icono size={15} aria-hidden="true" /> {t}
                </button>
              ))}
            </div>
          </fieldset>
          <fieldset>
            <legend>
              <Type size={14} aria-hidden="true" /> Tamaño de letra
            </legend>
            <div className="segmentos">
              {TEXTOS.map(({ valor, texto: t }) => (
                <button
                  key={valor}
                  type="button"
                  className="segmento"
                  aria-pressed={texto === valor}
                  onClick={() => setTexto(valor)}
                >
                  {t}
                </button>
              ))}
            </div>
          </fieldset>
          <p className="suave a11y-nota">Se guarda en este navegador.</p>
        </div>
      )}
    </div>
  );
}
