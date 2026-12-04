import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Plus } from "lucide-react";
import { api } from "../api";
import { useAuth } from "../auth";
import { fechaCorta, rolLegible } from "../format";
import Modal from "../components/Modal";
import { Cargando, ErrorMsg } from "../components/Estado";

type U = { id: string; email: string; rol: string; activo: boolean; created_at: string | null };

export default function Usuarios() {
  const { usuario } = useAuth();
  const [lista, setLista] = useState<U[] | null>(null);
  const [error, setError] = useState("");
  const [aviso, setAviso] = useState<{ tipo: "ok" | "error"; texto: string } | null>(null);
  const [nuevo, setNuevo] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [rol, setRol] = useState("especialista");

  const cargar = useCallback(async () => {
    setError("");
    try {
      setLista(await api<U[]>("/admin/usuarios"));
    } catch (e) {
      setError(e instanceof Error ? e.message : "No se pudieron cargar los usuarios");
    }
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  async function crear(e: FormEvent) {
    e.preventDefault();
    try {
      await api("/admin/usuarios", { method: "POST", body: { email: email.trim(), password, rol, two_factor: rol === "admin" } });
      setNuevo(false);
      setEmail("");
      setPassword("");
      setAviso({ tipo: "ok", texto: "Usuario creado." });
      await cargar();
    } catch (err) {
      setAviso({ tipo: "error", texto: err instanceof Error ? err.message : "No se pudo crear" });
      setNuevo(false);
    }
  }

  async function alternar(u: U) {
    try {
      const r = await api<{ sesiones_cerradas: number }>(`/admin/usuarios/${u.id}`, {
        method: "PATCH",
        body: { activo: !u.activo },
      });
      setAviso({
        tipo: "ok",
        texto: u.activo
          ? `Usuario desactivado. Sesiones cerradas: ${r.sesiones_cerradas}.`
          : "Usuario activado.",
      });
      await cargar();
    } catch (err) {
      setAviso({ tipo: "error", texto: err instanceof Error ? err.message : "No se pudo actualizar" });
    }
  }

  return (
    <>
      <header className="cabecera">
        <div>
          <h1>Usuarios</h1>
          <p className="suave">Cuentas y roles. Desactivar a alguien cierra sus sesiones abiertas.</p>
        </div>
        <button className="btn btn-primario" onClick={() => setNuevo(true)}>
          <Plus size={16} aria-hidden="true" /> Nuevo usuario
        </button>
      </header>

      <div aria-live="polite">
        {aviso && <div className={`alerta ${aviso.tipo === "ok" ? "alerta-ok" : "alerta-error"}`}>{aviso.texto}</div>}
      </div>
      {error && <ErrorMsg mensaje={error} onReintentar={cargar} />}
      {!lista && !error && <Cargando texto="Cargando usuarios..." />}

      {lista && (
        <section className="tarjeta">
          <div className="tabla-scroll">
            <table className="tabla">
              <caption className="solo-lector">Usuarios del sistema</caption>
              <thead>
                <tr>
                  <th scope="col">Correo</th>
                  <th scope="col">Rol</th>
                  <th scope="col">Estado</th>
                  <th scope="col">Creado</th>
                  <th scope="col" className="derecha">
                    Acciones
                  </th>
                </tr>
              </thead>
              <tbody>
                {lista.map((u) => (
                  <tr key={u.id}>
                    <th scope="row">{u.email}</th>
                    <td>{rolLegible(u.rol)}</td>
                    <td>
                      <span className={`badge ${u.activo ? "b-verde" : "b-gris"}`}>{u.activo ? "Activo" : "Inactivo"}</span>
                    </td>
                    <td className="suave">{u.created_at ? fechaCorta(u.created_at) : "—"}</td>
                    <td className="derecha">
                      <button
                        className="btn btn-fantasma btn-pequeno"
                        onClick={() => alternar(u)}
                        disabled={u.id === usuario?.id}
                        title={u.id === usuario?.id ? "No puedes desactivar tu propia cuenta" : undefined}
                      >
                        {u.activo ? "Desactivar" : "Activar"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {nuevo && (
        <Modal titulo="Nuevo usuario" onClose={() => setNuevo(false)}>
          <form onSubmit={crear}>
            <label htmlFor="u-email">Correo</label>
            <input id="u-email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
            <label htmlFor="u-pass">Contraseña (mínimo 6 caracteres)</label>
            <input id="u-pass" type="password" required minLength={6} value={password} onChange={(e) => setPassword(e.target.value)} />
            <label htmlFor="u-rol">Rol</label>
            <select id="u-rol" value={rol} onChange={(e) => setRol(e.target.value)}>
              <option value="especialista">Especialista</option>
              <option value="coordinador">Coordinación</option>
              <option value="admin">Administrador (con segundo factor)</option>
            </select>
            <div className="modal-pie">
              <button type="button" className="btn btn-fantasma" onClick={() => setNuevo(false)}>
                Cancelar
              </button>
              <button type="submit" className="btn btn-primario" disabled={!email || password.length < 6}>
                Crear
              </button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
