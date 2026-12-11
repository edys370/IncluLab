"""Enums de dominio compartidos por los modelos SQLModel."""

from enum import Enum


class RolUsuario(str, Enum):
    ESPECIALISTA = "especialista"
    COORDINADOR = "coordinador"
    ADMIN = "admin"


class EstadoCaso(str, Enum):
    REGISTRADO = "Registrado"
    CON_CONSENTIMIENTO = "Con consentimiento"
    EN_EVALUACION = "En evaluación"
    PERFIL_APROBADO = "Perfil aprobado"
    INFORME_APROBADO = "Informe aprobado"
    ENTREGA = "Entrega"
    REVOCADO = "Revocado"


class AceptadoPor(str, Enum):
    PERSONA = "persona"
    REPRESENTANTE = "representante"


class TipoDocumentoConsentimiento(str, Enum):
    TEXTO = "texto"
    LECTURA_FACIL = "lectura_facil"
    AUDIO = "audio"
    VIDEO_LSEC = "video_lsec"


class TipoFactorEntorno(str, Enum):
    FACILITADOR = "facilitador"
    BARRERA = "barrera"


class TipoInteresLaboral(str, Enum):
    VOZ = "voz"
    TEXTO = "texto"
    PICTOGRAMA = "pictograma"


class FasePregunta(str, Enum):
    APERTURA = "apertura"
    EXPERIENCIA = "experiencia"
    SITUACIONES = "situaciones"
    CIERRE = "cierre"


class EstadoEntrevista(str, Enum):
    PENDIENTE = "pendiente"
    EN_CURSO = "en_curso"
    COMPLETADA = "completada"
    EN_PAUSA = "en_pausa"


class ModalidadEntrevista(str, Enum):
    VOZ = "voz"
    TEXTO = "texto"
    LECTURA_FACIL = "lectura_facil"


class TipoContenidoVersion(str, Enum):
    PREGUNTA = "pregunta"
    RUBRICA = "rubrica"
    ESCENARIO = "escenario"
    PUESTO = "puesto"
    AJUSTE = "ajuste"
    PESO = "peso"
    ESQUEMA_FICHA = "esquema_ficha"


class EstadoEstacion(str, Enum):
    ONLINE = "online"
    OFFLINE = "offline"


class EstadoEjecucion(str, Enum):
    INICIADA = "iniciada"
    EN_CURSO = "en_curso"
    COMPLETADA = "completada"
    DETENIDA = "detenida"


class EstadoPuesto(str, Enum):
    ACTIVO = "activo"
    BORRADOR = "borrador"


class EstadoInforme(str, Enum):
    BORRADOR = "borrador"
    APROBADO = "aprobado"
    ENTREGADO = "entregado"


# Variables protegidas excluidas del cálculo de compatibilidad (RF-35).
VARIABLES_PROTEGIDAS = frozenset({"edad", "sexo", "tipo_discapacidad", "etnia"})
