import { Plus, Trash2 } from "lucide-react";

export type Par = { clave: string; valor: string };

/** Convierte las filas en un objeto; los valores numéricos se guardan como número. */
export function paresAObjeto(pares: Par[]): Record<string, string | number> {
  const o: Record<string, string | number> = {};
  for (const p of pares) {
    const k = p.clave.trim();
    if (!k) continue;
    const n = Number(p.valor.replace(",", "."));
    o[k] = p.valor.trim() !== "" && !Number.isNaN(n) ? n : p.valor.trim();
  }
  return o;
}

export default function FilasClaveValor({
  titulo,
  pares,
  onChange,
  etiquetaClave = "Nombre",
  etiquetaValor = "Valor",
  ayuda,
}: {
  titulo: string;
  pares: Par[];
  onChange: (p: Par[]) => void;
  etiquetaClave?: string;
  etiquetaValor?: string;
  ayuda?: string;
}) {
  return (
    <fieldset>
      <legend>{titulo}</legend>
      {ayuda && <p className="suave nota">{ayuda}</p>}
      {pares.map((p, i) => (
        <div key={i} className="fila-form">
          <input
            aria-label={`${etiquetaClave} ${i + 1}`}
            placeholder={etiquetaClave}
            value={p.clave}
            onChange={(e) => onChange(pares.map((x, j) => (j === i ? { ...x, clave: e.target.value } : x)))}
          />
          <input
            aria-label={`${etiquetaValor} ${i + 1}`}
            placeholder={etiquetaValor}
            value={p.valor}
            onChange={(e) => onChange(pares.map((x, j) => (j === i ? { ...x, valor: e.target.value } : x)))}
          />
          <button
            type="button"
            className="icono"
            aria-label={`Quitar fila ${i + 1}`}
            onClick={() => onChange(pares.length > 1 ? pares.filter((_, j) => j !== i) : [{ clave: "", valor: "" }])}
          >
            <Trash2 size={16} aria-hidden="true" />
          </button>
        </div>
      ))}
      <button type="button" className="btn btn-fantasma btn-pequeno" onClick={() => onChange([...pares, { clave: "", valor: "" }])}>
        <Plus size={14} aria-hidden="true" /> Agregar fila
      </button>
    </fieldset>
  );
}
