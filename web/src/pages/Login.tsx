import { useEffect, useState, type FormEvent } from "react";
import { AlertCircle, Eye, EyeOff, ShieldCheck, Accessibility, BrainCircuit } from "lucide-react";
import { useAuth } from "../auth";
import Logo from "../components/Logo";
import AccesibilidadMenu from "../components/AccesibilidadMenu";

export default function Login() {
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [ver, setVer] = useState(false);
  const [error, setError] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [api, setApi] = useState<"comprobando" | "ok" | "error">("comprobando");

  useEffect(() => {
    fetch("/health")
      .then((r) => setApi(r.ok ? "ok" : "error"))
      .catch(() => setApi("error"));
  }, []);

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
      <section className="login-hero" aria-hidden="true">
        <Logo oscuro />
        <h1>Evaluación funcional y compatibilidad laboral con apoyo de IA</h1>
        <p>
          Registra casos, completa la ficha funcional y obtén perfiles y ajustes razonables. La IA propone; el
          especialista decide.
        </p>
        <ul>
          <li>
            <ShieldCheck size={18} /> Datos sensibles protegidos, sin servicios externos
          </li>
          <li>
            <Accessibility size={18} /> Diseñado para ser accesible por teclado y lector de pantalla
          </li>
          <li>
            <BrainCircuit size={18} /> Resultados explicables y aprobados por el especialista
          </li>
        </ul>
      </section>

      <main className="login-panel">
        <div className="login-a11y">
          <AccesibilidadMenu />
        </div>
        <form className="login-form" onSubmit={enviar} noValidate>
          <h2>Iniciar sesión</h2>
          <p className="suave">Ingresa con tu cuenta institucional.</p>

          {error && (
            <div className="alerta alerta-error" role="alert">
              <AlertCircle size={18} aria-hidden="true" />
              <span>{error}</span>
            </div>
          )}

          <label htmlFor="email">Correo</label>
          <input
            id="email"
            type="email"
            autoComplete="username"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="usuario@inclulab.local"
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

          <p className={`api-estado api-${api}`} role="status">
            <span className="punto" aria-hidden="true" />
            {api === "comprobando" && "Comprobando conexión con la API..."}
            {api === "ok" && "API en línea"}
            {api === "error" && "API sin conexión"}
          </p>
        </form>
      </main>
    </div>
  );
}
