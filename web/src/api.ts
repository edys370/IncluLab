const BASE = "/api/v1";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

let onUnauthorized: (() => void) | null = null;
export function setUnauthorizedHandler(fn: () => void) {
  onUnauthorized = fn;
}

export function getToken(): string | null {
  return sessionStorage.getItem("token");
}

export async function api<T>(
  ruta: string,
  opciones: { method?: string; body?: unknown } = {}
): Promise<T> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  const token = getToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;

  let resp: Response;
  try {
    resp = await fetch(BASE + ruta, {
      method: opciones.method ?? "GET",
      headers,
      body: opciones.body !== undefined ? JSON.stringify(opciones.body) : undefined,
    });
  } catch {
    throw new ApiError("No pudimos conectar con el servidor. Revisa tu conexión e inténtalo de nuevo.", 0);
  }

  if (resp.status === 204) return null as T;
  const data = await resp.json().catch(() => ({}));

  if (!resp.ok) {
    if (resp.status === 401 && token && onUnauthorized) onUnauthorized();
    const detalle = (data as { message?: string; detail?: unknown }).message ?? (data as { detail?: unknown }).detail;
    const msg =
      typeof detalle === "string"
        ? detalle
        : Array.isArray(detalle)
          ? "Revisa los datos ingresados."
          : `Error ${resp.status}`;
    throw new ApiError(msg, resp.status);
  }
  return data as T;
}

export async function descargar(ruta: string, nombre: string): Promise<void> {
  const headers: Record<string, string> = {};
  const token = getToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;
  let resp: Response;
  try {
    resp = await fetch(BASE + ruta, { headers });
  } catch {
    throw new ApiError("No hay conexión con el servidor.", 0);
  }
  if (!resp.ok) throw new ApiError(`No se pudo descargar (error ${resp.status}).`, resp.status);
  const blob = await resp.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = nombre;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export async function subirAudio(
  blob: Blob,
  nombre: string
): Promise<{ audio_path: string; filename: string; size_bytes: number }> {
  const headers: Record<string, string> = {};
  const token = getToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;
  const datos = new FormData();
  datos.append("file", blob, nombre);
  let resp: Response;
  try {
    resp = await fetch(BASE + "/entrevistas/audio", { method: "POST", headers, body: datos });
  } catch {
    throw new ApiError("No pudimos conectar con el servidor. Revisa tu conexión e inténtalo de nuevo.", 0);
  }
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    const m = (data as { message?: string }).message;
    throw new ApiError(typeof m === "string" ? m : "No se pudo subir el audio.", resp.status);
  }
  return data as { audio_path: string; filename: string; size_bytes: number };
}

/** Descarga un audio protegido (la API pide sesión) y devuelve una URL local para reproducirlo. */
export async function obtenerAudioUrl(rutaApi: string): Promise<string> {
  const headers: Record<string, string> = {};
  const token = getToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;
  const resp = await fetch(rutaApi, { headers });
  if (!resp.ok) throw new ApiError("No se pudo cargar el audio de la pregunta.", resp.status);
  return URL.createObjectURL(await resp.blob());
}
