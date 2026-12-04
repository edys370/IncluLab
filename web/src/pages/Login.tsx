import { useState, type FormEvent } from "react";
import { AlertCircle, Eye, EyeOff, ShieldCheck, Accessibility, BrainCircuit, ClipboardCheck, MessagesSquare, BarChart3 } from "lucide-react";
import { useAuth } from "../auth";
import Logo from "../components/Logo";
import AccesibilidadMenu from "../components/AccesibilidadMenu";

const FUNCIONES = [
  { Icono: ClipboardCheck, titulo: "Ficha funcional", texto: "Basada en la CIF de la OMS, con calificadores y versiones." },
  { Icono: MessagesSquare, titulo: "Entrevista simulada", texto: "Una IA adapta la forma de preguntar a cada persona." },
  { Icono: BarChart3, titulo: "Compatibilidad explicable", texto: "Puestos sugeridos con brechas y ajustes razonables." },
];

export default function Login() {
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [ver, setVer] = useState(false);
  const [error, setError] = useState("");
  const [enviando, setEnviando] = useState(false);

  async function enviar(e: FormEvent) {
    e.preventDefault();
    setError("");
    setEnviando(true);
    try {
      await login(email.trim(), password);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo iniciar sesión.");
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div className="login">
      <section className="login-hero" aria-label="Presentación de INCLULAB-AI">
        <Logo oscuro />
        <div className="login-hero-cuerpo">
          <p className="etiqueta-hero">Inclusión laboral con apoyo de IA</p>
          <h1>De la evaluación funcional al puesto de trabajo adecuado</h1>
          <p className="login-lead">
            Una sola plataforma para conocer las capacidades de cada persona, encontrar los puestos que mejor encajan y
            definir los ajustes razonables que necesita. La IA propone; el especialista decide.
          </p>
          <ul className="login-funciones">
            {FUNCIONES.map(({ Icono, titulo, texto }) => (
              <li key={titulo}>
                <span className="login-funcion-icono" aria-hidden="true">
                  <Icono size={20} />
                </span>
                <span>
                  <strong>{titulo}</strong>
                  <span>{texto}</span>
                </span>
              </li>
            ))}
          </ul>
        </div>
        <ul className="login-garantias">
          <li>
            <ShieldCheck size={16} aria-hidden="true" /> Datos protegidos dentro del laboratorio
          </li>
          <li>
            <Accessibility size={16} aria-hidden="true" /> Accesible por teclado y lector de pantalla
          </li>
          <li>
            <BrainCircuit size={16} aria-hidden="true" /> Cada resultado es revisado por un especialista
          </li>
        </ul>
      </section>

      <main className="login-panel">
        <div className="login-a11y">
          <AccesibilidadMenu />
        </div>
        <form className="login-form" onSubmit={enviar} noValidate>
          <div className="login-marca-movil">
            <Logo />
          </div>
          <h2>Bienvenido</h2>
          <p className="suave">Ingresa con tu cuenta para continuar.</p>

          {error && (
            <div className="alerta alerta-error" role="alert">
              <AlertCircle size={18} aria-hidden="true" />
              <span>{error}</span>
            </div>
          )}

          <label htmlFor="email">Correo electrónico</label>
          <input
            id="email"
            type="email"
            autoComplete="username"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="nombre@inclulab.local"
          />

          <label htmlFor="password">Contraseña</label>
          <div className="campo-clave">
            <input
              id="password"
              type={ver ? "text" : "password"}
              autoComplete="current-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
            <button
              type="button"
              className="icono"
              onClick={() => setVer(!ver)}
              aria-label={ver ? "Ocultar contraseña" : "Mostrar contraseña"}
              aria-pressed={ver}
            >
              {ver ? <EyeOff size={18} aria-hidden="true" /> : <Eye size={18} aria-hidden="true" />}
            </button>
          </div>

          <button className="btn btn-primario btn-block" type="submit" disabled={enviando || !email || !password}>
            {enviando ? "Ingresando..." : "Ingresar"}
          </button>

          <p className="login-pie suave">
            ¿Problemas para ingresar? Contacta al administrador de tu laboratorio.
          </p>
        </form>
      </main>
    </div>
  );
}
