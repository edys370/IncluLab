export type Usuario = { id: string; email: string; rol: string };

export type Caso = {
  id: string;
  codigo_seudonimo: string;
  estado: string;
  especialista_id: string | null;
  actualizado_en: string;
};

export type CasoHistorial = {
  id: string;
  estado_origen: string | null;
  estado_destino: string;
  usuario_id: string;
  timestamp: string;
  detalle: Record<string, unknown> | null;
};

export type CasoDetalle = {
  id: string;
  codigo_seudonimo: string;
  estado: string;
  especialista_id: string | null;
  created_at: string;
  updated_at: string;
  ultimo_historial: CasoHistorial | null;
};

export type Puesto = {
  id: string;
  codigo: string;
  nombre: string;
  demandas: Record<string, unknown>;
  condiciones_entorno: Record<string, unknown> | null;
  fuente: string | null;
  estado: string;
  version: number;
};

// Flujo de estados de un caso (coincide con la máquina de estados de la API).
export const FLUJO = [
  "Registrado",
  "Con consentimiento",
  "En evaluación",
  "Perfil aprobado",
  "Informe aprobado",
  "Entrega",
] as const;

export const REVOCADO = "Revocado";

export const SIGUIENTE: Record<string, string | null> = {
  Registrado: "Con consentimiento",
  "Con consentimiento": "En evaluación",
  "En evaluación": "Perfil aprobado",
  "Perfil aprobado": "Informe aprobado",
  "Informe aprobado": "Entrega",
  Entrega: null,
  Revocado: null,
};

export type Pregunta = { pregunta_id: string; texto: string; fase: string; audio_url?: string | null };
export type Estacion = {
  id: string;
  nombre: string;
  ip: string;
  estado: string;
  ultimo_heartbeat: string | null;
  version_agente: string | null;
};
export type Rol = "especialista" | "coordinador" | "admin";
