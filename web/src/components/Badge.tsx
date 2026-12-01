const CLASES: Record<string, string> = {
  Registrado: "b-gris",
  "Con consentimiento": "b-azul",
  "En evaluación": "b-ambar",
  "Perfil aprobado": "b-teal",
  "Informe aprobado": "b-verde",
  Entrega: "b-verde-fuerte",
  Revocado: "b-rojo",
};

export default function Badge({ estado }: { estado: string }) {
  return <span className={`badge ${CLASES[estado] ?? "b-gris"}`}>{estado}</span>;
}
