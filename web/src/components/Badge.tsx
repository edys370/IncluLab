const CLASES: Record<string, string> = {
  Registrado: "b-gris",
  "Con consentimiento": "b-azul",
  "En evaluación": "b-ambar",
  "Perfil aprobado": "b-teal",
  "Informe aprobado": "b-verde",
  Entrega: "b-verde-fuerte",
  Revocado: "b-rojo",
  borrador: "b-gris",
  aprobado: "b-verde",
  generado: "b-azul",
  activo: "b-verde",
};

const TEXTOS: Record<string, string> = {
  borrador: "En preparación",
  aprobado: "Aprobado",
  generado: "Generado",
  activo: "Activo",
};

export default function Badge({ estado }: { estado: string }) {
  return <span className={`badge ${CLASES[estado] ?? "b-gris"}`}>{TEXTOS[estado] ?? estado}</span>;
}
