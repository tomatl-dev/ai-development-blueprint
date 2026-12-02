# PRD: AI Development Blueprint

- **Estado:** Aprobado (2026-11-27), con los ajustes de la revisión incorporados
- **Fecha:** 2026-11-27
- **Versión objetivo:** v0.1.0
- **Origen:** auditoría de metodología (privada, fuera de git, en `docs/research/`)

## 1. Problema

Quien desarrolla con asistentes de IA trabaja en sesiones que no se recuerdan entre sí. Sin reglas en el repo, el contexto vive en la memoria de una persona o de un asistente. «Listo» significa cosas distintas en cada sesión. Los errores, como un contrato roto o un secreto en el build, se descubren en producción.

La auditoría mostró un patrón: **funciona lo que vive en el repo y el CI hace cumplir** (CHANGELOG, contrato, dependencias). **Lo que depende del hábito todavía no funciona** (specs, TDD, PRD, tareas). Las piezas que funcionan existen, pero están en un borrador local con referencias privadas, sin estructura modular y sin forma de componerlas por proveedor de IA o por stack.

## 2. Usuarios

| Persona | Necesita | Hoy |
|---|---|---|
| **Desarrollador individual con IA**, con varios proyectos o clientes (usuario principal) | Arrancar o adoptar un proyecto con reglas, guardas y handoff en minutos, sin mezclar contexto entre clientes | Copia piezas a mano; el contexto global del asistente mezcla clientes |
| **Equipo pequeño** (2-5 personas) con distintos asistentes | Una sola fuente de reglas para Claude Code, Codex, Cursor y Copilot | Cada herramienta tiene su archivo y estos divergen |
| **Asistente de IA** (consume el contexto) | Saber qué leer primero, qué no hacer y cuándo algo está listo o terminado | Depende de la memoria del proveedor |

## 3. Objetivos

1. **Instalar** la metodología en un proyecto nuevo o existente con un comando, sin sobrescribir nada.
2. **Independencia del stack y del proveedor de IA.** El núcleo no supone lenguaje, framework, CI, asistente ni esquema de versiones.
3. **Hacer cumplir con automatización** lo que se pueda (quality gates) y documentar lo demás. Un control obligatorio que no se pudo ejecutar **nunca** se reporta como aprobado.
4. **Handoff sin memoria:** cualquier persona o IA retoma el trabajo leyendo `AGENTS.md` y la última entrada de la bitácora.
5. **Separar lo privado de lo distribuible.** El blueprint no lleva nombres, rutas, correos ni datos de proyectos reales.

## 4. Fuera de alcance

- No usa OpenSpec, Spec Kit ni BMAD como dependencias. Toma ideas puntuales ([ADR 0001](adr/0001-adopt-own-methodology.md)).
- No es una CLI, un paquete ni un servicio: son archivos, un instalador en bash y herramientas sin dependencias.
- No gestiona tareas ni tablero; solo traza spec → PR → CHANGELOG.
- No actualiza proyectos ya instalados en v0.1.0.
- No despliega ni publica por su cuenta. El repo es público en GitHub desde el 2026-12-01, por decisión del usuario.
- No impone un esquema de versiones a los proyectos destino.

## 5. Requisitos

### Funcionales

| # | Requisito | Prioridad | Versión | Tarea |
|---|---|---|---|---|
| F1 | El instalador copia el **core** a un proyecto nuevo o existente y **nunca sobrescribe** un archivo existente. Tampoco modifica un archivo existente sin una opción explícita | Debe | 0.1.0 | T3 |
| F2 | El instalador ofrece `--help`, `--dry-run` (no escribe nada en el destino) y valida los argumentos con mensajes claros y códigos de salida documentados | Debe | 0.1.0 | T3 |
| F3 | **Conflictos:** distingue archivos *creados*, *omitidos* (ya existían idénticos) y *pendientes de revisión* (ya existían con contenido distinto). Lo resume al final | Debe | 0.1.0 | T3 |
| F4 | **Configuraciones existentes:** detecta y reporta, sin corregir, un `CLAUDE.md` que no importa `AGENTS.md`, un `.gitignore` sin `.env`, un CI que ya revisa el CHANGELOG, un remoto con credenciales (sin mostrar la URL) y un `.blueprint/version` previo | Debe | 0.1.0 | T3 |
| F5 | Se eligen adaptadores: `claude` y `copilot`. `cursor` y `codex` se aceptan y no copian nada, porque leen `AGENTS.md` directamente (Cursor desde T5) | Debe | 0.1.0 | T3 |
| F6 | Se elige un **stack** opcional; sus ejemplos quedan aparte para revisarlos a mano | Debe | 0.1.0 | T3 |
| F7 | Con `--no-api`, el proyecto queda sin contrato ni reglas de API | Debe | 0.1.0 | T3 |
| F8 | El proyecto registra la versión del blueprint y las opciones usadas en `.blueprint/version` | Debe | 0.1.0 | T3 |
| F9 | **Quality gates** comunes, independientes del stack: CHANGELOG, contrato (si hay API) y **secretos con Gitleaks**. Distingue gates obligatorios y opcionales | Debe | 0.1.0 | T4 |
| F10 | Las omisiones de gates exigen un **motivo escrito**, se reportan como *omitido* (no como aprobado) y requieren revisión humana | Debe | 0.1.0 | T4 |
| F11 | Plantillas de PRD, spec (con plan y tareas), ADR y sesión. **Definition of Ready** y **Definition of Done** proporcionales al tamaño y riesgo del cambio | Debe | 0.1.0 | T5 |
| F12 | Compatibilidad documentada por proveedor: Claude Code, Codex, Cursor y Copilot, con su nivel de soporte y de validación | Debe | 0.1.0 | T2, T5 |
| F13 | Hooks de agente por proyecto (por ejemplo, bloquear la lectura de `.env`) | Debería | 0.2.0 | — |
| F14 | Lista de madurez con escala 0-5 para autoauditar un proyecto | Debería | 0.2.0 | — |
| F15 | Métricas: % de PRs con spec, CI en verde a la primera y tiempo PR → producción | Podría | 0.3.0 | — |
| F16 | Reaplicar sobre un proyecto instalado y listar las diferencias | Podría | 0.3.0 | — |

### No funcionales

| # | Requisito | Se verifica en |
|---|---|---|
| N1 | **Dependencias mínimas:** bash, git y Python 3.10+ con la biblioteca estándar. Gitleaks es la única herramienta externa obligatoria, en CI, con versión fija y checksum verificado | T4 |
| N2 | **Idempotente:** una segunda instalación crea 0 archivos y modifica 0 | T3 (pruebas) |
| N3 | **Rutas con espacios** en el destino y en el blueprint funcionan | T3 (pruebas) |
| N4 | **Sin datos sensibles en salidas:** los logs, mensajes de error y documentación no muestran secretos, credenciales, correos privados ni información de otros proyectos. Gitleaks corre con `--redact` | T3, T4 (pruebas) |
| N5 | **Ligero:** el `AGENTS.md` instalado mide menos de 150 líneas; cada componente justifica su existencia | T5 |
| N6 | **Honesto:** cada componente y cada proveedor declara su nivel de validación | T2, T5 |
| N7 | **Versionado:** el blueprint usa SemVer. Los proyectos destino conservan su esquema (SemVer, CalVer u otro) | T5 |
| N8 | **El propio repo aplica la metodología** desde la primera tarea: `AGENTS.md`, `CHANGELOG.md`, pruebas (`./check.sh`), SDD/TDD y handoff | T1 en adelante |

## 6. Métricas de éxito (v0.1.0)

| Métrica | Meta | Cómo se mide |
|---|---|---|
| Archivos sobrescritos al instalar en un proyecto existente | 0 | Pruebas de T3 (checksums antes y después) |
| Segunda instalación | 0 creados, 0 modificados | Pruebas de T3 |
| `./check.sh` | Sin FALLÓ ni obligatorios NO EJECUTADOS | Salida pegada en la bitácora |
| Referencias privadas en lo distribuible | 0 | Revisión de términos privados (T6) |
| Handoff real entre sesiones | Al menos 1 | Una sesión nueva arranca desde `docs/sessions/` y su entrada registra qué faltó |
| Tareas grandes con spec aprobada antes de programar | 100 % (T3, T4) | `docs/specs/` del repo |
| Comportamiento nuevo con test en rojo antes del código | 100 % (T3, T4) | Evidencia en la bitácora |

El criterio de **v1.0.0** es la metodología validada en al menos dos proyectos activos ([ROADMAP](ROADMAP.md)).

## 7. Riesgos

| Riesgo | Mitigación |
|---|---|
| Se publica con piezas sin validar | Nivel de validación por componente; v1.0 condicionada al uso real |
| Fuga de datos privados (README, autor de los commits) | Capas privado/distribuible; el historial no se publica sin revisión y saneamiento |
| Sobreingeniería | Cinco módulos; ninguno nuevo sin caso real ni ADR |
| Un gate que no corre se toma como aprobado | Regla N4/F10 y estados explícitos: APROBADO, FALLÓ, NO EJECUTADO y OMITIDO |
| Acoplamiento a GitHub Actions | Las herramientas son scripts independientes del CI; el workflow es solo la conexión |

## 8. Decisiones (resueltas el 2026-11-27)

| Tema | Decisión |
|---|---|
| Idioma | Archivos y carpetas en inglés; documentación en español por ahora |
| Versionado | SemVer para el blueprint; no se impone esquema a los proyectos destino |
| Licencia | MIT, incluida en `LICENSE` |
| Secretos | Gitleaks desde v0.1.0 |
| Repositorio | Público en GitHub desde el 2026-12-01 (antes: privado y local) |
| Historial | El remoto arranca con un solo commit (v0.1.0); el historial local previo no se subió. Antes de hacerlo público se revisó: 0 referencias privadas y Gitleaks APROBADO |
| Frameworks externos | OpenSpec, Spec Kit y BMAD no se adoptan como dependencias |
