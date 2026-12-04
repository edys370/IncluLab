export function txt(v: unknown): string {
  if (v === null || v === undefined) return "—";
  if (typeof v === "string" || typeof v === "number" || typeof v === "boolean") return String(v);
  try {
    return JSON.stringify(v);
  } catch {
    return String(v);
  }
}

export function etiqueta(clave: string): string {
  const t = clave.replace(/_/g, " ");
  return t.charAt(0).toUpperCase() + t.slice(1);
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
