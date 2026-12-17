export function fechaCorta(iso: string): string {
  return new Date(iso).toLocaleDateString("es-EC", { day: "2-digit", month: "short", year: "numeric" });
}

export function fechaHora(iso: string): string {
  return new Date(iso).toLocaleString("es-EC", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function hace(iso: string): string {
  const seg = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000);
  if (seg < 60) return "hace un momento";
  const min = Math.floor(seg / 60);
  if (min < 60) return `hace ${min} min`;
  const h = Math.floor(min / 60);
  if (h < 24) return `hace ${h} h`;
  const d = Math.floor(h / 24);
  return d === 1 ? "ayer" : `hace ${d} días`;
}

export function rolLegible(rol: string): string {
  const mapa: Record<string, string> = {
    especialista: "Especialista",
    coordinador: "Coordinación",
    admin: "Administrador",
  };
  return mapa[rol] ?? rol;
}

const ACCIONES: Record<string, string> = {
  login: "Inició sesión",
  logout: "Cerró sesión",
  crear_caso: "Creó un caso",
  cambiar_estado: "Cambió el estado de un caso",
  reasignar_caso: "Reasignó un caso",
  registrar_consentimiento: "Registró un consentimiento",
  revocar_consentimiento: "Revocó un consentimiento",
  actualizar_ficha: "Actualizó una ficha funcional",
  agregar_codigo_cif: "Agregó un código al catálogo CIF",
  iniciar_entrevista: "Inició una entrevista",
  registrar_turno: "Registró una respuesta de entrevista",
  solicitar_ayuda: "Una persona pidió ayuda",
  atender_ayuda: "Atendió una solicitud de ayuda",
  asignar_escenario: "Asignó un escenario a una estación",
  guardar_mediciones: "Guardó mediciones",
  parada_emergencia: "Detuvo una estación",
  crear_escenario: "Creó un escenario",
  actualizar_escenario: "Actualizó un escenario",
  aprobar_perfil: "Aprobó un perfil",
  calcular_compatibilidad: "Calculó la compatibilidad",
  descartar_compatibilidad: "Descartó un puesto sugerido",
  generar_pdf: "Generó un informe en PDF",
  aprobar_informe: "Aprobó un informe",
  crear_puesto: "Creó un puesto",
  actualizar_puesto: "Actualizó un puesto",
  importar_puesto_onet: "Importó puestos",
  crear_ajuste: "Creó un ajuste razonable",
  crear_usuario: "Creó un usuario",
  actualizar_usuario: "Actualizó un usuario",
  exportar_csv: "Exportó datos anonimizados",
  crear_contenido_version: "Creó una versión de contenido",
  activar_contenido_version: "Activó una versión de contenido",
};

const ENTIDADES: Record<string, string> = {
  caso: "Caso",
  consentimiento: "Consentimiento",
  ficha_funcional: "Ficha funcional",
  entrevista: "Entrevista",
  entrevista_turno: "Respuesta de entrevista",
  estacion_jetson: "Estación",
  estacion_ejecucion: "Práctica en estación",
  escenario: "Escenario",
  perfil_funcional: "Perfil",
  compatibilidad: "Compatibilidad",
  informe: "Informe",
  puesto: "Puesto",
  ajuste_razonable: "Ajuste razonable",
  usuario: "Usuario",
  contenido_version: "Contenido",
  exportacion_csv: "Exportación",
};

export function accionLegible(a: string): string {
  return ACCIONES[a] ?? a.replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase());
}

export function entidadLegible(e: string): string {
  return ENTIDADES[e] ?? e.replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase());
}

export const ENTIDADES_LISTA: [string, string][] = Object.entries(ENTIDADES);
