"""SQLModel database models (T2 owns full models; minimal placeholders for scaffolding)."""
import datetime
from uuid import uuid4

from sqlmodel import SQLModel, Field
from datetime import datetime
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    email: str = Field(index=True, unique=True)
    password_hash: str
    rol: str
    activo: bool = True
    two_factor_secret: str | None = None
    intentos_fallidos: int = 0
    bloqueado_hasta: str | None = None
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class Session(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    usuario_id: str
    token_hash: str
    activo: bool = True
    expira_en: str
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class Caso(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    codigo_seudonimo: str = Field(index=True, unique=True)
    estado: str = "Con consentimiento"
    especialista_id: str | None = None
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class CasoHistorial(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    caso_id: str
    estado_origen: str | None = None
    estado_destino: str
    usuario_id: str
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    detalle: str = ""


class Consentimiento(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    caso_id: str
    version: str
    alcance: str
    aceptado_por: str
    aceptado_en: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    revocado_en: str | None = None
    tipo_documento: str | None = None


class FichaFuncional(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    caso_id: str
    version: int = 1
    datos: str
    created_by: str
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class FactorEntorno(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    ficha_id: str
    codigo: str
    tipo: str
    descripcion: str | None = None


class InteresLaboral(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    ficha_id: str
    tipo: str
    contenido: str
    transcript: str | None = None
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class Entrevista(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    caso_id: str
    estado: str = "pendiente"
    modalidad: str = "voz"
    iniciada_en: str | None = None
    terminada_en: str | None = None


class EntrevistaTurno(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    entrevista_id: str
    pregunta_id: str
    respuesta_texto: str | None = None
    respuesta_audio_path: str | None = None
    transcript: str
    timestamp_inicio: str
    timestamp_fin: str
    cita: str | None = None
    resumen: str
    correccion_usuario: bool = False


class PreguntaBanco(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    fase: str
    texto_original: str
    dimension: str | None = None
    version: int = 1
    activo: bool = True


class ContenidoVersion(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    tipo: str
    version: int
    datos: str
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    activo: bool = True


class Escenario(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    nombre: str
    instrucciones: str
    duracion_seg: int
    mediciones: str
    reglas_seguridad: str | None = None
    version: int = 1
    activo: bool = True


class EstacionJetson(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    nombre: str
    ip: str
    estado: str = "online"
    ultimo_heartbeat: str | None = None
    version_agente: str | None = None


class EstacionEjecucion(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    caso_id: str
    escenario_id: str
    estacion_id: str
    estado: str = "iniciada"
    consentimiento_video: bool = False
    video_path: str | None = None
    mediciones: str
    iniciada_en: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    terminada_en: str | None = None


class PerfilFuncional(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    caso_id: str
    version: int = 1
    dimensiones: str
    texto_borrador: str | None = None
    aprobado: bool = False
    aprobado_por: str | None = None
    aprobado_en: str | None = None


class Puesto(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    codigo: str = Field(index=True, unique=True)
    nombre: str
    demandas: str
    condiciones_entorno: str | None = None
    fuente: str
    estado: str = "activo"
    version: int = 1


class AjusteRazonable(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    dimension: str
    limitacion: str
    descripcion: str
    costo_estimado: str | None = None
    referencia: str
    activo: bool = True


class Compatibilidad(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    perfil_id: str
    puesto_id: str
    puntaje: int = 0
    con_ajustes: bool = False
    desglose: str
    brechas: str
    ajustes_sugeridos: str
    motivo_descarte: str | None = None
    creado_en: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class Informe(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    caso_id: str
    perfil_id: str
    estado: str = "borrador"
    contenido_html: str | None = None
    pdf_path: str | None = None
    aprobado_por: str | None = None
    aprobado_en: str | None = None


class Auditoria(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    usuario_id: str
    accion: str
    entidad: str
    entidad_id: str
    detalle: str
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class EstadisticaAgregada(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    tipo: str
    periodo: str
    datos: str


class ExportacionCSV(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    usuario_id: str
    periodo: str
    ruta_archivo: str
    filas_exportadas: int
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())