# 02_BACKEND_API.md

Especificación atómica e independiente: Lógica de Negocio y Endpoints para **Edisson Morocho (Backend)**.

Propietario: Agente T3 (Lógica de Negocio y Endpoints).
No debe tocar: `app/models/`, `app/db/`, archivos Docker, `tests/unit/models/`, `tests/integration/migrations/`, archivos de frontend.

## 1. Propósito

Definir la arquitectura en capas del backend FastAPI, los schemas Pydantic, los servicios de negocio, los routers API y los contratos de integración (endpoints REST, payloads JSON, códigos de respuesta) que el Backend debe exponer al Frontend (Cristian).

Trazable a RF-01 a RF-44 (lado backend) y RNF-06, 07, 08, 09, 10, 12, 13, 15, 16, 17, 18, 19, 20.

## 2. Archivos exactos a crear/modificar

### 2.1 Estructura de carpetas (T3)

```
app/
  main.py                  # FastAPI app, lifespan, middleware global
  core/
    __init__.py
    config.py              # variables de entorno, settings (Pydantic Settings)
    security.py            # Argon2 password hash, JWT/token utilities, rate limiting
    deps.py                # dependencias: get_db, get_current_user, require_role
    errors.py              # excepciones personalizadas y mapeo a códigos HTTP
  db/                      # importar de T2 (no modificar)
    session.py
    base.py
  models/                  # importar de T2 (no modificar)
  schemas/
    __init__.py
    usuario.py             # schemas login, usuario, token, 2FA
    caso.py                # schemas caso, transición estado, historial
    consentimiento.py      # schemas consentimiento, revocación
    ficha.py               # schemas ficha CIF, factores, intereses, búsqueda CIF
    entrevista.py          # schemas entrevista, turno, transcripción, resumen
    estacion.py            # schemas estación, escenario, ejecución, mediciones
    perfil.py              # schemas perfil, aprobación, borrador
    puesto.py              # schemas puesto, ajuste razonable, compatibilidad
    informe.py             # schemas informe, generación PDF
    auditoria.py           # schemas auditoría, estadísticas, exportación
    common.py              # schemas de error paginación
  repositories/
    __init__.py
    base_repo.py           # operaciones CRUD genéricas
    caso_repo.py
    ficha_repo.py
    entrevista_repo.py
    estacion_repo.py
    perfil_repo.py
    puesto_repo.py
    informe_repo.py
    auditoria_repo.py
  services/
    __init__.py
    auth_service.py        # login, 2FA admin, bloqueo 5 intentos, sesiones
    caso_service.py        # máquina de estados RF-01..RF-05, reasignación
    ficha_service.py       # ficha CIF, versionado, búsqueda CIF RF-06..RF-11
    entrevista_service.py  # motor entrevista adaptativa RF-12..RF-17
    ia_service.py          # cliente Ollama, prompts, resúmenes con citas RF-13, RF-16
    stt_service.py         # faster-whisper con marcas tiempo RF-15
    tts_service.py         # Piper TTS RF-15, RF-18
    filtro_prohibido.py    # filtro preguntas prohibidas RF-14
    perfil_service.py      # integración perfil, borrador LLM RF-26..RF-28
    puesto_service.py      # CRUD puestos, ajustes, importador O*NET RF-29..RF-31
    compatibilidad_service.py  # motor determinista 0-100 RF-32..RF-35
    informe_service.py     # generación PDF WeasyPrint RF-37..RF-39
    admin_service.py       # usuarios, auditoría inmutable, exportación CSV RF-40..RF-44
    backup_service.py      # orquestación pg_dump RNF-16
  api/v1/
    __init__.py
    router.py              # router principal que incluye submódulos
    routers/
      __init__.py
      auth.py
      casos.py
      fichas.py
      entrevistas.py
      estaciones.py
      perfiles.py
      puestos.py
      compatibilidad.py
      informes.py
      admin.py
      estadisticas.py
  ia/
    __init__.py
    ollama_client.py
    prompts/
      __init__.py
      entrevista_prompts.py
      perfil_prompts.py
      compatibilidad_prompts.py
    evaluaciones/
      __init__.py
      test_equidad.py      # pruebas equidad RNF-09, RNF-10
      test_rendimiento.py  # pruebas rendimiento RNF-12
  workers/
    __init__.py
    backup_worker.py
    compatibilidad_worker.py
  agente_estacion/
    __init__.py
    registro.py            # registro HTTPS de estación Jetson
    heartbeat.py           # heartbeat estaciones
    escenario.py           # recepción escenario, captura cámara/mic
    parada.py              # parada de emergencia
    mediciones.py          # guardado mediciones MediaPipe+OpenCV
tests/
  unit/
    services/
      test_auth_service.py
      test_caso_service.py
      test_ficha_service.py
      test_entrevista_service.py
      test_ia_service.py
      test_stt_service.py
      test_tts_service.py
      test_filtro_prohibido.py
      test_perfil_service.py
      test_puesto_service.py
      test_compatibilidad_service.py
      test_informe_service.py
      test_admin_service.py
    ia/
      test_ollama_client.py
      test_prompts.py
  integration/
    api/
      test_api_auth.py
      test_api_casos.py
      test_api_fichas.py
      test_api_entrevistas.py
      test_api_estaciones.py
      test_api_perfiles.py
      test_api_puestos.py
      test_api_compatibilidad.py
      test_api_informes.py
      test_api_admin.py
      test_api_estadisticas.py
```

### 2.2 Archivos NO propiedad de T3 (exclusión)

- `app/models/*`, `app/db/*` (T2)
- `docker-compose.yml`, `Dockerfile*`, `Caddyfile`, `.github/*`, `scripts/*` (T4)
- `tests/conftest.py` raíz (T4)
- `tests/e2e/*` (T4)
- `tests/unit/models/*`, `tests/integration/migrations/*` (T2)

## 3. Arquitectura en capas del Backend

```
Capa de presentación (API)     app/api/v1/routers/*.py
    ↓ HTTP / JSON
Capa de aplicación (Services)  app/services/*.py
    ↓ lógica de negocio pura
Capa de acceso a datos         app/repositories/*.py
    ↓ SQL
Capa de dominio (Modelos)      app/models/*.py  (T2, no tocar)
    ↓ SQL
Base de datos                  PostgreSQL + JSONB

Infraestructura transversal:
  app/core/           config, security, deps, errors
  app/ia/             Ollama, faster-whisper, Piper, prompts
  app/workers/        jobs en segundo plano (backup, compatibilidad)
  app/agente_estacion/# servicio Jetson (registro, heartbeat, escenario, parada)
```

### 3.1 Flujo de petición ejemplo (inicio entrevista)

1. Frontend: `POST /api/v1/entrevistas/{caso_id}/iniciar` con header `Authorization: Bearer <token>`.
2. Middleware de seguridad valida token y rol (especialista asignado al caso).
3. `caso_service` valida estado caso = `Con consentimiento` y consentimiento vigente (RF-03).
4. `entrevista_service` crea registro `entrevista`, selecciona preguntas del `pregunta_banco` por fase, aplica `filtro_prohibido` (RF-14).
5. Respuesta 201 con primera pregunta y modalidad (RF-12).
6. Turnos: `POST /api/v1/entrevistas/{id}/turnos` guarda respuesta, STT con marcas tiempo, TTS, resumen con citas (RF-15, RF-16).
7. Evento ayuda emite señal al panel (<2s RF-17).
8. `auditoria` registra acción (RF-41).

## 4. Contratos API para el resto del equipo (Frontend - Cristian)

Base path: `/api/v1`. Content-Type: `application/json`. Autenticación: `Authorization: Bearer <token>`.

### 4.1 Códigos de respuesta estandarizados

| Código | Significado | Uso típico |
|--------|-------------|------------|
| 200 | OK | GET exitoso, acción completada |
| 201 | Created | Recurso creado (POST) |
| 204 | No Content | DELETE o acción exitosa sin body |
| 400 | Bad Request | Payload inválido o regla de negocio violada |
| 401 | Unauthorized | Token ausente o expirado |
| 403 | Forbidden | Rol no autorizado (mínimo privilegio RNF-08) |
| 404 | Not Found | Recurso no existe |
| 409 | Conflict | Transición de estado inválida (máquina de estados) |
| 422 | Unprocessable Entity | Error de validación Pydantic |
| 429 | Too Many Requests | Rate limiting / bloqueo 5 intentos (RF-01) |

Esquema de error estándar:
```json
{ "error": "codigo_error", "message": "descripción legible", "detail": null }
```

### 4.2 Autenticación (M1)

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

### 4.3 Casos y consentimiento (M1)

**GET /api/v1/casos**
- Query: `?estado=En evaluación&especialista_id=uuid&page=1&size=20`
- Response 200: `{ "items": [ { "id": "uuid", "codigo_seudonimo": "string", "estado": "string", "especialista_id": "uuid", "actualizado_en": "iso8601" } ], "total": int }`

**POST /api/v1/casos**
- Request: `{ "nombre_completo": "string", "documento": "string" }`
- Response 201: `{ "id": "uuid", "codigo_seudonimo": "string", "estado": "Registrado" }`

**GET /api/v1/casos/{caso_id}**
- Response 200: detalle caso, estado actual, último historial

**PATCH /api/v1/casos/{caso_id}/estado**
- Request: `{ "estado_destino": "Con consentimiento|En evaluación|Perfil aprobado|Informe aprobado|Entrega|Revocado", "motivo": "string" }`
- Response 200: `{ "caso_id": "uuid", "estado_origen": "string", "estado_destino": "string", "timestamp": "iso8601" }`
- Response 409: `{ "error": "transicion_no_valida" }` (RF-01..RF-05)

**POST /api/v1/casos/{caso_id}/consentimiento**
- Request: `{ "version": "string", "alcance": { "texto": bool, "audio": bool, "video_lsec": bool, "lectura_facil": bool }, "aceptado_por": "persona|representante" }`
- Response 201: `{ "consentimiento_id": "uuid", "aceptado_en": "iso8601" }`
- Response 409: `{ "error": "consentimiento_ya_existe" }` (RF-03)

**POST /api/v1/casos/{caso_id}/consentimiento/revocar**
- Response 200: `{ "caso_id": "uuid", "estado": "Revocado", "revocado_en": "iso8601" }` (RF-04)

**POST /api/v1/casos/{caso_id}/reasignar**
- Request: `{ "nuevo_especialista_id": "uuid", "motivo": "string" }`
- Response 200: `{ "caso_id": "uuid", "especialista_id": "uuid", "auditado_en": "iso8601" }` (RF-05)

### 4.4 Ficha funcional CIF (M2)

**GET /api/v1/fichas/{caso_id}**
- Response 200: `{ "ficha_id": "uuid", "version": int, "datos": { "códigos CIF": { "d450": 2 } }, "factores_entorno": [ { "codigo": "string", "tipo": "facilitador|barrera", "descripcion": "string" } ], "intereses": [ { "tipo": "voz|texto|pictograma", "contenido": "string" } ], "created_by": "uuid", "created_at": "iso8601" }`

**PUT /api/v1/fichas/{caso_id}**
- Request: `{ "datos": { ... }, "factores_entorno": [ ... ], "intereses": [ ... ] }`
- Response 200: ficha actualizada con nueva versión (RF-06, RF-08, RF-09, RF-10, RF-11)

**GET /api/v1/fichas/{caso_id}/versiones**
- Response 200: listado de versiones con quién cambió qué y cuándo (RF-10)

**GET /api/v1/cif/buscar?q=caminar**
- Response 200: `[ { "codigo": "d450", "descripcion": "caminar", "dominio": "movilidad" } ]` (RF-07)

### 4.5 Entrevista simulada (M3)

**POST /api/v1/entrevistas/{caso_id}/iniciar**
- Request: `{ "modalidad": "voz|texto|lectura_facil" }`
- Response 201: `{ "entrevista_id": "uuid", "modalidad": "string", "primera_pregunta": { "pregunta_id": "uuid", "texto": "string", "fase": "apertura" }, "iniciada_en": "iso8601" }` (RF-12)

**POST /api/v1/entrevistas/{entrevista_id}/turnos**
- Request: `{ "pregunta_id": "uuid", "respuesta_texto": "string|null", "respuesta_audio_path": "string|null", "timestamp_inicio": "iso8601", "timestamp_fin": "iso8601" }`
- Response 201: `{ "turno_id": "uuid", "transcript": "string", "resumen": "string", "cita": "string", "siguiente_pregunta": { ... }|null }` (RF-14, RF-15, RF-16)

**POST /api/v1/entrevistas/{entrevista_id}/pausar**
- Response 200: `{ "entrevista_id": "uuid", "estado": "en_pausa", "timestamp": "iso8601" }`

**POST /api/v1/entrevistas/{entrevista_id}/retomar**
- Response 200: `{ "entrevista_id": "uuid", "estado": "en_curso", "timestamp": "iso8601" }`

**POST /api/v1/entrevistas/{entrevista_id}/terminar**
- Response 200: `{ "entrevista_id": "uuid", "estado": "completada", "timestamp": "iso8601" }`

**POST /api/v1/entrevistas/{entrevista_id}/ayuda**
- Request: `{ "mensaje": "string" }`
- Response 200: `{ "enviado": true, "timestamp": "iso8601" }` (alerta panel <2s RF-17)

**GET /api/v1/entrevistas/{entrevista_id}/transcripcion**
- Response 200: listado de turnos con transcript y marcas tiempo (RF-15)

### 4.6 Estación Jetson (M4)

**POST /api/v1/estaciones/registro**
- Request: `{ "nombre": "string", "ip": "string", "version_agente": "string" }`
- Response 201: `{ "estacion_id": "uuid", "estado": "online", "registrado_en": "iso8601" }` (RF-20)

**POST /api/v1/estaciones/{estacion_id}/heartbeat**
- Response 200: `{ "estacion_id": "uuid", "estado": "online", "ultimo_heartbeat": "iso8601" }` (RF-43)

**GET /api/v1/estaciones**
- Response 200: listado estaciones con estado online/offline (RF-43)

**POST /api/v1/estaciones/{estacion_id}/escenario/asignar**
- Request: `{ "caso_id": "uuid", "escenario_id": "uuid" }`
- Response 200: `{ "ejecucion_id": "uuid", "estado": "iniciada" }` (<5s RF-20)

**POST /api/v1/estaciones/{estacion_id}/parada**
- Response 200: `{ "ejecucion_id": "uuid", "estado": "detenida", "timestamp": "iso8601" }` (<1s RF-25)

**POST /api/v1/estaciones/{estacion_id}/mediciones**
- Request: `{ "ejecucion_id": "uuid", "mediciones": { ... } }`
- Response 201: `{ "guardado": true }` (RF-21)

### 4.7 Perfil funcional-laboral (M5)

**GET /api/v1/perfiles/{caso_id}**
- Response 200: `{ "perfil_id": "uuid", "version": int, "dimensiones": { ... trazabilidad a fuente ... }, "texto_borrador": "string|null", "aprobado": bool }` (RF-26, RF-27)

**POST /api/v1/perfiles/{caso_id}/aprobar**
- Request: `{ "texto_editado": "string", "aprobado_por": "uuid" }`
- Response 200: `{ "perfil_id": "uuid", "aprobado": true, "aprobado_en": "iso8601" }`
- Response 403: `{ "error": "perfil_no_aprobable" }` (RF-28)

### 4.8 Puestos, demandas y ajustes (M6)

**GET /api/v1/puestos**
- Query: `?estado=activo&dimension=...`
- Response 200: listado de puestos con `demandas` JSONB (RF-29)

**POST /api/v1/puestos**
- Request: `{ "codigo": "string", "nombre": "string", "demandas": { ... }, "condiciones_entorno": { ... }, "fuente": "string" }`
- Response 201: puesto creado (estado borrador por defecto) (RF-29, RF-30)

**GET /api/v1/ajustes**
- Query: `?dimension=...&limitacion=...`
- Response 200: listado ajustes razonables con `costo_estimado` y `referencia` (RF-31)

### 4.9 Compatibilidad laboral (M7)

**POST /api/v1/compatibilidad/calcular**
- Request: `{ "perfil_id": "uuid", "puesto_id": "uuid", "con_ajustes": bool }`
- Response 200: `{ "puntaje": int 0-100, "desglose": { ... }, "brechas": [ ... ], "ajustes_sugeridos": [ ... ], "variables_excluidas": [ "edad","sexo","tipo_discapacidad","etnia" ] }` (RF-32, RF-33, RF-35)

**GET /api/v1/compatibilidad/{caso_id}**
- Response 200: ranking de puestos compatibles con desglose y explicación (RF-33)

**POST /api/v1/compatibilidad/{compatibilidad_id}/descartar**
- Request: `{ "motivo": "string" }`
- Response 200: `{ "guardado": true, "motivo": "string" }` (RF-34)

### 4.10 Informes (M8)

**GET /api/v1/informes/{caso_id}**
- Response 200: `{ "informe_id": "uuid", "estado": "borrador|aprobado|entregado", "contenido_html": "string", "pdf_path": "string|null" }` (RF-37, RF-38)

**POST /api/v1/informes/{caso_id}/generar-pdf**
- Response 200: `{ "pdf_path": "string", "generado_en": "iso8601" }` (WeasyPrint, accesible NVDA RF-37)

**POST /api/v1/informes/{caso_id}/aprobar**
- Request: `{ "aprobado_por": "uuid" }`
- Response 200: `{ "estado": "aprobado" }`

### 4.11 Administración (M9)

**GET /api/v1/admin/usuarios**
- Response 200: listado usuarios con roles y estado activo

**POST /api/v1/admin/usuarios**
- Request: `{ "email": "string", "password": "string", "rol": "especialista|coordinador|admin", "two_factor": bool }`
- Response 201: usuario creado (RF-40)

**PATCH /api/v1/admin/usuarios/{usuario_id}**
- Request: `{ "activo": false }` → cierra sesiones abiertas (RF-40)
- Response 200: `{ "usuario_id": "uuid", "activo": false, "sesiones_cerradas": int }`

**GET /api/v1/admin/auditoria**
- Query: `?usuario_id=uuid&entidad=caso&desde=iso&hasta=iso`
- Response 200: listado inmutable (solo lectura RF-41)

**GET /api/v1/admin/estadisticas**
- Query: `?tipo=evaluaciones&periodo=mensual`
- Response 200: datos agregados anonimizados, grupos ≥5 (RF-39)

**GET /api/v1/admin/export.csv**
- Response 200: archivo CSV anonimizado (sin nombres, cédulas, audio/video RF-44)

## 5. Seguridad y gobernanza (RNF-06, 07, 08, 09, 10, 12, 13, 15, 16, 17, 18, 19)

- **Privacidad (RNF-06):** ningún endpoint envía datos personales a servicios externos. IA (Ollama), STT (faster-whisper), TTS (Piper) corren localmente.
- **Seguridad (RNF-07):** contraseñas con Argon2, HTTPS vía Caddy, JWT con expiración, 2FA para admin.
- **Mínimo privilegio (RNF-08):** dependencias `require_role` en cada router; tests automáticos de permisos por rol.
- **Equidad (RNF-09, RNF-10):** motor de compatibilidad excluye variables protegidas; registro de cuánto corrige el especialista a la IA por tipo de discapacidad.
- **Rendimiento (RNF-12, RNF-13):** IA responde ≤3s; Jetson ≥15 fps.
- **Disponibilidad (RNF-15):** si falla Jetson o LLM, endpoints responden en modo manual (registro manual de mediciones).
- **Respaldo (RNF-16):** `backup_worker` ejecuta `pg_dump` diario; `scripts/backup.sh` cifrado GPG retención 7 días.
- **Mantenibilidad (RNF-17):** cobertura ≥70% API y motores; CI verde para merge.
- **Instalación (RNF-18):** `docker compose up -d --build` levanta todo con un comando.
- **Trazabilidad (RNF-19):** cada salida IA guarda modelo, versión prompt, versión contenido en `contenido_version` y detalle de auditoría.
- **Idioma (RNF-20):** prompts y mensajes en español, vocabulario Ecuador.

## 6. Casos de prueba TDD (T3)

Deben **fallar primero** (RED), luego implementar servicios/routers para que **pasen** (GREEN).

### 6.1 Tests unitarios de servicios (`tests/unit/services/`)

| Test | Qué valida | RF trazable |
|------|-----------|-------------|
| `test_auth_service.py` | login exitoso, hash Argon2, bloqueo 5 intentos, 2FA admin, cierre sesiones | RF-01, RF-40 |
| `test_caso_service.py` | transiciones estado válidas/inválidas, reasignación con auditoría | RF-01..RF-05 |
| `test_ficha_service.py` | crear ficha CIF, versión, búsqueda CIF full-text "caminar" → d450 | RF-06..RF-11 |
| `test_entrevista_service.py` | iniciar entrevista por fases, filtro preguntas prohibidas, ayuda evento | RF-12..RF-17 |
| `test_filtro_prohibido.py` | 30 entrevistas prueba: cero preguntas fuera de lo permitido | RF-14 |
| `test_stt_service.py` | transcripción con marcas tiempo, error ≤15% español ecuatoriano | RF-15 |
| `test_tts_service.py` | Piper genera audio, texto siempre visible | RF-15, RF-18 |
| `test_ia_service.py` | resumen con cita, sin evaluar fluidez/contacto visual | RF-16 |
| `test_perfil_service.py` | integración ficha+entrevista+escenarios, borrador LLM, aprobación bloquea si no aprobado | RF-26..RF-28 |
| `test_puesto_service.py` | CRUD puestos, importador O*NET borrador, ajustes razonables | RF-29..RF-31 |
| `test_compatibilidad_service.py` | cálculo determinista 0-100, exclusión variables protegidas, desglose brechas | RF-32..RF-35 |
| `test_informe_service.py` | generación PDF WeasyPrint, versión lectura fácil | RF-37, RF-38 |
| `test_admin_service.py` | gestión usuarios, auditoría inmutable, exportación CSV anonimizada | RF-40..RF-44 |

### 6.2 Tests de integración API (`tests/integration/api/`)

| Test | Qué valida | RF trazable |
|------|-----------|-------------|
| `test_api_auth.py` | TestClient login 200, bloqueo 5 intentos 429, 2FA admin 200/403 | RF-01 |
| `test_api_casos.py` | transiciones RF-01..RF-05, conflicto 409, reasignación | RF-01..RF-05 |
| `test_api_fichas.py` | CRUD ficha, búsqueda CIF, versionado | RF-06..RF-11 |
| `test_api_entrevistas.py` | iniciar, turnos, pausa/retoma/terminar, ayuda, transcripción | RF-12..RF-17 |
| `test_api_estaciones.py` | registro Jetson, heartbeat, asignar escenario, parada, mediciones | RF-19..RF-25 |
| `test_api_perfiles.py` | obtener perfil, aprobar, bloqueo si no aprobado | RF-26..RF-28 |
| `test_api_puestos.py` | CRUD puestos, ajustes, O*NET borrador | RF-29..RF-31 |
| `test_api_compatibilidad.py` | calcular 0-100, determinismo, exclusión protegidas, descartar con motivo | RF-32..RF-35 |
| `test_api_informes.py` | generar PDF, aprobar informe | RF-36..RF-39 |
| `test_api_admin.py` | usuarios, auditoría solo lectura, estadísticas, export CSV | RF-40..RF-44 |
| `test_api_seguridad.py` | pruebas automáticas de permisos por rol (mínimo privilegio) | RNF-08 |

## 7. Criterios de aceptación trazables (T3)

Todos deben cumplirse al finalizar:

- [ ] FastAPI TestClient: login exitoso 200, bloqueo 5 intentos 429 (RF-01).
- [ ] 2FA admin funciona (RF-01).
- [ ] Endpoint `/api/v1/casos` transiciones RF-01..RF-05 operativas, conflicto 409 en transición inválida.
- [ ] Endpoint `/api/v1/cif/buscar?q=caminar` devuelve `d450` en primeros resultados (RF-07).
- [ ] Entrevista: filtro preguntas prohibidas RF-14, cero false positives en 30 pruebas.
- [ ] STT: transcripción con marcas tiempo, error ≤15% español ecuatoriano (RF-15).
- [ ] Resumen IA: cada resumen enlaza cita, sin evaluar fluidez/contacto visual (RF-16).
- [ ] Ayuda: evento llega al panel <2s (RF-17).
- [ ] Estación Jetson: registro, heartbeat, parada <1s (RF-20, RF-25).
- [ ] Perfil: solo `aprobado=true` pasa a compatibilidad (RF-28).
- [ ] Compatibilidad RF-32: mismas entradas → mismo resultado 0-100; RF-35 exclusión variables protegidas.
- [ ] PDF WeasyPrint generado sin datos personales sensibles (RF-37).
- [ ] Cobertura de tests ≥70% sobre servicios y routers (RNF-17).
- [ ] Tests TDD pasan en verde (`pytest tests/unit/services tests/integration/api -v`).

## 8. Criterios de definición de terminado (DoD T3)

- [ ] Todos los tests TDD pasan en verde.
- [ ] FastAPI documentación automática OpenAPI disponible en `/docs` y `/openapi.json`.
- [ ] Contratos API congelados (cambios requieren acuerdo con T4 y Cristian).
- [ ] No hay archivos compartidos en conflicto con T2 o T4 (ver matriz en `00_ARCHITECTURE_EDISSON.md`).
