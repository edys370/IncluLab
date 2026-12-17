const ETIQUETAS: Record<string, string> = {
  fuente: "Fuente",
  version: "Versión",
  estacion_jetson: "Estación",
  ficha_funcional: "Ficha funcional",
  perfil_funcional: "Perfil funcional",
  entrevista_turno: "Respuesta de entrevista",
  estacion_ejecucion: "Práctica en estación",
  contenido_version: "Contenido",
  ajuste_razonable: "Ajuste razonable",
  exportacion_csv: "Exportación de datos",
  borrador: "En preparación",
  activo: "Activo",
  inactivo: "Inactivo",
  online: "En línea",
  offline: "Sin conexión",
  con_ajustes: "Con ajustes",
  sin_ajustes: "Sin ajustes",
  estado_origen: "Estado anterior",
  estado_destino: "Estado nuevo",
  motivo: "Motivo",
  caso_id: "Caso",
  ejecucion_id: "Práctica",
  duracion_seg: "Duración (segundos)",
};

export function etiqueta(clave: string): string {
  const conocida = ETIQUETAS[clave];
  if (conocida) return conocida;
  const t = clave.replace(/_/g, " ").trim();
  return t.charAt(0).toUpperCase() + t.slice(1);
}

export function txt(v: unknown): string {
  if (v === null || v === undefined || v === "") return "—";
  if (typeof v === "boolean") return v ? "Sí" : "No";
  if (typeof v === "number") return v.toLocaleString("es-EC");
  if (typeof v === "string") return ETIQUETAS[v] ?? v;
  if (Array.isArray(v)) return v.length === 0 ? "—" : v.map((x) => txt(x)).join(", ");
  if (typeof v === "object") {
    const e = Object.entries(v as Record<string, unknown>);
    return e.length === 0 ? "—" : e.map(([k, x]) => `${etiqueta(k)}: ${txt(x)}`).join(" · ");
  }
  return String(v);
}

/** Muestra un objeto cualquiera como lista de datos (clave: valor). */
export function Registro({ datos }: { datos: Record<string, unknown> | null | undefined }) {
  const entradas = Object.entries(datos ?? {});
  if (entradas.length === 0) return <p className="suave">Sin datos.</p>;
  return (
    <dl className="datos">
      {entradas.map(([k, v]) => (
        <div key={k} className="dato-fila">
          <dt>{etiqueta(k)}</dt>
          <dd>{txt(v)}</dd>
        </div>
      ))}
    </dl>
  );
}

/** Lista de objetos (brechas, ajustes) con sus campos. */
export function ListaObjetos({ items, vacio }: { items: Record<string, unknown>[]; vacio: string }) {
  if (!items || items.length === 0) return <p className="suave">{vacio}</p>;
  return (
    <ul className="lista-obj">
      {items.map((it, i) => (
        <li key={i}>
          <Registro datos={it} />
        </li>
      ))}
    </ul>
  );
}
