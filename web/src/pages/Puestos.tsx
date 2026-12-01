import { useCallback, useEffect, useMemo, useState } from "react";
import { Search } from "lucide-react";
import { api } from "../api";
import type { Puesto } from "../types";
import { Cargando, ErrorMsg, Vacio } from "../components/Estado";

export default function Puestos() {
  const [puestos, setPuestos] = useState<Puesto[] | null>(null);
  const [error, setError] = useState("");
  const [buscar, setBuscar] = useState("");

  const cargar = useCallback(async () => {
    setError("");
    try {
      setPuestos(await api<Puesto[]>("/puestos"));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Error al cargar");
    }
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  const visibles = useMemo(
    () =>
      (puestos ?? []).filter((p) =>
        `${p.nombre} ${p.codigo}`.toLowerCase().includes(buscar.trim().toLowerCase())
      ),
    [puestos, buscar]
  );

  return (
    <>
      <header className="cabecera">
        <div>
          <h1>Catálogo de puestos</h1>
          <p className="suave">Puestos de trabajo y las demandas funcionales de cada uno.</p>
        </div>
      </header>

      <section className="tarjeta">
        <div className="filtros">
          <div className="buscador">
            <Search size={16} aria-hidden="true" />
            <label htmlFor="buscarp" className="solo-lector">
              Buscar puesto
            </label>
            <input
              id="buscarp"
              type="search"
              placeholder="Buscar por nombre o código"
              value={buscar}
              onChange={(e) => setBuscar(e.target.value)}
            />
          </div>
        </div>

        {error && <ErrorMsg mensaje={error} onReintentar={cargar} />}
        {!error && !puestos && <Cargando />}
        {puestos && visibles.length === 0 && (
          <Vacio
            titulo={puestos.length === 0 ? "El catálogo está vacío" : "Sin resultados"}
            texto={
              puestos.length === 0
                ? "Coordinación cargará los puestos para el pilotaje (mínimo 30)."
                : "Prueba con otro término."
            }
          />
        )}
        {visibles.length > 0 && (
          <ul className="rejilla-puestos">
            {visibles.map((p) => (
              <li key={p.id} className="puesto">
                <div className="puesto-cab">
                  <h3>{p.nombre}</h3>
                  <span className="codigo">{p.codigo}</span>
                </div>
                <div className="chips">
                  {Object.entries(p.demandas).length === 0 && <span className="suave">Sin demandas definidas</span>}
                  {Object.entries(p.demandas).map(([k, v]) => (
                    <span key={k} className="chip">
                      {k.replace(/_/g, " ")}: <strong>{String(v)}</strong>
                    </span>
                  ))}
                </div>
                <div className="puesto-pie">
                  <span className={`badge ${p.estado === "activo" ? "b-verde" : "b-gris"}`}>{p.estado}</span>
                  {p.fuente && <span className="suave">Fuente: {p.fuente}</span>}
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>
    </>
  );
}
