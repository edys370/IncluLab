import { Link } from "react-router-dom";
import { Accessibility, ClipboardList, Keyboard, LifeBuoy, LockKeyhole, ShieldCheck } from "lucide-react";

const PASOS = [
  { t: "Crea el caso", d: "Registra a la persona con su nombre y documento. En todo el sistema se la identifica solo con un código." },
  { t: "Registra el consentimiento", d: "Sin consentimiento informado no se puede iniciar ninguna evaluación. Puede darse en texto, lectura fácil, audio o video con intérprete." },
  { t: "Completa la ficha funcional", d: "Busca los códigos CIF, asigna su calificador de 0 a 4 y registra el entorno y los intereses laborales." },
  { t: "Realiza la entrevista", d: "Una IA formula las preguntas del banco de INCLULAB en la modalidad que la persona prefiera. Ella revisa su respuesta antes de enviarla." },
  { t: "Aprueba el perfil", d: "Revisa el texto propuesto, edítalo si hace falta y apruébalo. Solo un perfil aprobado pasa a compatibilidad." },
  { t: "Calcula la compatibilidad", d: "Verás los puestos sugeridos, sus brechas y los ajustes razonables que las cierran. Puedes descartar un puesto indicando el motivo." },
  { t: "Genera y entrega el informe", d: "El informe en PDF accesible se genera, se aprueba y se entrega a la persona." },
];

export default function Ayuda() {
  return (
    <>
      <header className="cabecera">
        <div>
          <h1>Centro de ayuda</h1>
          <p className="suave">Una guía rápida para trabajar con INCLULAB-AI.</p>
        </div>
      </header>

      <section className="tarjeta">
        <h2>
          <ClipboardList size={18} aria-hidden="true" /> El recorrido de una evaluación
        </h2>
        <ol className="guia-pasos">
          {PASOS.map((p) => (
            <li key={p.t}>
              <strong>{p.t}</strong>
              <span className="suave">{p.d}</span>
            </li>
          ))}
        </ol>
        <p>
          <Link to="/casos">Ir a Casos</Link>
        </p>
      </section>

      <div className="rejilla-2">
        <section className="tarjeta">
          <h2>
            <Keyboard size={18} aria-hidden="true" /> Atajos de teclado
          </h2>
          <ul className="lista guia-lista">
            <li><kbd>Ctrl</kbd> + <kbd>K</kbd> <span>Búsqueda rápida de casos, puestos y pantallas</span></li>
            <li><kbd>Tab</kbd> <span>Avanzar entre elementos</span></li>
            <li><kbd>Esc</kbd> <span>Cerrar ventanas y menús</span></li>
          </ul>
        </section>
        <section className="tarjeta">
          <h2>
            <Accessibility size={18} aria-hidden="true" /> Accesibilidad
          </h2>
          <p className="suave">
            Desde el botón «Accesibilidad» de la barra superior puedes cambiar el tema (claro, oscuro o alto contraste) y el tamaño de la letra. Todo el sistema se puede usar solo con teclado.
          </p>
        </section>
        <section className="tarjeta">
          <h2>
            <ShieldCheck size={18} aria-hidden="true" /> Privacidad de las personas
          </h2>
          <p className="suave">
            Las personas evaluadas se identifican con un código. Los datos permanecen dentro del laboratorio y el video solo se guarda si la persona lo autorizó.
          </p>
        </section>
        <section className="tarjeta">
          <h2>
            <LockKeyhole size={18} aria-hidden="true" /> Seguridad de tu sesión
          </h2>
          <p className="suave">
            Por seguridad, la sesión se cierra tras 20 minutos sin actividad. Antes de cerrarla te avisaremos para que puedas seguir trabajando.
          </p>
        </section>
      </div>

      <section className="tarjeta">
        <h2>
          <LifeBuoy size={18} aria-hidden="true" /> ¿Necesitas apoyo?
        </h2>
        <p className="suave">Si algo no funciona como esperas, comunica el problema a la coordinación de INCLULAB indicando la pantalla y el código del caso.</p>
      </section>
    </>
  );
}
