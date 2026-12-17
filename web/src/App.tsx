import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./auth";
import Layout from "./components/Layout";
import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import Casos from "./pages/Casos";
import CasoDetalle from "./pages/CasoDetalle";
import Puestos from "./pages/Puestos";
import Ficha from "./pages/Ficha";
import Entrevista from "./pages/Entrevista";
import Perfil from "./pages/Perfil";
import Compatibilidad from "./pages/Compatibilidad";
import Informe from "./pages/Informe";
import Estaciones from "./pages/Estaciones";
import Ajustes from "./pages/Ajustes";
import Usuarios from "./pages/Usuarios";
import Auditoria from "./pages/Auditoria";
import Estadisticas from "./pages/Estadisticas";
import Contenido from "./pages/Contenido";
import Ayuda from "./pages/Ayuda";

export default function App() {
  const { usuario } = useAuth();

  if (!usuario) {
    return (
      <Routes>
        <Route path="*" element={<Login />} />
      </Routes>
    );
  }

  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="casos" element={<Casos />} />
        <Route path="casos/:id" element={<CasoDetalle />} />
        <Route path="casos/:id/ficha" element={<Ficha />} />
        <Route path="casos/:id/entrevista" element={<Entrevista />} />
        <Route path="casos/:id/perfil" element={<Perfil />} />
        <Route path="casos/:id/compatibilidad" element={<Compatibilidad />} />
        <Route path="casos/:id/informe" element={<Informe />} />
        <Route path="puestos" element={<Puestos />} />
        <Route path="estaciones" element={<Estaciones />} />
        <Route path="ajustes" element={<Ajustes />} />
        <Route path="ayuda" element={<Ayuda />} />
        {(usuario.rol === "coordinador" || usuario.rol === "admin") && (
          <Route path="estadisticas" element={<Estadisticas />} />
        )}
        {(usuario.rol === "coordinador" || usuario.rol === "admin") && (
          <Route path="contenido" element={<Contenido />} />
        )}
        {usuario.rol === "admin" && <Route path="usuarios" element={<Usuarios />} />}
        {usuario.rol === "admin" && <Route path="auditoria" element={<Auditoria />} />}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
