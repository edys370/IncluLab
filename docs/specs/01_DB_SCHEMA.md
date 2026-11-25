# 01_DB_SCHEMA.md

Especificación atómica e independiente: Base de Datos y Modelos para **Edisson Morocho (Backend)**.

Propietario: Agente T2 (Base de Datos y Modelos).
No debe tocar: `app/api/`, `app/services/`, archivos Docker, `tests/integration/api/`, archivos de frontend.

## 1. Propósito

Definir el esquema relacional completo de PostgreSQL, las migraciones Alembic, los modelos SQLModel y los datos semilla, trazables a las RF de Edisson (RF-01 a RF-44, lado backend).

Tecnología: SQLModel + SQLAlchemy + Alembic + PostgreSQL con JSONB.

## 2. Archivos exactos a crear/modificar

### 2.1 Estructura de carpetas (T2)

```
app/db/
  __init__.py
  base.py            # SQLModel metadata (Base)
  session.py         # engine, session_factory, get_db dependency
app/models/
  __init__.py
  usuario.py         # tabla usuario, sesion
  caso.py            # tabla caso, caso_historial, consentimiento
  ficha.py           # tabla ficha_funcional, factor_entorno, interes_laboral
  entrevista.py      # tabla entrevista, entrevista_turno, pregunta_banco
  contenido.py       # tabla contenido_version
  estacion.py        # tabla escenario, estacion_jetson, estacion_ejecucion
  perfil.py          # tabla perfil_funcional
  puesto.py          # tabla puesto, ajuste_razonable, compatibilidad
  informe.py         # tabla informe, auditoria, estadistica_agregada, exportacion_csv
alembic/
  alembic.ini
  env.py
  script.py.mako
  versions/
    0001_initial_schema.py
    0002_versionado_ficha_perfil.py
seed/
  __init__.py
  usuarios_iniciales.json
  datos_minimos.json
tests/
  unit/
    models/
      __init__.py
      conftest.py            # fixtures locales para tests de modelos
      test_modelo_usuario.py
      test_modelo_caso.py
      test_modelo_ficha.py
      test_modelo_entrevista.py
      test_modelo_estacion.py
      test_modelo_perfil.py
      test_modelo_compatibilidad.py
      test_constraints.py    # constraints y reglas de negocio en schema
  integration/
    migrations/
      __init__.py
      conftest.py            # fixtures locales para tests de migración
      test_alembic_upgrade.py
      test_alembic_downgrade.py
```

### 2.2 Archivos NO propiedad de T2 (exclusión)

- `app/api/*`, `app/services/*`, `app/core/*`, `app/schemas/*` (T3)
- `docker-compose.yml`, `Dockerfile*`, `Caddyfile`, `.github/*`, `scripts/*` (T4)
- `tests/conftest.py` raíz (T4)
- `tests/e2e/*` (T4)
- `tests/unit/services/*`, `tests/integration/api/*` (T3)

## 3. Esquema relacional detallado

Todas las tablas usan `id UUID PK` generado por `uuid_generate_v4()` (extensión `pgcrypto` o `uuid-ossp`). Timestamps `created_at`, `updated_at` con `timezone=True`.

### 3.1 Tabla `usuario`

| Columna | Tipo | Nullable | Notas |
|---------|------|----------|-------|
| id | UUID | NO | PK |
| email | VARCHAR(255) | NO | UNIQUE |
| password_hash | VARCHAR(255) | NO | Argon2 hash |
| rol | VARCHAR(20) | NO | especialista|coordinador|admin |
| activo | BOOLEAN | NO | default true |
| two_factor_secret | VARCHAR(255) | SÍ | para admin 2FA |
| intentos_fallidos | INTEGER | NO | default 0 |
| bloqueado_hasta | TIMESTAMPTZ | SÍ | bloqueo tras 5 intentos (RF-01) |
| created_at | TIMESTAMPTZ | NO | default now() |
| updated_at | TIMESTAMPTZ | NO | default now() |

Índices: `usuario(email)` UNIQUE, `usuario(rol)`, `usuario(activo)`, `usuario(bloqueado_hasta)` parcial.

### 3.2 Tabla `sesion`

| Columna | Tipo | Nullable | Notas |
|---------|------|----------|-------|
| id | UUID | NO | PK |
| usuario_id | UUID | NO | FK → usuario.id |
| token_hash | VARCHAR(255) | NO | UNIQUE |
| activo | BOOLEAN | NO | default true |
| expira_en | TIMESTAMPTZ | NO | |
| created_at | TIMESTAMPTZ | NO | default now() |

Índices: `sesion(usuario_id)`, `sesion(token_hash)` UNIQUE, `sesion(expira_en)` parcial.

### 3.3 Tabla `caso`

| Columna | Tipo | Nullable | Notas |
|---------|------|----------|-------|
| id | UUID | NO | PK |
| codigo_seudonimo | VARCHAR(50) | NO | UNIQUE, seudónimo (RF-02) |
| estado | VARCHAR(30) | NO | Registrado|Con consentimiento|En evaluación|Perfil aprobado|Informe aprobado|Entrega|Revocado |
| especialista_id | UUID | SÍ | FK → usuario.id |
| created_at | TIMESTAMPTZ | NO | default now() |
| updated_at | TIMESTAMPTZ | NO | default now() |

Índices: `caso(codigo_seudonimo)` UNIQUE, `caso(estado)`, `caso(especialista_id)`, `caso(updated_at)`.

### 3.4 Tabla `caso_historial`

| Columna | Tipo | Nullable | Notas |
|---------|------|----------|-------|
| id | UUID | NO | PK |
| caso_id | UUID | NO | FK → caso.id |
| estado_origen | VARCHAR(30) | SÍ | |
| estado_destino | VARCHAR(30) | NO | |
| usuario_id | UUID | NO | FK → usuario.id |
| timestamp | TIMESTAMPTZ | NO | default now() |
| detalle | JSONB | SÍ | motivo, contexto |

Índices: `caso_historial(caso_id)`, `caso_historial(timestamp)`.

### 3.5 Tabla `consentimiento`

| Columna | Tipo | Nullable | Notas |
|---------|------|----------|-------|
| id | UUID | NO | PK |
| caso_id | UUID | NO | FK → caso.id, UNIQUE |
| version | VARCHAR(20) | NO | versión del consentimiento |
| alcance | JSONB | NO | { texto, audio, video_lsec, lectura_facil } booleans |
| aceptado_por | VARCHAR(20) | NO | persona|representante |
| aceptado_en | TIMESTAMPTZ | NO | default now() (RF-03) |
| revocado_en | TIMESTAMPTZ | SÍ | bloqueo todo uso del caso (RF-04) |
| tipo_documento | VARCHAR(30) | SÍ | texto|lectura_facil|audio|video_lsec |

Índices: `consentimiento(caso_id)` UNIQUE, `consentimiento(revocado_en)` parcial.

### 3.6 Tabla `ficha_funcional`

| Columna | Tipo | Nullable | Notas |
|---------|------|----------|-------|
| id | UUID | NO | PK |
| caso_id | UUID | NO | FK → caso.id |
| version | INTEGER | NO | default 1 |
| datos | JSONB | NO | { códigos CIF: calificador 0-4 } (RF-06, RF-11) |
| created_by | UUID | NO | FK → usuario.id |
| created_at | TIMESTAMPTZ | NO | default now() |
| updated_at | TIMESTAMPTZ | NO | default now() |

Índices: `ficha_funcional(caso_id)`, `ficha_funcional(version)`, GIN en `ficha_funcional.datos`.

### 3.7 Tabla `factor_entorno`

| Columna | Tipo | Nullable | Notas |
|---------|------|----------|-------|
| id | UUID | NO | PK |
| ficha_id | UUID | NO | FK → ficha_funcional.id |
| codigo | VARCHAR(50) | NO | código CIF ambiental |
| tipo | VARCHAR(20) | NO | facilitador|barrera (RF-08) |
| descripcion | TEXT | SÍ | |

Índices: `factor_entorno(ficha_id)`.

### 3.8 Tabla `interes_laboral`

| Columna | Tipo | Nullable | Notas |
|---------|------|----------|-------|
| id | UUID | NO | PK |
| ficha_id | UUID | NO | FK → ficha_funcional.id |
| tipo | VARCHAR(20) | NO | voz|texto|pictograma (RF-09) |
| contenido | TEXT | NO | |
| transcript | TEXT | SÍ | transcripción si voz |
| timestamp | TIMESTAMPTZ | NO | default now() |

Índices: `interes_laboral(ficha_id)`.

### 3.9 Tabla `pregunta_banco`

| Columna | Tipo | Nullable | Notas |
|---------|------|----------|-------|
| id | UUID | NO | PK |
| fase | VARCHAR(20) | NO | apertura|experiencia|situaciones|cierre |
| texto_original | TEXT | NO | |
| dimension | VARCHAR(50) | SÍ | dimensión funcional-laboral |
| version | INTEGER | NO | default 1 |
| activo | BOOLEAN | NO | default true |

Índices: `pregunta_banco(fase)`, `pregunta_banco(activo)`.

### 3.10 Tabla `entrevista`

| Columna | Tipo | Nullable | Notas |
|---------|------|----------|-------|
| id | UUID | NO | PK |
| caso_id | UUID | NO | FK → caso.id |
| estado | VARCHAR(20) | NO | pendiente|en_curso|completada|en_pausa |
| modalidad | VARCHAR(20) | NO | voz|texto|lectura_facil (RF-12) |
| iniciada_en | TIMESTAMPTZ | SÍ | |
| terminada_en | TIMESTAMPTZ | SÍ | |

Índices: `entrevista(caso_id)`, `entrevista(estado)`.

### 3.11 Tabla `entrevista_turno`

| Columna | Tipo | Nullable | Notas |
|---------|------|----------|-------|
| id | UUID | NO | PK |
| entrevista_id | UUID | NO | FK → entrevista.id |
| pregunta_id | UUID | NO | FK → pregunta_banco.id |
| respuesta_texto | TEXT | SÍ | |
| respuesta_audio_path | VARCHAR(500) | SÍ | |
| transcript | TEXT | SÍ | transcripción con marcas tiempo (RF-15) |
| timestamp_inicio | TIMESTAMPTZ | NO | |
| timestamp_fin | TIMESTAMPTZ | SÍ | |
| cita | TEXT | SÍ | frase base del resumen (RF-16) |
| resumen | TEXT | SÍ | resumen frente a rúbrica |
| correccion_usuario | BOOLEAN | NO | default false |

Índices: `entrevista_turno(entrevista_id)`, `entrevista_turno(timestamp_inicio)`.

### 3.12 Tabla `contenido_version`

| Columna | Tipo | Nullable | Notas |
|---------|------|----------|-------|
| id | UUID | NO | PK |
| tipo | VARCHAR(30) | NO | pregunta|rubrica|escenario|puesto|ajuste|peso |
| version | INTEGER | NO | |
| datos | JSONB | NO | contenido versionado |
| created_at | TIMESTAMPTZ | NO | default now() |
| activo | BOOLEAN | NO | default true |

Índices: `contenido_version(tipo, version)`, `contenido_version(activo)`.

### 3.13 Tabla `escenario`

| Columna | Tipo | Nullable | Notas |
|---------|------|----------|-------|
| id | UUID | NO | PK |
| nombre | VARCHAR(100) | NO | |
| instrucciones | JSONB | NO | { texto, audio, video, pictogramas } (RF-19) |
| duracion_seg | INTEGER | NO | |
| mediciones | JSONB | NO | { tiempos, repeticiones, aciertos, manos, trayectorias, zonas } |
| reglas_seguridad | JSONB | SÍ | |
| version | INTEGER | NO | default 1 |
| activo | BOOLEAN | NO | default true |

Índices: `escenario(activo)`, GIN en `escenario.instrucciones`.

### 3.14 Tabla `estacion_jetson`

| Columna | Tipo | Nullable | Notas |
|---------|------|----------|-------|
| id | UUID | NO | PK |
| nombre | VARCHAR(100) | NO | |
| ip | VARCHAR(45) | NO | |
| estado | VARCHAR(20) | NO | online|offline (RF-43) |
| ultimo_heartbeat | TIMESTAMPTZ | SÍ | |
| version_agente | VARCHAR(30) | SÍ | |

Índices: `estacion_jetson(estado)`, `estacion_jetson(ultimo_heartbeat)`.

### 3.15 Tabla `estacion_ejecucion`

| Columna | Tipo | Nullable | Notas |
|---------|------|----------|-------|
| id | UUID | NO | PK |
| caso_id | UUID | NO | FK → caso.id |
| escenario_id | UUID | NO | FK → escenario.id |
| estacion_id | UUID | NO | FK → estacion_jetson.id |
| estado | VARCHAR(20) | NO | iniciada|en_curso|completada|detenida |
| consentimiento_video | BOOLEAN | NO | default false (RF-24) |
| video_path | VARCHAR(500) | SÍ | solo si consentimiento_video true |
| mediciones | JSONB | SÍ | resultados MediaPipe+OpenCV (RF-21) |
| iniciada_en | TIMESTAMPTZ | NO | default now() |
| terminada_en | TIMESTAMPTZ | SÍ | |

Índices: `estacion_ejecucion(caso_id)`, `estacion_ejecucion(estado)`.

### 3.16 Tabla `perfil_funcional`

| Columna | Tipo | Nullable | Notas |
|---------|------|----------|-------|
| id | UUID | NO | PK |
| caso_id | UUID | NO | FK → caso.id |
| version | INTEGER | NO | default 1 |
| dimensiones | JSONB | NO | con trazabilidad a fuente (RF-26) |
| texto_borrador | TEXT | SÍ | lenguaje claro LLM (RF-27) |
| aprobado | BOOLEAN | NO | default false (RF-28) |
| aprobado_por | UUID | SÍ | FK → usuario.id |
| aprobado_en | TIMESTAMPTZ | SÍ | |

Índices: `perfil_funcional(caso_id)`, `perfil_funcional(aprobado)`.

### 3.17 Tabla `puesto`

| Columna | Tipo | Nullable | Notas |
|---------|------|----------|-------|
| id | UUID | NO | PK |
| codigo | VARCHAR(50) | NO | UNIQUE |
| nombre | VARCHAR(200) | NO | |
| demandas | JSONB | NO | mismas dimensiones del perfil (RF-29) |
| condiciones_entorno | JSONB | SÍ | |
| fuente | VARCHAR(100) | SÍ | O*NET|INCLULAB |
| estado | VARCHAR(20) | NO | activo|borrador (RF-30) |
| version | INTEGER | NO | default 1 |

Índices: `puesto(codigo)` UNIQUE, `puesto(estado)`, GIN en `puesto.demandas`, full-text search spanish en `puesto.nombre`, `puesto.codigo` (RF-07 búsqueda).

### 3.18 Tabla `ajuste_razonable`

| Columna | Tipo | Nullable | Notas |
|---------|------|----------|-------|
| id | UUID | NO | PK |
| dimension | VARCHAR(50) | NO | |
| limitacion | VARCHAR(100) | NO | |
| descripcion | TEXT | NO | |
| costo_estimado | VARCHAR(50) | SÍ | |
| referencia | VARCHAR(200) | SÍ | JAN |
| activo | BOOLEAN | NO | default true |

Índices: `ajuste_razonable(dimension)`, `ajuste_razonable(activo)`.

### 3.19 Tabla `compatibilidad`

| Columna | Tipo | Nullable | Notas |
|---------|------|----------|-------|
| id | UUID | NO | PK |
| perfil_id | UUID | NO | FK → perfil_funcional.id |
| puesto_id | UUID | NO | FK → puesto.id |
| puntaje | INTEGER | NO | 0-100 (RF-32) |
| con_ajustes | BOOLEAN | NO | default false |
| desglose | JSONB | NO | desglose por dimensión |
| brechas | JSONB | NO | brechas detectadas |
| ajustes_sugeridos | JSONB | SÍ | ajustes que cierran brechas |
| motivo_descarte | TEXT | SÍ | motivo si se descarta (RF-34) |
| creado_en | TIMESTAMPTZ | NO | default now() |

Índices: `compatibilidad(perfil_id)`, `compatibilidad(puntaje DESC)`.

### 3.20 Tabla `informe`

| Columna | Tipo | Nullable | Notas |
|---------|------|----------|-------|
| id | UUID | NO | PK |
| caso_id | UUID | NO | FK → caso.id |
| perfil_id | UUID | NO | FK → perfil_funcional.id |
| estado | VARCHAR(20) | NO | borrador|aprobado|entregado |
| contenido_html | TEXT | SÍ | plantilla accesible (RF-37) |
| pdf_path | VARCHAR(500) | SÍ | ruta PDF WeasyPrint |
| aprobado_por | UUID | SÍ | FK → usuario.id |
| aprobado_en | TIMESTAMPTZ | SÍ | |

Índices: `informe(caso_id)`, `informe(estado)`.

### 3.21 Tabla `auditoria` (inmutable RF-41)

| Columna | Tipo | Nullable | Notas |
|---------|------|----------|-------|
| id | UUID | NO | PK |
| usuario_id | UUID | NO | FK → usuario.id |
| accion | VARCHAR(50) | NO | |
| entidad | VARCHAR(50) | NO | |
| entidad_id | UUID | NO | |
| detalle | JSONB | SÍ | |
| timestamp | TIMESTAMPTZ | NO | default now() |

Índices: `auditoria(timestamp)`, `auditoria(usuario_id)`, `auditoria(entidad, entidad_id)`.
Nota: la aplicación no tiene permisos UPDATE/DELETE sobre esta tabla (solo INSERT).

### 3.22 Tabla `estadistica_agregada`

| Columna | Tipo | Nullable | Notas |
|---------|------|----------|-------|
| id | UUID | NO | PK |
| tipo | VARCHAR(50) | NO | |
| periodo | VARCHAR(20) | NO | |
| datos | JSONB | NO | agregados anonimizados, grupos ≥5 (RF-39) |

Índices: `estadistica_agregada(tipo, periodo)`.

### 3.23 Tabla `exportacion_csv`

| Columna | Tipo | Nullable | Notas |
|---------|------|----------|-------|
| id | UUID | NO | PK |
| usuario_id | UUID | NO | FK → usuario.id |
| periodo | VARCHAR(20) | NO | |
| ruta_archivo | VARCHAR(500) | NO | |
| filas_exportadas | INTEGER | NO | |
| created_at | TIMESTAMPTZ | NO | default now() |

## 4. Migraciones Alembic

### 4.1 `0001_initial_schema.py`
- Crea las 22 tablas con columnas, tipos, FK, UNIQUE, CHECK constraints.
- Habilita extensión `uuid-ossp` o `pgcrypto`.
- Índices y GIN en columnas JSONB.
- Full-text search (spanish) sobre `puesto.nombre`, `puesto.codigo`, `ficha_funcional.datos`.

### 4.2 `0002_versionado_ficha_perfil.py`
- Agrega columna `version` a `ficha_funcional` y `perfil_funcional`.
- Crea tabla `contenido_version` para versionado de preguntas, rúbricas, escenarios, puestos, ajustes, pesos.

### 4.3 Flujo de migración (tests)
- `alembic upgrade head` debe crear todas las tablas sin errores.
- `alembic downgrade base` debe dejar la base vacía sin errores.
- Tests en ambiente aislado (SQLite en memoria para tests unitarios, PostgreSQL test container para integración).

## 5. Seed data (datos ficticios iniciales)

Archivo `seed/usuarios_iniciales.json`:
- 1 especialista (rol especialista, activo, sin 2FA)
- 1 coordinación (rol coordinador, activo, sin 2FA)
- 1 administrador técnico SEC (rol admin, activo, two_factor configurado)

Archivo `seed/datos_minimos.json`:
- 3 casos ficticios con códigos seudónimos (cubriendo discapacidad física, intelectual, auditiva/visual, psicosocial).
- Banco de preguntas inicial por fase (apertura, experiencia, situaciones, cierre).
- 5 puestos del catálogo con demandas JSONB.
- 3 ajustes razonables JAN.

Todos con datos ficticios, sin nombres reales ni cédulas (ética CEISH).

## 6. Casos de prueba TDD (T2)

Deben **fallar primero** (RED), luego implementar modelos/migraciones para que **pasen** (GREEN).

### 6.1 Tests unitarios de modelos (`tests/unit/models/`)

| Test | Qué valida | RF trazable |
|------|-----------|-------------|
| `test_modelo_usuario.py` | crear usuario, hash Argon2, rol, bloqueo tras 5 intentos, unique email | RF-01 |
| `test_modelo_caso.py` | crear caso con código seudónimo, transiciones de estado válidas, estado inicial Registrado | RF-02, RF-01 |
| `test_modelo_ficha.py` | crear ficha con códigos CIF y calificador 0-4, versionado, datos JSONB | RF-06, RF-10, RF-11 |
| `test_modelo_entrevista.py` | crear entrevista con modalidad, turnos con transcript y marcas tiempo, resumen con cita | RF-12, RF-15, RF-16 |
| `test_modelo_estacion.py` | crear estación Jetson, registro heartbeat, ejecución con consentimiento_video condicional | RF-20, RF-23, RF-24 |
| `test_modelo_perfil.py` | crear perfil con dimensiones trazables, aprobado default false, solo aprobado pasa a compatibilidad | RF-26, RF-27, RF-28 |
| `test_modelo_compatibilidad.py` | puntaje 0-100, con_ajustes bool, desglose, variables protegidas excluidas | RF-32, RF-33, RF-35 |
| `test_modelo_informe.py` | crear informe borrador, aprobar, estado entregado | RF-37, RF-38 |
| `test_modelo_auditoria.py` | insert auditoría, verificar que no permite update/delete desde aplicación | RF-41 |
| `test_constraints.py` | código_seudonimo UNIQUE, rol enum, estado enum, calificador 0-4 range, RF-35 exclusión automática variables protegidas en constraints/triggers | RF-02, RF-35 |

### 6.2 Tests de migración (`tests/integration/migrations/`)

| Test | Qué valida |
|------|------------|
| `test_alembic_upgrade.py` | ejecutar `alembic upgrade head` en base de prueba, verificar que todas las 22 tablas existen |
| `test_alembic_downgrade.py` | ejecutar `alembic downgrade base`, verificar que base queda vacía |
| `test_seed_carga.py` | cargar seed de usuarios iniciales y datos mínimos sin errores de FK |

## 7. Criterios de aceptación trazables (T2)

Todos deben cumplirse al finalizar:

- [ ] Las 22 tablas se crean sin errores con `alembic upgrade head`.
- [ ] Migración downgrade a base vacía funciona sin errores.
- [ ] Seed data: 3 usuarios creables (especialista, coordinador, admin con 2FA).
- [ ] `caso.codigo_seudonimo` es UNIQUE (RF-02).
- [ ] `usuario.bloqueado_hasta` se setea tras 5 intentos fallidos (RF-01).
- [ ] `consentimiento.revocado_en` bloquea uso del caso (RF-04).
- [ ] `ficha_funcional.datos` soporta códigos CIF con calificador 0-4 (RF-06).
- [ ] Búsqueda full-text spanish devuelve `d450` al buscar "caminar" (RF-07).
- [ ] `factor_entorno.tipo` es facilitador|barrera (RF-08).
- [ ] `interes_laboral.tipo` es voz|texto|pictograma (RF-09).
- [ ] `perfil_funcional.aprobado` default false; solo aprobado pasa a compatibilidad (RF-28).
- [ ] `compatibilidad.puntaje` es entero 0-100, determinista (RF-32).
- [ ] Variables protegidas (edad, sexo, tipo discapacidad, etnia) excluidas del cálculo (RF-35).
- [ ] Tabla `auditoria` solo permite INSERT desde la aplicación (RF-41).
- [ ] Cobertura de tests ≥70% sobre modelos y migraciones definidas (RNF-17).

## 8. Criterios de definición de terminado (DoD T2)

- [ ] Todos los tests TDD pasan en verde (`pytest tests/unit/models tests/integration/migrations -v`).
- [ ] `alembic upgrade head` exit code 0.
- [ ] Modelos documentados con docstrings y tipos.
- [ ] No hay archivos compartidos en conflicto con T3 o T4 (ver matriz en `00_ARCHITECTURE_EDISSON.md`).
