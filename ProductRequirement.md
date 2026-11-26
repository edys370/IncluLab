# INCLULAB-AI — Documento de Requerimientos del Producto (SRS)

> **Nota:** Documento generado a partir de [ProducRequirements.pdf](./ProducRequirements.pdf), organizado por **etapas** (sin fechas de calendario) y con la asignación de responsabilidades actualizada para **Edisson Morocho (Backend)** y **Cristian (Frontend)**.

---

## 1. Introducción

### 1.1 Propósito
Construir una plataforma web local para que un especialista de INCLULAB complete todo el proceso de evaluación funcional-laboral de una persona con discapacidad: registrar a la persona, llenar su ficha funcional (CIF), aplicar una entrevista simulada adaptativa y escenarios prácticos en las estaciones físicas del laboratorio, y obtener un perfil y un informe de compatibilidad laboral con los ajustes razonables sugeridos.

**Regla fundamental:** *La IA propone; el especialista revisa y decide. Ningún resultado sale del sistema sin su aprobación.*

### 1.2 Alcance

**Incluido:**
- Plataforma web para especialistas, personas evaluadas y administración.
- Ficha funcional digital basada en la Clasificación Internacional del Funcionamiento (CIF) de la OMS.
- Entrevista laboral simulada con IA que adapta la forma de preguntar y responder a cada persona (voz, texto, lectura fácil, subtítulos).
- Escenarios prácticos en las estaciones físicas de INCLULAB, con cámara y micrófono conectados a un Jetson.
- Perfil funcional-laboral y cálculo de compatibilidad con puestos, con explicación y ajustes razonables sugeridos.
- Catálogo de puestos con sus demandas, informes en PDF y panel del especialista.
- Instalación en la red local del laboratorio, sin depender de servicios en la nube.

**Fuera de alcance:**
- Intermediación laboral real (el sistema no publica candidatos ni los envía a empresas).
- Diagnóstico médico o calificación oficial de discapacidad (eso corresponde al MSP).
- Interpretación automática de Lengua de Señas (para personas sordas se usa intérprete o modo texto).
- Diseño clínico de fichas, preguntas y escenarios (lo define INCLULAB; el equipo de desarrollo lo implementa).
- Aplicación móvil nativa.

### 1.3 Usuarios del sistema
| Rol | Qué hace | Qué necesita del sistema |
| :--- | :--- | :--- |
| **Persona evaluada** | Da su consentimiento, responde la entrevista, realiza los escenarios, recibe su informe | Interfaz accesible, instrucciones claras, sentirse evaluada con justicia |
| **Representante legal** | Consiente por la persona cuando ella no puede hacerlo legalmente | Explicación clara de qué se hace con los datos |
| **Especialista de INCLULAB** | Conduce la evaluación, revisa y aprueba todo lo que propone la IA | Ahorrar tiempo, ver en qué se basa cada sugerencia, poder corregirla |
| **Coordinación de INCLULAB** | Mantiene preguntas, escenarios, puestos y criterios; ve estadísticas | Editar el contenido sin programar |
| **Administrador técnico (SEC)** | Instala, actualiza, respalda y gestiona cuentas | Despliegue con un comando y registros claros |

---

## 2. Descripción General y Flujo de Evaluación

La plataforma corre en un servidor local del laboratorio (estación de trabajo con GPU) y se usa desde el navegador (Chrome, Firefox, Edge recientes con lectores de pantalla NVDA y TalkBack).

### Flujo de una evaluación (8 pasos)
1. **Registro y consentimiento:** El especialista crea el caso. La persona (o su representante legal) lee el consentimiento en el formato que necesite y lo acepta.
2. **Ficha funcional:** El especialista registra funciones, actividades y factores del entorno con códigos CIF, más preferencias e intereses laborales.
3. **Configuración de apoyos:** Con la ficha, el sistema propone la modalidad de la entrevista (voz, texto, lectura fácil, subtítulos, tiempo extra, pausas) y el especialista la confirma.
4. **Entrevista simulada:** La IA conduce una entrevista laboral de práctica de 15 a 25 minutos, adapta las preguntas a las respuestas y registra la transcripción.
5. **Escenarios en estaciones:** La persona realiza las tareas prácticas que el especialista elige. El Jetson mide tiempos, precisión y otros indicadores.
6. **Perfil funcional-laboral:** El sistema integra ficha, entrevista y escenarios. El especialista lo revisa, corrige y aprueba.
7. **Compatibilidad:** El sistema compara el perfil aprobado con los puestos del catálogo, muestra la compatibilidad sin y con ajustes razonables y explica cada resultado.
8. **Informe:** El especialista edita y aprueba el informe final en PDF, que se entrega a la persona en formato accesible.

*Cada paso queda registrado y el especialista puede pausar el proceso en cualquier punto y retomarlo otro día.*

### Estados de un caso
- `Registrado` (caso con código seudónimo) → `Con consentimiento` (versión y alcance) → `En evaluación` (ficha, entrevista y escenarios; admite pausa/retoma) → `Perfil aprobado` (pasa a compatibilidad) → `Informe aprobado` (PDF accesible) → Entrega.
- `Revocado`: la revocación del consentimiento puede ocurrir desde cualquier estado; bloquea todo uso del caso y marca los datos para eliminación.

---

## 3. Arquitectura, Stack y Restricciones

### 3.1 Restricciones clave
- **Privacidad (LOPDP):** Los datos de discapacidad son sensibles; no salen del laboratorio ni se envían a APIs externas de IA.
- **Código abierto:** Solo modelos y librerías de código abierto o con licencia que permita su uso (sin pago por uso).
- **Control humano:** La IA no decide; toda sugerencia requiere aprobación del especialista.
- **Ética (CEISH):** El pilotaje con personas reales no empieza sin el aval del CEISH; durante el desarrollo se trabaja únicamente con datos ficticios.
- **Stack del SEC:** Caddy, Docker Compose y PostgreSQL.

### 3.2 Stack tecnológico
| Capa | Elección | Propósito |
| :--- | :--- | :--- |
| **Interfaz** | React + TypeScript + Vite + React Aria | Accesibilidad de teclado y lector de pantalla resuelta en componentes base |
| **API** | Python 3.12 + FastAPI + SQLModel + Alembic | Monolito modular, validación y documentación OpenAPI automática |
| **Base de datos** | PostgreSQL | Datos relacionales y `JSONB` para respuestas y mediciones variables |
| **LLM** | Ollama (modelo abierto de 7B a 14B parámetros cuantizado) | Corre en 16 GB de GPU local; en portátiles de desarrollo se usa modelo pequeño |
| **Voz a texto** | `faster-whisper` | Transcripción local en GPU o CPU |
| **Texto a voz** | Piper | Voces en español que corren en local |
| **Visión en estaciones** | MediaPipe + OpenCV (Python) | Detección de manos, cuerpo y rostro en cada Jetson Orin Nano |
| **Informes** | Plantillas HTML → PDF con WeasyPrint | El mismo HTML sirve para vista accesible en pantalla |
| **Servidor web** | Caddy 2 | HTTPS automático en la red local |
| **Contenedores / CI / Respaldos** | Docker Compose, GitHub Actions, `pg_dump` diario a disco cifrado | Despliegue con un comando e imágenes `amd64` (servidor) y `arm64` (Jetson) |

---

## 4. Repartición de Responsabilidades (Edisson Morocho y Cristian)

Los roles no son cerrados: cada integrante lidera su área, pero en cada planificación de sprint (cada dos semanas) pueden tomar tareas del otro lado según carga e interés. El contrato de la API (OpenAPI) se acuerda primero al inicio de cada módulo para que ambos avancen en paralelo.

### 4.1 Resumen de áreas

| Responsabilidad | **Edisson Morocho · Backend** | **Cristian · Frontend** |
| :--- | :--- | :--- |
| **Lidera (Core)** | • API (FastAPI) y base de datos (PostgreSQL / Alembic)<br>• Transiciones de estado de los casos en la API<br>• Motor de entrevista (guion adaptativo, turnos, filtros)<br>• Servicio de IA (Ollama, `faster-whisper`, Piper)<br>• Agente del Jetson y mediciones (MediaPipe + OpenCV)<br>• Motor de perfil y compatibilidad<br>• Trabajos en segundo plano, seguridad, respaldos (`pg_dump`) y despliegue (Docker / Caddy) | • Interfaz web de todos los módulos (React + TypeScript + React Aria)<br>• Experiencia de la entrevista (voz, texto, subtítulos, lectura fácil, alto contraste)<br>• Pantalla de la estación para la persona evaluada<br>• Panel del especialista (incluyendo visualización del estado de cada caso)<br>• Consola de administración y editor de contenido<br>• Informes en HTML y PDF accesible<br>• Accesibilidad (WCAG 2.2 AA, teclado, NVDA, TalkBack) |
| **Actividades opcionales según interés** | • Prompts y pruebas del LLM (`ia/prompts/`, `ia/evaluaciones/`)<br>• Importación de O*NET<br>• Generación del PDF (WeasyPrint)<br>• Endpoints de estadísticas | • Vista en vivo de la estación<br>• Visualización gráfica del perfil y de la compatibilidad<br>• Pruebas con usuarios<br>• Avatar del entrevistador |
| **Trabajo conjunto (Ambos)** | • Contrato de la API (OpenAPI) al inicio de cada módulo<br>• Pruebas de punta a punta (E2E)<br>• Revisión de código cruzada (Pull Requests)<br>• Demostraciones quincenales a INCLULAB y documentación | • *(Mismas responsabilidades conjuntas)* |

### 4.2 Repartición detallada por módulo

| Módulo | Qué construye **Edisson Morocho (Backend)** | Qué construye **Cristian (Frontend)** |
| :--- | :--- | :--- |
| **M1. Identidad, casos y consentimiento** | Autenticación, roles, 2FA admin, bloqueo tras 5 intentos, seudonimización, registro/revocación de consentimiento, máquina de estados en API, reasignación y auditoría | Pantallas de login/2FA, creación de casos, flujo de consentimiento multimodal (texto, lectura fácil, audio, video LSEC), visualización de estado en panel |
| **M2. Ficha funcional (CIF)** | Modelos y endpoints de ficha CIF, calificadores 0–4, búsqueda de códigos en español, factores del entorno, versionado de ficha y configuración dinámica | Formulario ágil de ficha CIF, buscador en español, marcado de facilitadores/barreras, captura de intereses (voz, texto, pictogramas), interfaz de versiones |
| **M3. Entrevista simulada adaptativa** | Motor de entrevista por fases, integración con Ollama, filtro estricto de banco de preguntas/temas prohibidos, `faster-whisper` (con marcas de tiempo), Piper (TTS), resúmenes con citas, alertas de ayuda | Interfaz adaptativa (voz, texto, lectura fácil, subtítulos en vivo, letra grande, alto contraste), revisión/corrección de transcripción, botones de pausa/retoma/ayuda, avatar opcional |
| **M4. Escenarios en estaciones físicas** | Servicio `agente-estacion` en Jetson (registro HTTPS, recepción de escenario, captura cámara/micrófono, MediaPipe + OpenCV), guardado condicional de video, parada de emergencia, registro manual | Consola de definición de escenarios (texto, audio, video, pictogramas), pantalla de instrucciones en estación, registro manual en panel, vista en vivo, botón de parada |
| **M5. Perfil funcional-laboral** | Motor de integración (ficha + entrevista + escenarios) con trazabilidad a fuente, generación de borrador en lenguaje claro con LLM, endpoint de aprobación y bloqueo | Vista de revisión del perfil con enlaces a fuentes, edición de texto generado por el LLM, flujo de aprobación explícita |
| **M6. Puestos, demandas y ajustes** | Esquema y CRUD de catálogo de puestos y biblioteca de ajustes razonables (JAN), importador de O*NET (en borrador) | Pantallas de catálogo de puestos, gestión de demandas y biblioteca de ajustes razonables, revisión de borradores O*NET |
| **M7. Compatibilidad laboral** | Motor determinista de cálculo 0–100 (sin y con ajustes), desglose de brechas y explicabilidad, exclusión estricta de variables protegidas (pruebas automáticas), registro de descartes/agregados | Visualización de ranking de puestos, comparativa sin/con ajustes, desglose de brechas y explicaciones, acciones de descartar/agregar puesto con motivo |
| **M8. Informes y panel del especialista** | Endpoints de pendientes del especialista, generación de PDF accesible (WeasyPrint) o datos para plantilla, agregación anonimizada de estadísticas (grupos ≥ 5) | Panel principal del especialista (pendientes y estados), vista HTML del informe accesible, versión en lectura fácil, tablero de estadísticas |
| **M9. Administración, contenido y auditoría** | Gestión de usuarios/roles y cierre de sesiones al desactivar, bitácora de auditoría inmutable, editor versionado de contenido, monitoreo de estado de Jetson, exportación CSV anonimizada | Consola de administración de usuarios, visor de bitácora, editor visual de contenido sin código, indicador de estado de estaciones, botón de exportación CSV |

---

## 5. Requerimientos Funcionales (44 RF)

Prioridades: **Debe** (indispensable), **Debería** (si la etapa/capacidad lo permite), **Podría** (solo si sobra tiempo).

### M1. Identidad, casos y consentimiento
| ID | Requerimiento | Prioridad | Criterio de aceptación | Responsable principal |
| :--- | :--- | :--- | :--- | :--- |
| **RF-01** | Iniciar sesión con roles: especialista, coordinación y administrador; segundo factor para administración | Debe | Un especialista no accede a la consola de administración; la cuenta se bloquea tras 5 intentos fallidos | Edisson Morocho (API/Auth) + Cristian (UI) |
| **RF-02** | Crear casos de personas evaluadas con datos mínimos y un código seudónimo | Debe | Solo los especialistas asignados ven el nombre; el resto del sistema usa el código | Edisson Morocho (API/Permisos) + Cristian (UI) |
| **RF-03** | Registrar el consentimiento informado en texto, lectura fácil, audio y video con intérprete de LSEC, aceptado por la persona o su representante | Debe | No se puede iniciar ninguna evaluación sin consentimiento vigente; se guardan versión, fecha y quién aceptó | Edisson Morocho (API/Estado) + Cristian (UI multimodal) |
| **RF-04** | Revocar el consentimiento | Debe | Al revocar se bloquea todo uso del caso y queda marcado para eliminación | Edisson Morocho (API/Bloqueo) + Cristian (UI) |
| **RF-05** | Asignar y reasignar casos entre especialistas | Debería | El cambio queda en la bitácora de auditoría | Edisson Morocho (API) + Cristian (UI) |

### M2. Ficha funcional (CIF)
| ID | Requerimiento | Prioridad | Criterio de aceptación | Responsable principal |
| :--- | :--- | :--- | :--- | :--- |
| **RF-06** | Formulario de ficha con el conjunto de códigos CIF que defina INCLULAB y su calificador de 0 a 4 | Debe | Un especialista completa una ficha de 30 códigos en menos de 15 minutos | Cristian (Formulario) + Edisson Morocho (API) |
| **RF-07** | Buscar códigos CIF por texto en español | Debería | Buscar "caminar" devuelve `d450` en los primeros resultados | Edisson Morocho (Búsqueda) + Cristian (UI) |
| **RF-08** | Registrar factores del entorno (facilitadores y barreras), apoyos y productos de apoyo actuales | Debe | Cada factor se marca como facilitador o barrera | Cristian (UI) + Edisson Morocho (API) |
| **RF-09** | Registrar intereses, experiencia y preferencias laborales con la participación de la persona | Debe | Los campos admiten respuesta por voz, texto o selección con pictogramas | Cristian (UI multimodal) + Edisson Morocho (API/STT) |
| **RF-10** | Guardar versiones de la ficha | Debería | Se puede ver quién cambió qué y cuándo | Edisson Morocho (Versionado) + Cristian (Historial UI) |
| **RF-11** | Configurar la estructura de la ficha desde la consola | Debe | Agregar un código nuevo no requiere cambiar código fuente | Edisson Morocho (Esquema) + Cristian (Consola) |

### M3. Entrevista simulada adaptativa
| ID | Requerimiento | Prioridad | Criterio de aceptación | Responsable principal |
| :--- | :--- | :--- | :--- | :--- |
| **RF-12** | Ofrecer modalidades: voz, texto, lectura fácil, subtítulos en vivo, letra grande y alto contraste, sin límite de tiempo y con pausas. El sistema propone la modalidad según la ficha y el especialista la confirma | Debe | Con fichas de prueba, una persona sorda recibe texto con subtítulos y una ciega, voz compatible con lector de pantalla | Cristian (Modalidades UI) + Edisson Morocho (Regla de propuesta) |
| **RF-13** | Conducir la entrevista por fases (apertura, experiencia, situaciones laborales, cierre) con el banco de preguntas de INCLULAB; el LLM reformula cada pregunta a la modalidad sin cambiar su sentido | Debe | El especialista aprueba al menos 45 de 50 reformulaciones de muestra | Edisson Morocho (Motor + LLM) |
| **RF-14** | Elegir la siguiente pregunta o repreguntar según la respuesta, siempre dentro del banco; nunca preguntar por diagnóstico, salud, religión, política ni vida privada | Debe | En 30 entrevistas de prueba, cero preguntas fuera de lo permitido (filtro automático más revisión humana) | Edisson Morocho (Motor + Filtro) |
| **RF-15** | Transcribir la voz con marcas de tiempo y permitir que la persona revise y corrija su respuesta antes de enviarla | Debe | Error de palabras de 15 % o menos en audios de prueba en español ecuatoriano; si hay dificultades de habla, se ofrece texto | Edisson Morocho (`faster-whisper`) + Cristian (UI de revisión) |
| **RF-16** | Resumir cada respuesta frente a la rúbrica, citando la frase en que se basa; sin evaluar fluidez, contacto visual, velocidad ni otros rasgos ligados a la discapacidad | Debe | Cada resumen enlaza su cita; la rúbrica no contiene esos rasgos | Edisson Morocho (LLM + Prompts) |
| **RF-17** | Permitir a la persona pausar, retomar o terminar cuando quiera, y pedir ayuda al especialista con un botón | Debe | El aviso de ayuda llega al panel del especialista en menos de 2 segundos | Edisson Morocho (Eventos/API) + Cristian (Botón/Alerta UI) |
| **RF-18** | Mostrar un entrevistador con voz y texto; avatar animado opcional | Podría | El texto de cada pregunta está siempre visible | Cristian (UI/Avatar) + Edisson Morocho (Piper TTS) |

### M4. Escenarios en estaciones físicas
| ID | Requerimiento | Prioridad | Criterio de aceptación | Responsable principal |
| :--- | :--- | :--- | :--- | :--- |
| **RF-19** | Definir escenarios desde la consola: instrucciones (texto, audio, video, pictogramas), duración, mediciones y reglas de seguridad | Debe | Un escenario nuevo se crea sin programar | Cristian (Consola) + Edisson Morocho (API) |
| **RF-20** | El agente del Jetson se registra en la API, recibe el escenario asignado, muestra las instrucciones en la pantalla de la estación y captura video y audio | Debe | El escenario arranca desde el panel en menos de 5 segundos | Edisson Morocho (Agente Jetson) + Cristian (Pantalla estación) |
| **RF-21** | Medir de forma automática con MediaPipe y OpenCV lo que defina cada escenario: tiempos, repeticiones, aciertos, uso de cada mano, trayectorias y zonas de trabajo | Debe | En 20 ejecuciones, diferencia de 10 % o menos frente a la medición manual del especialista | Edisson Morocho (Visión/Jetson) |
| **RF-22** | Registrar a mano observaciones y mediciones | Debe | Funciona aunque el Jetson esté apagado | Cristian (UI manual) + Edisson Morocho (API) |
| **RF-23** | Ver la estación en vivo desde el panel del especialista | Debería | Retardo menor a 1 segundo en la red del laboratorio | Edisson Morocho (Stream Jetson) + Cristian (Visor UI) |
| **RF-24** | Guardar el video solo si la persona lo consintió; por defecto se guardan solo las mediciones | Debe | Sin consentimiento de video, el disco no contiene ningún archivo de video del caso | Edisson Morocho (Agente/Storage) |
| **RF-25** | Detener el escenario de inmediato desde la estación o desde el panel | Debe | La parada responde en menos de 1 segundo | Edisson Morocho (Control Jetson) + Cristian (Botón UI) |

### M5. Perfil funcional-laboral
| ID | Requerimiento | Prioridad | Criterio de aceptación | Responsable principal |
| :--- | :--- | :--- | :--- | :--- |
| **RF-26** | Integrar ficha, entrevista y escenarios en las dimensiones acordadas con INCLULAB | Debe | Cada valor del perfil enlaza a la fuente que lo originó | Edisson Morocho (Motor perfil) + Cristian (Visualización) |
| **RF-27** | Redactar fortalezas, apoyos necesarios y preferencias en lenguaje claro con el LLM; texto editable | Debería | El especialista puede editar todo el texto antes de aprobarlo | Edisson Morocho (LLM) + Cristian (Editor UI) |
| **RF-28** | Aprobar el perfil; solo un perfil aprobado pasa a compatibilidad | Debe | Un perfil sin aprobar no aparece en el módulo de compatibilidad | Edisson Morocho (Validación API) + Cristian (Flujo UI) |

### M6. Puestos, demandas y ajustes
| ID | Requerimiento | Prioridad | Criterio de aceptación | Responsable principal |
| :--- | :--- | :--- | :--- | :--- |
| **RF-29** | Catálogo de puestos con su demanda en las mismas dimensiones del perfil, condiciones del entorno y fuente de la información | Debe | Al menos 30 puestos cargados para el pilotaje | Edisson Morocho (API/BD) + Cristian (UI catálogo) |
| **RF-30** | Importar demandas base de O*NET (habilidades, capacidades, contexto de trabajo), traducidas y mapeadas a las dimensiones | Podría | Un puesto importado queda en borrador hasta que INCLULAB lo revisa | Edisson Morocho (Script/Importador) + Cristian (UI revisión) |
| **RF-31** | Biblioteca de ajustes razonables por dimensión y limitación, con costo estimado y referencia | Debe | Cada brecha del cálculo de compatibilidad tiene al menos un ajuste sugerido o la marca "sin ajuste conocido" | Edisson Morocho (API/BD) + Cristian (UI biblioteca) |

### M7. Compatibilidad laboral
| ID | Requerimiento | Prioridad | Criterio de aceptación | Responsable principal |
| :--- | :--- | :--- | :--- | :--- |
| **RF-32** | Calcular la compatibilidad perfil–puesto de 0 a 100, sin y con ajustes razonables, con desglose por dimensión | Debe | Para 50 puestos tarda menos de 2 segundos; las mismas entradas dan siempre el mismo resultado | Edisson Morocho (Motor cálculo) |
| **RF-33** | Explicar cada resultado: brechas, ajuste que cierra cada una y datos utilizados | Debe | Ningún puntaje aparece sin su explicación | Edisson Morocho (Lógica) + Cristian (UI desglose) |
| **RF-34** | Ordenar los puestos sugeridos y permitir que el especialista descarte o agregue puestos, con motivo | Debe | El motivo queda guardado y visible en el informe interno | Cristian (UI) + Edisson Morocho (API) |
| **RF-35** | Excluir edad, sexo, tipo de discapacidad y etnia del cálculo; solo cuentan funcionamiento y demandas | Debe | Una prueba automática falla si alguna de esas variables entra al cálculo | Edisson Morocho (Motor + Test automático) |

### M8. Informes y panel del especialista
| ID | Requerimiento | Prioridad | Criterio de aceptación | Responsable principal |
| :--- | :--- | :--- | :--- | :--- |
| **RF-36** | Panel con los casos, el estado de cada paso y lo pendiente de aprobar | Debe | El especialista ve sus pendientes al entrar | Cristian (Panel UI) + Edisson Morocho (API) |
| **RF-37** | Informe en PDF accesible y en web: perfil, puestos compatibles y ajustes; aprobado por el especialista | Debe | El PDF se lee en orden con NVDA y tiene títulos y texto alternativo | Cristian (Plantilla HTML/Accesibilidad) + Edisson Morocho (Generación PDF) |
| **RF-38** | Versión del informe en lectura fácil para la persona | Debería | INCLULAB valida el formato con dos personas con discapacidad intelectual | Cristian (Plantilla lectura fácil) + Edisson Morocho (Generación) |
| **RF-39** | Estadísticas agregadas y anonimizadas: evaluaciones, tiempos, sugerencias aceptadas y corregidas | Debería | Ningún gráfico muestra grupos de menos de 5 personas | Edisson Morocho (Agregación API) + Cristian (Gráficos UI) |

### M9. Administración, contenido y auditoría
| ID | Requerimiento | Prioridad | Criterio de aceptación | Responsable principal |
| :--- | :--- | :--- | :--- | :--- |
| **RF-40** | Gestionar usuarios y roles | Debe | Desactivar un usuario cierra sus sesiones abiertas | Edisson Morocho (API/Sesiones) + Cristian (UI admin) |
| **RF-41** | Bitácora de auditoría: quién vio, cambió o exportó qué y cuándo | Debe | La bitácora no se puede editar desde la aplicación | Edisson Morocho (Registro inmutable) + Cristian (Visor UI) |
| **RF-42** | Editor de contenido con versiones: preguntas, rúbricas, escenarios, puestos, ajustes y pesos | Debe | Cada evaluación guarda la versión de contenido con que se hizo | Cristian (Editor UI) + Edisson Morocho (Versionado API) |
| **RF-43** | Registro de estaciones (Jetson) y su estado | Debería | El panel muestra si cada estación está en línea | Edisson Morocho (Heartbeat API) + Cristian (Indicador UI) |
| **RF-44** | Exportar datos anonimizados para investigación en CSV | Debería | La exportación no incluye nombres, cédulas ni archivos de audio o video | Edisson Morocho (Exportador CSV) + Cristian (Botón UI) |

---

## 6. Requerimientos No Funcionales (20 RNF)

| ID | Categoría | Requerimiento | Cómo se verifica | Responsable principal |
| :--- | :--- | :--- | :--- | :--- |
| **RNF-01** | Accesibilidad | Cumplir WCAG 2.2 nivel AA en todas las pantallas de la persona evaluada y del especialista | Revisión con axe y prueba manual con teclado, NVDA y TalkBack en cada sprint | Cristian |
| **RNF-02** | Accesibilidad | Todo se puede hacer solo con teclado y con lector de pantalla | Flujo completo de prueba sin mouse | Cristian |
| **RNF-03** | Accesibilidad | Texto ampliable al 200 % sin perder contenido; contraste mínimo 4,5:1 | Revisión con herramientas del navegador | Cristian |
| **RNF-04** | Accesibilidad | Toda instrucción de voz tiene texto; todo video tiene subtítulos; las instrucciones clave tienen versión en lectura fácil | Lista de chequeo de contenido | Cristian |
| **RNF-05** | Usabilidad | Personas con discapacidad prueban la interfaz antes del pilotaje | Al menos 5 personas de distintos tipos de discapacidad completan una entrevista de prueba sin ayuda técnica | Ambos (lidera Cristian) |
| **RNF-06** | Privacidad | Ningún dato personal se envía a servicios externos; la IA corre en local | Revisión del tráfico de red durante una evaluación completa | Edisson Morocho |
| **RNF-07** | Seguridad | HTTPS en toda la red; contraseñas con Argon2; disco de datos cifrado; segundo factor para administradores | Revisión de configuración antes del pilotaje | Edisson Morocho |
| **RNF-08** | Seguridad | Mínimo privilegio: cada rol ve solo lo que necesita | Pruebas automáticas de permisos por rol | Edisson Morocho |
| **RNF-09** | Equidad | Las rúbricas y el cálculo no penalizan rasgos ligados a la discapacidad | Revisión de rúbricas por INCLULAB y prueba con perfiles equivalentes que solo cambian el tipo de discapacidad | Edisson Morocho |
| **RNF-10** | Equidad | Se mide cuánto corrige el especialista a la IA, por tipo de discapacidad | Informe de correcciones al cierre del pilotaje; diferencias grandes se investigan | Edisson Morocho |
| **RNF-11** | Transparencia | La persona sabe cuándo habla con una IA y qué se hace con sus respuestas | Aviso visible al inicio de la entrevista | Cristian |
| **RNF-12** | Rendimiento | La IA responde en la entrevista en 3 segundos o menos (voz a texto, LLM y texto a voz) | Medición en la estación de trabajo con 20 turnos de prueba | Edisson Morocho |
| **RNF-13** | Rendimiento | El análisis de video en el Jetson procesa al menos 15 cuadros por segundo | Medición en cada escenario | Edisson Morocho |
| **RNF-14** | Rendimiento | Las pantallas cargan en menos de 2 segundos en la red del laboratorio | Medición con las herramientas del navegador | Cristian |
| **RNF-15** | Disponibilidad | Si falla un Jetson o el LLM, la evaluación continúa en modo manual | Prueba de apagado durante una evaluación | Ambos |
| **RNF-16** | Respaldo | Respaldo diario de base de datos y archivos; restauración probada una vez al mes | Registro de la prueba de restauración | Edisson Morocho |
| **RNF-17** | Mantenibilidad | Pruebas automáticas de al menos 70 % del código de API y motores; CI verde para fusionar | Reporte de cobertura en GitHub Actions | Edisson Morocho (API/Motores) + Ambos (CI) |
| **RNF-18** | Mantenibilidad | Instalación completa con un comando y manual de operación | Un tercero instala el sistema siguiendo el manual | Edisson Morocho |
| **RNF-19** | Trazabilidad | Cada salida de la IA guarda modelo, versión del prompt y del contenido | Revisión de registros de 10 entrevistas | Edisson Morocho |
| **RNF-20** | Idioma | Interfaz y voz en español; vocabulario de Ecuador | Revisión por INCLULAB | Ambos |

---

## 7. Plan de Desarrollo por Etapas

El desarrollo se organiza en sprints de dos semanas y seis etapas principales (más una etapa de arranque), con hitos verificables al cierre de cada una.

### Etapa 0 — Arranque (Semana 0)
- **Actividades:**
  - Repositorio privado, Docker Compose con API, web, PostgreSQL y Caddy; CI en GitHub Actions.
  - Reunión con INCLULAB: flujo real de evaluación, primeras dimensiones y ejemplos de ficha, preguntas y escenarios.
  - Prueba de 3 LLM abiertos en español con 20 preguntas de ejemplo; elección del modelo.
  - Creación de casos ficticios iniciales (cubriendo discapacidad física, intelectual, auditiva, visual y psicosocial).

### Etapa 1 — Núcleo: casos, ficha y entrevista
- **Alcance:** M1, M2 y entrevista v1 (RF-12 a RF-17) en texto y voz; consola básica de contenido (RF-42).
- **Hito 1:** Un especialista registra un caso ficticio, llena la ficha funcional y una persona de prueba completa una entrevista simulada.

### Etapa 2 — Estaciones, perfil y compatibilidad
- **Alcance:** Agente del Jetson y dos escenarios piloto (M4); perfil funcional-laboral (M5); puestos y ajustes razonables (M6); motor de compatibilidad explicable (M7).
- **Hito 2:** Flujo completo con datos ficticios, desde la ficha hasta el ranking de puestos con explicación.

### Etapa 3 — Listo para pilotaje
- **Alcance:** Informes en PDF y web (M8), bitácora de auditoría (RF-41), seguridad y respaldos (RNF-07, RNF-16), revisión WCAG 2.2 AA completa, prueba de usabilidad con 5 personas con discapacidad (RNF-05) y documentación para el CEISH.
- **Hito 3:** Versión piloto instalada en el servidor del laboratorio de INCLULAB.

### Etapa 4 — Pilotaje acompañado
- **Alcance:** INCLULAB conduce evaluaciones reales (previa aprobación del CEISH); Edisson Morocho y Cristian dan soporte en sitio, corrigen errores en menos de 48 horas y miden los RNF.
- **Hito 4:** Pilotaje terminado y datos de uso y rendimiento recogidos.

### Etapa 5 — Mejora con evidencia
- **Alcance:** Ajustes de interfaz, preguntas y pesos con lo aprendido en el pilotaje; ajuste de modelos solo con datos anonimizados con consentimiento explícito (comparando contra conjunto de prueba fijo y prueba de equidad RNF-09); informe de equidad (RNF-10).
- **Hito 5:** Versión 1.0 estabilizada.

### Etapa 6 — Cierre y transferencia
- **Alcance:** Manuales de usuario y de operación, documentación técnica, paquete para el registro de derecho de autor del software, capacitación al personal de INCLULAB.
- **Hito 6:** Entrega final del producto.

---

## 8. Priorización y Orden de Recorte (si falta tiempo)

Primero se construye todo lo marcado como **Debe**. Si una etapa se atrasa, se recortan funcionalidades estrictamente en este orden:
1. `RF-30` (Importar demandas de O*NET)
2. `RF-18` (Avatar animado del entrevistador)
3. `RF-44` (Exportación de datos en CSV)
4. `RF-39` (Estadísticas agregadas)
5. `RF-23` (Vista en vivo de la estación)
6. `RF-38` (Versión del informe en lectura fácil)

**Nunca se recortan:** accesibilidad, privacidad ni la aprobación del especialista.

---

## 9. Definición de Terminado (DoD)

Una tarea o requerimiento está terminado cuando:
- [ ] Cumple su criterio de aceptación con datos ficticios.
- [ ] Tiene pruebas automáticas y la CI pasa en verde.
- [ ] Se usa con teclado y lector de pantalla (si tiene interfaz).
- [ ] Ningún dato personal sale del laboratorio.
- [ ] El otro integrante del equipo (Edisson Morocho o Cristian) revisó el código en el Pull Request.
- [ ] La documentación necesaria (OpenAPI, ADR en `docs/`, etc.) está actualizada.
