import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./auth";
import Layout from "./components/Layout";
import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import Casos from "./pages/Casos";
import CasoDetalle from "./pages/CasoDetalle";
import Puestos from "./pages/Puestos";
import Ficha from "./pages/Ficha";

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
        <Route path="puestos" element={<Puestos />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
