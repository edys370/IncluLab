# 00_ARCHITECTURE_EDISSON.md

Especificación de arquitectura y entregables asignados a **Edisson Morocho (Backend)**.
Metodología: Spec-Driven Development (SDD) + Test-Driven Development (TDD).

## 1. Propósito de este documento

Centralizar, en un solo lugar, todas las entregas bajo responsabilidad directa de Edisson Morocho en el proyecto INCLULAB-AI, con la arquitectura técnica necesaria para que los agentes paralelos T2 (DB & Modelos), T3 (Lógica de Negocio y Endpoints) y T4 (Tests TDD y Docker Compose) avancen sin conflictos de archivos compartidos.

No se planifica aquí la implementación del Frontend (responsabilidad de Cristian). El Frontend se usa únicamente como referencia para definir los contratos de integración (endpoints REST, payloads JSON, códigos de respuesta) que el Backend debe exponer.

## 2. Resumen de entregas asignadas a Edisson Morocho

Toda la parte Backend, Base de Datos, IA local, Jetson, despliegue y operaciones del sistema INCLULAB-AI.

### 2.1 RFs asignadas a Edisson (backend)

| Módulo | RFs | Prioridad | Alcance backend |
|--------|-----|-----------|-----------------|
| M1 Identidad, casos y consentimiento | RF-01, RF-02, RF-03, RF-04, RF-05 | Debe | Auth, roles, 2FA admin, bloqueo 5 intentos, seudonimización, estado de casos, auditoría, reasignación |
| M2 Ficha funcional (CIF) | RF-06, RF-07, RF-08, RF-09, RF-10, RF-11 | Debe/Debería | Modelos y endpoints ficha CIF, calificadores 0-4, búsqueda códigos en español, factores entorno, versionado, esquema dinámico |
| M3 Entrevista simulada adaptativa | RF-12, RF-13, RF-14, RF-15, RF-16, RF-17, RF-18 | Debe/Debería/Podría | Motor entrevista por fases, Ollama, filtro preguntas prohibidas, faster-whisper con marcas tiempo, Piper TTS, resúmenes con citas, eventos ayuda |
| M4 Escenarios en estaciones físicas | RF-19, RF-20, RF-21, RF-22, RF-23, RF-24, RF-25 | Debe/Debería | Agente Jetson (registro HTTPS, recepción escenario, captura cámara/mic, MediaPipe+OpenCV), video condicional, parada emergencia, logging manual, stream, heartbeat |
| M5 Perfil funcional-laboral | RF-26, RF-27, RF-28 | Debe/Debería | Motor integración ficha+entrevista+escenarios con trazabilidad, borrador LLM lenguaje claro, endpoint aprobación y bloqueo |
| M6 Puestos, demandas y ajustes | RF-29, RF-30, RF-31 | Debe/Podría | Schema y CRUD catálogo puestos, biblioteca ajustes razonables JAN, importador O*NET borrador |
| M7 Compatibilidad laboral | RF-32, RF-33, RF-34, RF-35 | Debe | Motor determinista 0-100 sin/con ajustes, desglose brechas, explicabilidad, exclusión variables protegidas (tests automáticos), registro descartes/agregados |
| M8 Informes y panel del especialista | RF-36, RF-37, RF-38, RF-39 | Debe/Debería | Endpoints pendientes especialista, generación PDF accesible WeasyPrint, versión lectura fácil, agregación anonimizada estadísticas (grupos ≥5) |
| M9 Administración, contenido y auditoría | RF-40, RF-41, RF-42, RF-43, RF-44 | Debe/Debería | Gestión usuarios/roles, cierre sesiones al desactivar, bitácora inmutable, editor versionado contenido, heartbeat estaciones, exportador CSV anonimizado |

### 2.2 RNFs asignadas a Edisson

- RNF-06 Privacidad (sin datos a externos, IA local)
- RNF-07 Seguridad (HTTPS, Argon2, disco cifrado, 2FA admin)
- RNF-08 Mínimo privilegio por rol (tests automáticos de permisos)
- RNF-09 Equidad (rúbricas y cálculo sin penalizar rasgos discapacidad)
- RNF-10 Medición equidad (cuánto corrige el especialista a la IA)
- RNF-12 Rendimiento IA (respuesta ≤3s en entrevista)
- RNF-13 Rendimiento Jetson (≥15 fps video análisis)
- RNF-15 Disponibilidad (modo manual si falla Jetson o LLM)
- RNF-16 Respaldo (pg_dump diario + restauración mensual probada)
- RNF-17 Mantenibilidad (cobertura ≥70% API y motores, CI verde)
- RNF-18 Instalación (comando único + manual de operación)
- RNF-19 Trazabilidad IA (modelo, versión prompt, versión contenido por salida)
- RNF-20 Idioma español vocabulario Ecuador (compartido con Cristian)

## 3. Esquema relacional de Base de Datos (PostgreSQL + JSONB)

Tecnología: SQLModel + Alembic + PostgreSQL. Uso de JSONB para respuestas y mediciones variables.

### 3.1 Tablas (22 tablas)

| Tabla | Propósito | Columnas clave |
|-------|-----------|----------------|
| `usuario` | Usuarios del sistema (especialista, coordinación, admin) | id PK, email unique, password_hash (Argon2), rol enum, activo bool, two_factor_secret, intentos_fallidos int, bloqueado_hasta timestamp, creado_en, actualizado_en |
| `sesion` | Sesiones activas y revocación | id PK, usuario_id FK, token_hash unique, activo bool, expira_en, creado_en |
| `caso` | Caso de persona evaluada con código seudónimo | id PK, codigo_seudonimo unique, estado enum (Registrado, Con consentimiento, En evaluación, Perfil aprobado, Informe aprobado, Entrega, Revocado), especialista_id FK, creado_en, actualizado_en |
| `caso_historial` | Transiciones de estado de caso (auditoría) | id PK, caso_id FK, estado_origen enum, estado_destino enum, usuario_id FK, timestamp, detalle JSONB |
| `consentimiento` | Consentimiento informado registrado/revocado | id PK, caso_id FK unique, version, alcance JSONB (texto/audio/video_lsec/lectura_facil), aceptado_por enum (persona|representante), aceptado_en timestamp, revocado_en timestamp, tipo_documento |
| `ficha_funcional` | Ficha CIF con códigos y calificadores 0-4 | id PK, caso_id FK, version, datos JSONB (códigos CIF + calificadores), creado_por FK, creado_en, actualizado_en |
| `factor_entorno` | Facilitadores y barreras del entorno | id PK, ficha_id FK, codigo, tipo enum (facilitador|barrera), descripcion |
| `interes_laboral` | Intereses y preferencias laborales | id PK, ficha_id FK, tipo enum (voz|texto|pictograma), contenido, transcript, timestamp |
| `pregunta_banco` | Banco de preguntas de entrevista | id PK, fase enum (apertura|experiencia|situaciones|cierre), texto_original, dimension, version, activo bool |
| `entrevista` | Entrevista simulada por caso | id PK, caso_id FK, estado enum (pendiente|en_curso|completada), modalidad enum (voz|texto|lectura_facil), iniciada_en, terminada_en |
| `entrevista_turno` | Turnos de pregunta/respuesta | id PK, entrevista_id FK, pregunta_id FK, respuesta_texto, respuesta_audio_path, transcript, timestamp_inicio, timestamp_fin, cita, resumen, correccion_usuario bool |
| `contenido_version` | Versionado de contenido (preguntas, rúbricas, escenarios, puestos, ajustes, pesos) | id PK, tipo enum, version, datos JSONB, creado_en, activo bool |
| `escenario` | Escenario de estación física | id PK, nombre, instrucciones JSONB (texto/audio/video/pictogramas), duracion_seg, mediciones JSONB, reglas_seguridad JSONB, version, activo bool |
| `estacion_jetson` | Registro de estaciones Jetson | id PK, nombre, ip, estado enum (online|offline), ultimo_heartbeat, version_agente |
| `estacion_ejecucion` | Ejecución de escenario en estación | id PK, caso_id FK, escenario_id FK, estacion_id FK, estado enum (iniciada|en_curso|completada|detenida), consentimiento_video bool, video_path, mediciones JSONB, iniciada_en, terminada_en |
| `perfil_funcional` | Perfil funcional-laboral integrado | id PK, caso_id FK, version, dimensiones JSONB (con trazabilidad a fuente), texto_borrador, aprobado bool, aprobado_por FK, aprobado_en timestamp |
| `puesto` | Catálogo de puestos con demandas | id PK, codigo unique, nombre, demandas JSONB, condiciones_entorno JSONB, fuente, estado enum (activo|borrador), version |
| `ajuste_razonable` | Biblioteca de ajustes razonables JAN | id PK, dimension, limitacion, descripcion, costo_estimado, referencia, activo bool |
| `compatibilidad` | Resultado compatibilidad perfil-puesto | id PK, perfil_id FK, puesto_id FK, puntaje int (0-100), con_ajustes bool, desglose JSONB, brechas JSONB, ajustes_sugeridos JSONB, motivo_descarte, creado_en |
| `informe` | Informe final PDF accesible | id PK, caso_id FK, perfil_id FK, estado enum (borrador|aprobado|entregado), contenido_html, pdf_path, aprobado_por FK, aprobado_en timestamp |
| `auditoria` | Bitácora de auditoría inmutable | id PK, usuario_id FK, accion, entidad, entidad_id, detalle JSONB, timestamp PK-like |
| `estadistica_agregada` | Estadísticas anonimizadas (grupos ≥5) | id PK, tipo, periodo, datos JSONB |
| `exportacion_csv` | Registro de exportaciones anonimizadas | id PK, usuario_id FK, periodo, ruta_archivo, filas_exportadas int, creado_en |

### 3.2 Relaciones

- `usuario 1:N sesion` (sesion.usuario_id → usuario.id)
- `usuario 1:N caso` (caso.especialista_id → usuario.id)
- `usuario 1:N caso_historial` (usuario.id → caso_historial.usuario_id)
- `usuario 1:N perfil_funcional` (perfil_funcional.aprobado_por → usuario.id)
- `usuario 1:N informe` (informe.aprobado_por → usuario.id)
- `usuario 1:N exportacion_csv` (exportacion_csv.usuario_id → usuario.id)
- `caso 1:N caso_historial`
- `caso 1:1 consentimiento`
- `caso 1:N ficha_funcional`
- `caso 1:N entrevista`
- `caso 1:N estacion_ejecucion`
- `caso 1:N perfil_funcional`
- `caso 1:N informe`
- `ficha_funcional 1:N factor_entorno`
- `ficha_funcional 1:N interes_laboral`
- `entrevista 1:N entrevista_turno`
- `pregunta_banco 1:N entrevista_turno`
- `escenario 1:N estacion_ejecucion`
- `estacion_jetson 1:N estacion_ejecucion`
- `perfil_funcional 1:N compatibilidad`
- `puesto 1:N compatibilidad`

### 3.3 Índices

- `usuario(email)` UNIQUE
- `usuario(rol)`, `usuario(activo)`
- `caso(codigo_seudonimo)` UNIQUE
- `caso(estado)`, `caso(especialista_id)`, `caso(actualizado_en)`
- `caso_historial(caso_id)`, `caso_historial(timestamp)`
- `consentimiento(caso_id)` UNIQUE
- `consentimiento(revocado_en)` parcial (solo revocados)
- `ficha_funcional(caso_id)`, `ficha_funcional(version)`
- `entrevista(caso_id)`, `entrevista(estado)`
- `entrevista_turno(entrevista_id)`, `entrevista_turno(timestamp_inicio)`
- `estacion_ejecucion(caso_id)`, `estacion_ejecucion(estado)`
- `estacion_jetson(estado)`, `estacion_jetson(ultimo_heartbeat)`
- `perfil_funcional(caso_id)`, `perfil_funcional(aprobado)`
- `compatibilidad(perfil_id)`, `compatibilidad(puntaje DESC)`
- `informe(caso_id)`, `informe(estado)`
- `auditoria(timestamp)`, `auditoria(usuario_id)`, `auditoria(entidad, entidad_id)`
- **GIN** en columnas JSONB usadas para búsqueda: `ficha_funcional.datos`, `puesto.demandas`, `escenario.instrucciones`, `auditoria.detalle`, `estadistica_agregada.datos`
- **Full-text search (spanish)** sobre `puesto.nombre`, `puesto.codigo` y `ficha_funcional.datos` para búsqueda de códigos CIF por texto en español (RF-07).

## 4. Arquitectura en capas del Backend

```
app/
  main.py                  # FastAPI app, lifespan, middleware global
  core/
    config.py              # Variables de entorno, settings
    security.py            # Argon2 password hash, JWT/token, rate limiting
    deps.py                # Dependencias: get_db, get_current_user, require_role
    errors.py              # Excepciones personalizadas y mapeo a códigos HTTP
  db/
    session.py             # SQLAlchemy engine, session factory
    base.py                # SQLModel metadata base
  models/                  # SQLModel tablas (definidas en 01_DB_SCHEMA.md)
  schemas/                 # Pydantic request/response por endpoint (02_BACKEND_API.md)
  repositories/            # Acceso a datos por agregado (CasosRepo, PerfilesRepo, …)
  services/                # Lógica de negocio pura:
    auth_service.py
    caso_service.py        # máquina de estados RF-01..RF-05
    ficha_service.py       # ficha CIF, versionado, búsqueda CIF RF-06..RF-11
    entrevista_service.py  # motor entrevista adaptativa RF-12..RF-17
    ia_service.py          # cliente Ollama, prompts, resúmenes RF-13, RF-16
    stt_service.py         # faster-whisper con marcas tiempo RF-15
    tts_service.py         # Piper TTS RF-15, RF-18
    filtro_prohibido.py    # filtro preguntas RF-14
    perfil_service.py      # integración perfil, borrador LLM RF-26..RF-28
    puesto_service.py      # CRUD puestos, ajustes, O*NET RF-29..RF-31
    compatibilidad_service.py  # motor determinista 0-100 RF-32..RF-35
    informe_service.py     # generación PDF WeasyPrint RF-37..RF-39
    admin_service.py       # usuarios, auditoría, exportación CSV RF-40..RF-44
    backup_service.py      # pg_dump orquestación RNF-16
  api/v1/
    routers/               # auth, casos, fichas, entrevistas, estaciones, perfiles, puestos, compatibilidad, informes, admin, estadisticas
  ia/
    ollama_client.py
    prompts/               # plantillas de prompts versionadas (RNF-19)
    evaluaciones/          # pruebas de equidad y rendimiento (RNF-09, RNF-10, RNF-12)
  workers/
    backup_worker.py       # backup diario pg_dump
    compatibilidad_worker.py # cálculos en segundo plano
  agente_estacion/         # servicio Jetson (registro HTTPS, heartbeat, escenario, parada)
tests/
  unit/
  integration/
  e2e/
alembic/                   # migraciones
seed/                      # datos semilla iniciales
docker-compose.yml
Dockerfile.api
Dockerfile.web
Dockerfile.jetson
Caddyfile
scripts/backup.sh
.github/workflows/ci.yml
```

### 4.1 Flujo de una petición (ejemplo: inicio de entrevista)

1. Frontend llama `POST /api/v1/entrevistas/{caso_id}/iniciar` con headers de auth.
2. `caso_service` valida estado caso (`Con consentimiento`) y existencia de consentimiento vigente (RF-03).
3. `entrevista_service` crea registro `entrevista`, selecciona preguntas del `pregunta_banco` por fase, aplica filtro prohibido (RF-14).
4. Respuesta devuelve primera pregunta y modalidad propuesta (RF-12).
5. Cada turno: `POST /api/v1/entrevistas/{id}/turnos` guarda respuesta, llama STT (`faster-whisper` con marcas tiempo RF-15), TTS (`Piper`), y resumen con citas (RF-16).
6. Evento `ayuda` emite señal al panel del especialista (<2s RF-17).
7. `auditoria` registra cada acción (RF-41).

## 5. Contratos API para el resto del equipo (Frontend - Cristian)

Todos los endpoints bajo `/api/v1`. Content-Type: `application/json`. Autenticación: Bearer token (JWT opcional o sesión). Códigos de respuesta estandarizados:

| Código | Significado | Uso típico |
|--------|-------------|------------|
| 200 | OK | GET exitoso, acción completada |
| 201 | Created | Recurso creado (POST) |
| 204 | No Content | DELETE o PUT exitoso sin body |
| 400 | Bad Request | Payload inválido o regla de negocio violada |
| 401 | Unauthorized | Token ausente o expirado |
| 403 | Forbidden | Rol no autorizado (mínimo privilegio RNF-08) |
| 404 | Not Found | Recurso no existe |
| 409 | Conflict | Transición de estado inválida (máquina de estados casos) |
| 422 | Unprocessable Entity | Error de validación de esquema Pydantic |
| 429 | Too Many Requests | Rate limiting (bloqueo 5 intentos RF-01) |

### 5.1 Autenticación (M1)

**POST /api/v1/auth/login**
- Request: `{ "email": "string", "password": "string", "rol": "especialista|coordinador|admin" }`
- Response 200: `{ "access_token": "string", "token_type": "bearer", "expires_in": int, "usuario": { "id": "uuid", "email": "string", "rol": "string" } }`
- Response 401: `{ "error": "credenciales_invalidas" }`
- Response 429: `{ "error": "cuenta_bloqueada", "bloqueado_hasta": "iso8601" }`

**POST /api/v1/auth/2fa/verify** (solo admin)
- Request: `{ "token": "string" }`
- Response 200: `{ "valido": true }`
- Response 403: `{ "error": "2fa_invalido" }`

**POST /api/v1/auth/logout**
- Response 204

### 5.2 Casos y consentimiento (M1, M3)

**GET /api/v1/casos**
- Query: `?estado=En evaluación&especialista_id=uuid&page=1&size=20`
- Response 200: `{ "items": [ { "id": "uuid", "codigo_seudonimo": "string", "estado": "string", "especialista_id": "uuid", "actualizado_en": "iso8601" } ], "total": int }`

**POST /api/v1/casos**
- Request: `{ "nombre_completo": "string", "documento": "string" }`
- Response 201: `{ "id": "uuid", "codigo_seudonimo": "string", "estado": "Registrado" }`

**GET /api/v1/casos/{caso_id}**
- Response 200: detalle caso + estado actual + último historial

**PATCH /api/v1/casos/{caso_id}/estado**
- Request: `{ "estado_destino": "Con consentimiento|En evaluación|Perfil aprobado|Informe aprobado|Entrega|Revocado", "motivo": "string" }`
- Response 200: `{ "caso_id": "uuid", "estado_origen": "string", "estado_destino": "string", "timestamp": "iso8601" }`
- Response 409: `{ "error": "transicion_no_valida" }` (máquina de estados RF-01..RF-05)

**POST /api/v1/casos/{caso_id}/consentimiento**
- Request: `{ "version": "string", "alcance": { "texto": true, "audio": true, "video_lsec": true, "lectura_facil": true }, "aceptado_por": "persona|representante" }`
- Response 201: `{ "consentimiento_id": "uuid", "aceptado_en": "iso8601" }`
- Response 409: `{ "error": "consentimiento_ya_existe" }`

**POST /api/v1/casos/{caso_id}/consentimiento/revocar**
- Response 200: `{ "caso_id": "uuid", "estado": "Revocado", "revocado_en": "iso8601" }`

**POST /api/v1/casos/{caso_id}/reasignar**
- Request: `{ "nuevo_especialista_id": "uuid", "motivo": "string" }`
- Response 200: `{ "caso_id": "uuid", "especialista_id": "uuid", "auditado_en": "iso8601" }`

### 5.3 Ficha funcional CIF (M2)

**GET /api/v1/fichas/{caso_id}**
- Response 200: `{ "ficha_id": "uuid", "version": int, "datos": { "cif_codes": { "d450": 2, ... } }, "factores_entorno": [ ... ], "intereses": [ ... ], "created_by": "uuid", "created_at": "iso8601" }`

**PUT /api/v1/fichas/{caso_id}**
- Request: `{ "datos": { ... }, "factores_entorno": [ { "codigo": "string", "tipo": "facilitador|barrera", "descripcion": "string" } ], "intereses": [ ... ] }`
- Response 200: ficha actualizada con nueva versión

**GET /api/v1/fichas/{caso_id}/versiones**
- Response 200: listado de versiones con quién cambió qué y cuándo (RF-10)

**GET /api/v1/cif/buscar?q=caminar**
- Response 200: `[ { "codigo": "d450", "descripcion": "caminar", "dominio": "movilidad" } ]` — primeros resultados (RF-07)

### 5.4 Entrevista simulada (M3)

**POST /api/v1/entrevistas/{caso_id}/iniciar**
- Request: `{ "modalidad": "voz|texto|lectura_facil" }`
- Response 201: `{ "entrevista_id": "uuid", "modalidad": "string", "primera_pregunta": { "pregunta_id": "uuid", "texto": "string", "fase": "apertura" }, "iniciada_en": "iso8601" }`

**POST /api/v1/entrevistas/{entrevista_id}/turnos**
- Request: `{ "pregunta_id": "uuid", "respuesta_texto": "string|null", "respuesta_audio_path": "string|null", "timestamp_inicio": "iso8601", "timestamp_fin": "iso8601" }`
- Response 201: `{ "turno_id": "uuid", "transcript": "string", "resumen": "string", "cita": "string", "siguiente_pregunta": { ... }|null }`

**POST /api/v1/entrevistas/{entrevista_id}/pausar|retomar|terminar**
- Response 200: `{ "entrevista_id": "uuid", "estado": "en_pausa|en_curso|completada", "timestamp": "iso8601" }`

**POST /api/v1/entrevistas/{entrevista_id}/ayuda**
- Request: `{ "mensaje": "string" }`
- Response 200: `{ "enviado": true, "timestamp": "iso8601" }` (alerta al panel <2s RF-17)

**GET /api/v1/entrevistas/{entrevista_id}/transcripcion**
- Response 200: listado de turnos con transcript y marcas tiempo (RF-15)

### 5.5 Estación Jetson (M4)

**POST /api/v1/estaciones/registro**
- Request: `{ "nombre": "string", "ip": "string", "version_agente": "string" }`
- Response 201: `{ "estacion_id": "uuid", "estado": "online", "registrado_en": "iso8601" }`

**POST /api/v1/estaciones/{estacion_id}/heartbeat**
- Response 200: `{ "estacion_id": "uuid", "estado": "online", "ultimo_heartbeat": "iso8601" }`

**GET /api/v1/estaciones**
- Response 200: listado estaciones con estado online/offline (RF-43)

**POST /api/v1/estaciones/{estacion_id}/escenario/asignar**
- Request: `{ "caso_id": "uuid", "escenario_id": "uuid" }`
- Response 200: `{ "ejecucion_id": "uuid", "estado": "iniciada" }`

**POST /api/v1/estaciones/{estacion_id}/parada**
- Response 200: `{ "ejecucion_id": "uuid", "estado": "detenida", "timestamp": "iso8601" }` (<1s RF-25)

**POST /api/v1/estaciones/{estacion_id}/mediciones**
- Request: `{ "ejecucion_id": "uuid", "mediciones": { ... } }`
- Response 201: `{ "guardado": true }`

### 5.6 Perfil funcional-laboral (M5)

**GET /api/v1/perfiles/{caso_id}**
- Response 200: `{ "perfil_id": "uuid", "version": int, "dimensiones": { ... con trazabilidad ... }, "texto_borrador": "string", "aprobado": bool }`

**POST /api/v1/perfiles/{caso_id}/aprobar**
- Request: `{ "texto_editado": "string", "aprobado_por": "uuid" }`
- Response 200: `{ "perfil_id": "uuid", "aprobado": true, "aprobado_en": "iso8601" }`
- Response 403: `{ "error": "perfil_no_aprobable" }` (sin fuente completa)

### 5.7 Puestos, demandas y ajustes (M6)

**GET /api/v1/puestos**
- Query: `?estado=activo&dimension=...`
- Response 200: listado de puestos con demandas JSONB

**POST /api/v1/puestos**
- Request: `{ "codigo": "string", "nombre": "string", "demandas": { ... }, "condiciones_entorno": { ... }, "fuente": "string" }`
- Response 201: puesto creado (estado borrador por defecto)

**GET /api/v1/ajustes**
- Query: `?dimension=...&limitacion=...`
- Response 200: listado ajustes razonables con costo estimado (RF-31)

### 5.8 Compatibilidad laboral (M7)

**POST /api/v1/compatibilidad/calcular**
- Request: `{ "perfil_id": "uuid", "puesto_id": "uuid", "con_ajustes": bool }`
- Response 200: `{ "puntaje": int 0-100, "desglose": { ... }, "brechas": [ ... ], "ajustes_sugeridos": [ ... ], "variables_excluidas": [ "edad","sexo","tipo_discapacidad","etnia" ] }`

**GET /api/v1/compatibilidad/{caso_id}**
- Response 200: ranking de puestos compatibles con desglose y explicación (RF-33)

**POST /api/v1/compatibilidad/{compatibilidad_id}/descartar**
- Request: `{ "motivo": "string" }`
- Response 200: `{ "guardado": true, "motivo": "string" }` (RF-34)

### 5.9 Informes (M8)

**GET /api/v1/informes/{caso_id}**
- Response 200: `{ "informe_id": "uuid", "estado": "borrador|aprobado|entregado", "contenido_html": "string", "pdf_path": "string|null" }`

**POST /api/v1/informes/{caso_id}/generar-pdf**
- Response 200: `{ "pdf_path": "string", "generado_en": "iso8601" }` (WeasyPrint, accesible NVDA RF-37)

**POST /api/v1/informes/{caso_id}/aprobar**
- Request: `{ "aprobado_por": "uuid" }`
- Response 200: `{ "estado": "aprobado" }`

### 5.10 Administración (M9)

**GET /api/v1/admin/usuarios**
- Response 200: listado usuarios con roles y estado activo

**POST /api/v1/admin/usuarios**
- Request: `{ "email": "string", "password": "string", "rol": "especialista|coordinador|admin", "two_factor": bool }`
- Response 201: usuario creado

**PATCH /api/v1/admin/usuarios/{usuario_id}**
- Request: `{ "activo": false }` → cierra sesiones abiertas (RF-40)

**GET /api/v1/admin/auditoria**
- Query: `?usuario_id=uuid&entidad=caso&desde=iso&hasta=iso`
- Response 200: listado inmutable (solo lectura, no editable desde app RF-41)

**GET /api/v1/admin/estadisticas**
- Query: `?tipo=evaluaciones&periodo=mensual`
- Response 200: datos agregados anonimizados, grupos ≥5 (RF-39)

**GET /api/v1/admin/export.csv**
- Response 200: archivo CSV anonimizado (sin nombres, cédulas, audio/video RF-44)

## 6. Configuración Docker Compose / despliegue

Stack: Caddy 2 + API FastAPI + Web React + PostgreSQL + Ollama + backup sidecar.

### 6.1 Services docker-compose.yml (solo parte Edisson)

```yaml
services:
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: inclulab
      POSTGRES_USER: inclulab
      POSTGRES_PASSWORD_FILE: /run/secrets/db_password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U inclulab -d inclulab"]
      interval: 10s
      timeout: 5s
      retries: 5

  api:
    build:
      context: .
      dockerfile: Dockerfile.api
    depends_on:
      postgres:
        condition: service_healthy
      ollama:
        condition: service_started
    environment:
      DATABASE_URL: postgresql+psycopg://inclulab:${DB_PASSWORD}@postgres:5432/inclulab
      OLLAMA_BASE_URL: http://ollama:11434
      SECRET_KEY_FILE: /run/secrets/app_secret
    volumes:
      - ./app:/app
      - ./seed:/seed
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 15s
      timeout: 5s
      retries: 3

  web:
    build:
      context: .
      dockerfile: Dockerfile.web
    ports:
      - "80:80"

  ollama:
    image: ollama/ollama:latest
    volumes:
      - ollama_models:/root/.ollama/models
    environment:
      OLLAMA_HOST: 0.0.0.0:11434
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]

  caddy:
    image: caddy:2-alpine
    ports:
      - "443:443"
      - "80:80"
    volumes:
      - ./Caddyfile:/etc/caddy/Caddyfile
      - caddy_data:/data
      - caddy_config:/config
    depends_on:
      - api
      - web

  backup-cron:
    build:
      context: .
      dockerfile: Dockerfile.api
    entrypoint: ["sh", "-c", "while true; do /app/scripts/backup.sh; sleep 86400; done"]
    environment:
      DATABASE_URL: postgresql+psycopg://inclulab:${DB_PASSWORD}@postgres:5432/inclulab
      GPG_PASSPHRASE_FILE: /run/secrets/gpg_passphrase
    volumes:
      - ./backup:/backup
      - ./scripts:/scripts
    depends_on:
      - postgres

volumes:
  postgres_data:
  ollama_models:
  caddy_data:
  caddy_config:
```

### 6.2 Caddyfile (HTTPS local)

```
{
    email admin@inclulab.local
}

incluslab.local {
    root * /usr/share/caddy
    file_server

    reverse_proxy /api/* api:8000
    reverse_proxy /websocket/* jetson:8765

    header {
        Strict-Transport-Security "max-age=31536000; includeSubDomains"
        X-Content-Type-Options "nosniff"
        X-Frame-Options "DENY"
    }
}
```

### 6.3 Scripts y CI

- `scripts/backup.sh`: `pg_dump -Fc -Z9`, cifrado GPG, retención 7 días, log.
- `.github/workflows/ci.yml`: lint (ruff), test (pytest coverage ≥70%), build docker multi-arch (amd64 server, arm64 Jetson).

### 6.4 Comandos de operación (RNF-18)

- `docker compose up -d --build` — instalación completa con un comando.
- `docker compose down` — limpieza.
- `scripts/backup.sh` — respaldo manual.
- Restauración: `pg_restore` desde backup cifrado.

## 7. Criterios de aceptación globales (DoD para Edisson)

Cada entrega está terminada cuando:
- [ ] Cumple su criterio de aceptación con datos ficticios.
- [ ] Tiene pruebas automáticas y la CI pasa en verde.
- [ ] Se usa con teclado y lector de pantalla (si tiene interfaz backend expuesta).
- [ ] Ningún dato personal sale del laboratorio (RNF-06).
- [ ] El otro integrante del equipo revisó el código en el Pull Request.
- [ ] La documentación necesaria (OpenAPI, ADR en `docs/`) está actualizada.
- [ ] Cobertura de tests ≥70% sobre código de API y motores (RNF-17).