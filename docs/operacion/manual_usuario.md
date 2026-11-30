# Manual de Usuario — INCLULAB-AI

Guía operativa para el uso del sistema **INCLULAB-AI** dirigida a **Especialistas**, **Coordinación** y **Administración** en Ecuador.

> [!NOTE]
> **Privacidad y funcionamiento local:** INCLULAB-AI funciona de manera 100 % local dentro del laboratorio (incluyendo la inteligencia artificial Ollama, transcripción de voz y síntesis de audio). Ningún dato personal, audio o video sale hacia servicios externos. El acceso web se realiza mediante conexión segura HTTPS (`https://inclulab.local`).

---

## 1. Roles, acceso y seguridad

El sistema aplica el principio de **mínimo privilegio**: cada persona accede únicamente a las funciones necesarias para su rol.

| Rol | Responsabilidades principales |
|-----|-------------------------------|
| **Especialista** (`especialista`) | Gestión de casos asignados, consentimiento informado, ficha funcional CIF, entrevista simulada, escenarios en estación Jetson, revisión y aprobación de perfil funcional-laboral, compatibilidad e informes. |
| **Coordinación** (`coordinador`) | Supervisión de casos, reasignación de casos entre especialistas, gestión del catálogo de puestos y seguimiento operativo. |
| **Administración** (`admin`) | Gestión de cuentas de usuario y roles, monitoreo de estaciones Jetson, consulta de auditoría inmutable, estadísticas anonimizadas y exportación CSV. |

### 1.1 Inicio de sesión

1. Ingrese a la aplicación web (`https://inclulab.local`) e introduzca su **correo electrónico**, **contraseña** y **rol** (`especialista`, `coordinador` o `admin`).
   - Endpoint de referencia: `POST /api/v1/auth/login`
2. **Bloqueo por intentos fallidos:** Si ingresa credenciales incorrectas **5 veces seguidas**, la cuenta se bloquea temporalmente por seguridad (`429 Too Many Requests` — `cuenta_bloqueada`, indicando la hora hasta la que permanecerá bloqueada). Espere el tiempo indicado o comuníquese con Administración.
3. **Doble factor de autenticación (2FA) para Administración:** Si ingresa con el rol `admin`, después del inicio de sesión debe ingresar el código temporal de verificación (2FA).
   - Endpoint de referencia: `POST /api/v1/auth/2fa/verify`
   - Si el código es inválido, el sistema deniega el acceso (`403` — `2fa_invalido`).

### 1.2 Cierre de sesión

Al finalizar su jornada o si deja su computador desatendido, cierre sesión desde el menú de usuario para invalidar el token activo.
- Endpoint de referencia: `POST /api/v1/auth/logout` (retorna `204 No Content`).

---

## 2. Flujo completo para Especialista y Coordinación (M1–M8)

El proceso de evaluación sigue una secuencia ordenada de estados del caso:

```text
Registrado ──▶ Con consentimiento ──▶ En evaluación ──▶ Perfil aprobado ──▶ Informe aprobado ──▶ Entrega
     │                  │                   │                  │                   │
     └──────────────────┴───────────────────┴──────────────────┴───────────────────┴──▶ Revocado
```

> [!IMPORTANT]
> No es posible saltar etapas (por ejemplo, iniciar una entrevista sin consentimiento vigente o calcular compatibilidad sin un perfil aprobado). Si se intenta una transición no permitida, el sistema responderá con `409 Conflict` (`transicion_no_valida`).

---

### 2.1 M1 — Casos seudonimizados, consentimiento, revocación y reasignación

#### Registro y consulta de casos
1. **Registrar un caso nuevo:** Ingrese el **nombre completo** y el **número de documento (cédula)** de la persona usuaria. El sistema genera automáticamente un **código seudónimo** único y asigna el estado `Registrado`.
   - `POST /api/v1/casos`
2. **Listar y filtrar casos:** Puede buscar casos por `estado`, `especialista_id` y paginación (`page`, `size`). En los listados operativos se visualiza el `codigo_seudonimo` para proteger la identidad.
   - `GET /api/v1/casos`
   - Detalle e historial reciente de un caso: `GET /api/v1/casos/{caso_id}`
3. **Cambiar estado del caso:** Para avanzar de etapa, registre el `estado_destino` y el `motivo`.
   - `PATCH /api/v1/casos/{caso_id}/estado`

#### Consentimiento informado y revocación
1. **Registrar consentimiento:** Antes de iniciar cualquier evaluación, explique el alcance a la persona usuaria o su representante legal y registre su aceptación:
   - `version` del documento de consentimiento.
   - `alcance`: indique qué formatos y capturas autoriza (`texto`, `audio`, `video_lsec`, `lectura_facil`).
   - `aceptado_por`: `persona` o `representante`.
   - `POST /api/v1/casos/{caso_id}/consentimiento` (si ya existe un consentimiento registrado, retorna `409` — `consentimiento_ya_existe`).
2. **Revocar consentimiento:** Si la persona usuaria decide retirar su autorización en cualquier momento, ejecute la revocación. El caso pasa inmediatamente a estado `Revocado` y se registra la fecha/hora (`revocado_en`).
   - `POST /api/v1/casos/{caso_id}/consentimiento/revocar`

#### Reasignación de caso
Cuando sea necesario transferir un caso a otro profesional (por disponibilidad o especialidad), **Coordinación** selecciona el `nuevo_especialista_id` e ingresa obligatoriamente un `motivo`. La acción queda registrada en la bitácora de auditoría.
- `POST /api/v1/casos/{caso_id}/reasignar`

---

### 2.2 M2 — Ficha funcional CIF

Permite documentar el funcionamiento de la persona según la Clasificación Internacional del Funcionamiento, de la Discapacidad y de la Salud (CIF).

1. **Consultar ficha:** `GET /api/v1/fichas/{caso_id}`
2. **Buscar códigos CIF en español:** Escriba términos cotidianos en el buscador (por ejemplo, `"caminar"`) para obtener el código CIF, su descripción y dominio (ej. `d450`, `caminar`, `movilidad`).
   - `GET /api/v1/cif/buscar?q=caminar`
3. **Asignar calificadores (0 a 4):** Registre cada código CIF con su calificador del `0` al `4` dentro de `datos`:
   - `0`: Sin dificultad / sin deficiencia
   - `1`: Dificultad ligera
   - `2`: Dificultad moderada
   - `3`: Dificultad grave
   - `4`: Dificultad completa
4. **Factores de entorno:** Agregue códigos ambientales indicando si actúan como `facilitador` o `barrera` y su `descripcion`.
5. **Intereses laborales:** Registre las preferencias de la persona en el formato más accesible (`voz`, `texto` o `pictograma`), guardando el `contenido` y su `transcript` si aplica.
6. **Guardar y versionar:** Cada actualización crea una nueva versión sin sobrescribir el historial previo.
   - Guardar cambios: `PUT /api/v1/fichas/{caso_id}`
   - Ver historial de versiones (quién cambió qué y cuándo): `GET /api/v1/fichas/{caso_id}/versiones`

---

### 2.3 M3 — Entrevista simulada adaptativa

La entrevista laboral simulada se habilita únicamente cuando el caso está en estado `Con consentimiento` y cuenta con consentimiento vigente.

1. **Iniciar entrevista:** Seleccione la modalidad adaptada a la persona:
   - `voz` (interacción hablada con transcripción local `faster-whisper` y voz `Piper TTS`; el texto permanece siempre visible en pantalla).
   - `texto` (interacción escrita).
   - `lectura_facil` (preguntas redactadas en lectura fácil).
   - `POST /api/v1/entrevistas/{caso_id}/iniciar`
   - El motor recorre cuatro fases: `apertura`, `experiencia`, `situaciones` y `cierre`, aplicando automáticamente un filtro que bloquea preguntas prohibidas o discriminatorias.
2. **Registrar turnos de respuesta:** Por cada pregunta (`pregunta_id`), se envía la respuesta en texto (`respuesta_texto`) o ruta de audio (`respuesta_audio_path`) con `timestamp_inicio` y `timestamp_fin`. El sistema devuelve la transcripción, un resumen objetivo con **cita textual enlazada** (sin evaluar fluidez verbal ni contacto visual) y la siguiente pregunta.
   - `POST /api/v1/entrevistas/{entrevista_id}/turnos`
3. **Pausar, retomar y terminar:** Si la persona necesita un descanso o requiere finalizar antes, utilice los controles de sesión:
   - Pausar (`en_pausa`): `POST /api/v1/entrevistas/{entrevista_id}/pausar`
   - Retomar (`en_curso`): `POST /api/v1/entrevistas/{entrevista_id}/retomar`
   - Terminar (`completada`): `POST /api/v1/entrevistas/{entrevista_id}/terminar`
4. **Botón de ayuda:** Si la persona usuaria presiona el botón de ayuda durante la entrevista, puede enviar un mensaje de solicitud. El panel del especialista recibe la alerta en menos de 2 segundos.
   - `POST /api/v1/entrevistas/{entrevista_id}/ayuda`
5. **Consultar transcripción completa:** Revise todos los turnos con sus transcripciones y marcas de tiempo.
   - `GET /api/v1/entrevistas/{entrevista_id}/transcripcion`

---

### 2.4 M4 — Estación física Jetson

Las estaciones físicas permiten evaluar destrezas prácticas en escenarios controlados mediante sensores/cámara (MediaPipe + OpenCV).

1. **Verificar estaciones disponibles:** Consulte qué estaciones están `online` u `offline` según su último heartbeat.
   - Listado: `GET /api/v1/estaciones`
   - Registro técnico de nueva estación: `POST /api/v1/estaciones/registro` (`nombre`, `ip`, `version_agente`)
   - Señal de vida periódica (heartbeat): `POST /api/v1/estaciones/{estacion_id}/heartbeat`
2. **Asignar escenario al caso:** Seleccione el `caso_id` y el `escenario_id`. La estación recibe las instrucciones multimodales (texto, audio, video o pictogramas) e inicia la ejecución en menos de 5 segundos.
   - `POST /api/v1/estaciones/{estacion_id}/escenario/asignar`
3. **Consentimiento condicional de video:** El almacenamiento de video (`video_path`) únicamente se activa si la persona otorgó autorización explícita (`consentimiento_video: true`). En caso contrario, solo se conservan las mediciones numéricas anonimizadas.
4. **Registro de mediciones:** Durante o al finalizar el escenario, se guardan las mediciones estructuradas asociadas a `ejecucion_id`.
   - `POST /api/v1/estaciones/{estacion_id}/mediciones`
5. **Parada de emergencia:** Ante cualquier incomodidad física, fatiga o riesgo de seguridad, presione **Parada de emergencia**. La estación detiene el escenario en menos de 1 segundo (`estado: detenida`).
   - `POST /api/v1/estaciones/{estacion_id}/parada`

---

### 2.5 M5 — Perfil funcional-laboral

El perfil consolida automáticamente la información de la **ficha CIF**, la **entrevista** y los **escenarios físicos**, manteniendo trazabilidad exacta hacia cada fuente.

1. **Revisar perfil integrado y borrador:** Consulte las dimensiones funcionales y el `texto_borrador` generado localmente en lenguaje claro.
   - `GET /api/v1/perfiles/{caso_id}`
2. **Editar y aprobar:** El especialista revisa, edita el texto si es necesario (`texto_editado`) y aprueba el perfil (`aprobado_por`).
   - `POST /api/v1/perfiles/{caso_id}/aprobar`
   - Si las fuentes obligatorias están incompletas, el sistema bloquea la aprobación (`403` — `perfil_no_aprobable`).

> [!IMPORTANT]
> Solo un perfil con `aprobado: true` puede utilizarse para calcular compatibilidad laboral.

---

### 2.6 M6 y M7 — Catálogo de puestos, ajustes razonables JAN y compatibilidad laboral

#### Catálogo de puestos y ajustes razonables
1. **Consultar puestos de trabajo:** Filtre por `estado` (ej. `activo`) o `dimension`.
   - `GET /api/v1/puestos`
2. **Crear puesto nuevo:** Ingrese `codigo`, `nombre`, `demandas`, `condiciones_entorno` y `fuente`. Todo puesto nuevo se crea por defecto en estado `borrador` hasta su validación.
   - `POST /api/v1/puestos`
3. **Consultar biblioteca de ajustes razonables (JAN):** Busque adaptaciones por `dimension` o `limitacion`, incluyendo `costo_estimado` y `referencia`.
   - `GET /api/v1/ajustes`

#### Compatibilidad laboral determinista (0–100)
1. **Calcular compatibilidad:** Seleccione el `perfil_id` aprobado, el `puesto_id` e indique si el cálculo se realiza **sin ajustes** o **con ajustes razonables** (`con_ajustes: true|false`).
   - `POST /api/v1/compatibilidad/calcular`
   - **Determinismo:** Para las mismas entradas, el motor devuelve siempre exactamente el mismo puntaje entre `0` y `100`.
   - **Explicabilidad:** Entrega el `desglose` por dimensión, las `brechas` detectadas y los `ajustes_sugeridos`.
   - **Equidad (variables protegidas):** El cálculo excluye explícitamente `edad`, `sexo`, `tipo_discapacidad` y `etnia` (`variables_excluidas`).
2. **Consultar ranking del caso:** Visualice los puestos ordenados por compatibilidad con su explicación.
   - `GET /api/v1/compatibilidad/{caso_id}`
3. **Descartar un puesto:** Si un puesto sugerido no es pertinente para la persona usuaria, regístrelo como descartado ingresando obligatoriamente el `motivo`.
   - `POST /api/v1/compatibilidad/{compatibilidad_id}/descartar`

---

### 2.7 M8 — Informes accesibles

1. **Consultar borrador del informe:** Revise el `contenido_html` (incluye versión en lectura fácil) y el estado actual (`borrador`, `aprobado` o `entregado`).
   - `GET /api/v1/informes/{caso_id}`
2. **Generar PDF accesible:** Genera el documento PDF mediante WeasyPrint con estructura semántica compatible con el lector de pantalla **NVDA** y sin exponer datos personales sensibles innecesarios.
   - `POST /api/v1/informes/{caso_id}/generar-pdf`
3. **Aprobar informe:** Una vez verificado, el especialista aprueba el informe final para su entrega.
   - `POST /api/v1/informes/{caso_id}/aprobar` (enviando `aprobado_por`).

---

## 3. Guía para Administración (M9)

Las funciones de este módulo están restringidas al rol `admin` (con 2FA verificado).

### 3.1 Gestión de usuarios y revocación de sesiones
- **Listar usuarios:** Visualice cuentas, roles y estado `activo`.
  - `GET /api/v1/admin/usuarios`
- **Crear usuario:** Registre `email`, `password`, `rol` (`especialista`, `coordinador` o `admin`) y si requiere `two_factor`.
  - `POST /api/v1/admin/usuarios`
- **Desactivar usuario y cerrar sesiones:** Al cambiar `{ "activo": false }`, el sistema revoca y cierra de inmediato todas las sesiones activas de esa cuenta, informando cuántas sesiones fueron cerradas (`sesiones_cerradas`).
  - `PATCH /api/v1/admin/usuarios/{usuario_id}`

### 3.2 Auditoría inmutable
Consulte la bitácora completa de acciones del sistema filtrando por `usuario_id`, `entidad` (ej. `caso`) y rango de fechas (`desde`, `hasta`). Esta bitácora es **de solo lectura**: no puede modificarse ni eliminarse desde la aplicación.
- `GET /api/v1/admin/auditoria`

### 3.3 Estadísticas anonimizadas (grupos ≥ 5)
Consulte indicadores agregados por `tipo` (ej. `evaluaciones`) y `periodo` (ej. `mensual`). Por privacidad, el sistema solo muestra resultados en **grupos de 5 o más personas** (`grupos ≥ 5`) para evitar la reidentificación.
- `GET /api/v1/admin/estadisticas`

### 3.4 Exportación CSV anonimizada
Descargue un archivo CSV con datos agregados/anonimizados para análisis institucional. El archivo **no incluye nombres, números de cédula, audios ni videos**.
- `GET /api/v1/admin/export.csv`

---

## 4. Modo de contingencia y solución rápida de errores

### 4.1 Modo de contingencia (si falla la IA local o la estación Jetson)

Si durante una atención ocurre una falla temporal en el motor de IA local (Ollama) o en la estación física Jetson (por ejemplo, estación `offline` o sin respuesta de cámara/micrófono):

1. **No detenga la atención ni pierda la información:** La evaluación puede continuar en **modo manual**.
2. **Estación Jetson no disponible:** Realice la observación práctica de forma presencial con instrumentos físicos y registre las mediciones manualmente mediante el formulario de contingencia (`POST /api/v1/estaciones/{estacion_id}/mediciones` o registrando los hallazgos directamente en la ficha funcional CIF `PUT /api/v1/fichas/{caso_id}`).
3. **IA local (Ollama / STT / TTS) no responde:**
   - En **entrevista**, utilice la modalidad `texto` o `lectura_facil` leyendo las preguntas del banco en pantalla y transcribiendo manualmente las respuestas en `respuesta_texto`.
   - En **perfil funcional-laboral**, redacte directamente el resumen en lenguaje claro en `texto_editado` al momento de aprobar el perfil (`POST /api/v1/perfiles/{caso_id}/aprobar`).
4. Reporte la novedad al rol `admin` para que revise el estado de los contenedores o estaciones.

### 4.2 Tabla rápida de errores HTTP comunes

| Código | Significado | Causa habitual en INCLULAB-AI | Qué hacer |
|--------|-------------|-------------------------------|-----------|
| **401** | No autorizado (`Unauthorized`) | Sesión expirada, token faltante o credenciales incorrectas en el login. | Vuelva a iniciar sesión en `/api/v1/auth/login`. |
| **403** | Prohibido (`Forbidden`) | Su rol no tiene permiso para esa acción, código 2FA inválido, o intenta aprobar un perfil sin fuentes completas (`perfil_no_aprobable`). | Verifique que ingresó con el rol correcto, confirme el código 2FA (si es `admin`) o complete ficha/entrevista/escenarios antes de aprobar el perfil. |
| **404** | No encontrado (`Not Found`) | El identificador (`caso_id`, `entrevista_id`, `estacion_id`, etc.) no existe o fue escrito incorrectamente. | Actualice el listado y verifique que el registro exista. |
| **409** | Conflicto (`Conflict`) | Transición de estado inválida en la máquina de estados del caso (`transicion_no_valida`) o intento de registrar un consentimiento que ya existe (`consentimiento_ya_existe`). | Revise el estado actual del caso y siga el flujo secuencial permitido. |
| **429** | Demasiadas solicitudes (`Too Many Requests`) | Superó los **5 intentos fallidos** de inicio de sesión (`cuenta_bloqueada`). | Espere hasta la hora indicada en `bloqueado_hasta` antes de volver a intentar o contacte a Administración. |
