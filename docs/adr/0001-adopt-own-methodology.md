# 0001. Adoptar una metodología propia en lugar de OpenSpec, Spec Kit o BMAD

- **Estado:** Aceptada
- **Fecha:** 2026-11-27

## Contexto

La auditoría de origen evaluó una metodología que una persona usó durante dos días con un asistente de IA:

- **Lo que funciona** vive en el repo y el CI lo hace cumplir: `AGENTS.md`, CHANGELOG, contrato de la API, dependencias y ADR. Hay evidencia: 215 tests y gates en verde.
- **Lo que todavía no funciona** depende del hábito: specs (0 aprobadas), TDD (no verificable), PRD (no existe) y tareas (0 issues).
- **Restricciones:** de una a cinco personas, varios proveedores de IA (Claude Code, Codex, Cursor y Copilot), varios stacks y proyectos de clientes distintos que no deben mezclar contexto.

Un framework externo no resuelve el hábito. Para un equipo pequeño agrega estructura que hay que mantener.

## Opciones consideradas

1. **BMAD** (roles de agente; PRD → arquitectura → historias). Cubre el PRD y las tareas, pero su ceremonia es para equipos grandes y aumenta el riesgo de abandono.
2. **Spec Kit** (`constitution.md`, `/specify` → `/plan` → `/tasks`). Su plan y sus tareas son explícitos, pero los comandos dependen del agente y la estructura duplica `docs/specs/` y `AGENTS.md`.
3. **OpenSpec** (propuestas con *deltas* sobre specs vivas). Encaja con un contrato versionado, pero agrega otra herramienta y otra estructura.
4. **Propia y ligera**, con ideas puntuales de las tres. Ya está en uso parcial, no depende del proveedor y el CI hace cumplir lo automatizable.

## Decisión

Opción 4. Ninguno de los tres frameworks se adopta como dependencia.

### Ciclo

| # | Paso | Práctica | Artefacto |
|---|---|---|---|
| 1 | **Contexto** | Context Engineering | `AGENTS.md` (< 150 líneas, fuente única) y la última entrada de `docs/sessions/` |
| 2 | **Definir el producto** | PRD | `docs/prd.md`, vivo, uno por producto |
| 3 | **Definir la función** | SDD | Spec con criterios de aceptación, contrato, **plan y tareas** |
| 4 | **Decidir** | ADR (Nygard) | `docs/adr/NNNN-*.md` |
| 5 | **Probar primero** | TDD | Criterios → tests en rojo → código, con evidencia del rojo |
| 6 | **Verificar** | Quality gates | CI con estados honestos; «Estado verificado» con evidencia |
| 7 | **Cerrar** | Handoff | Entrada en `docs/sessions/`; lecciones en el runbook |

### Clases de cambio, Definition of Ready y Definition of Done

La clase depende del tamaño y del **riesgo**. Si un cambio pequeño toca seguridad, secretos, dinero, permisos, datos personales, el contrato o una migración, pasa a **L**.

| Clase | Ejemplos | Definition of Ready (antes de empezar) | Definition of Done (para darlo por terminado) |
|---|---|---|---|
| **S: menor** | Texto, estilo o corrección local sin cambio de comportamiento observable | Qué y por qué, en una frase | Gates obligatorios en APROBADO; CHANGELOG si cambia código (o `[skip-changelog: motivo]`) |
| **M: normal** | Comportamiento nuevo o cambiado, acotado a un módulo | Lo de S + **criterios de aceptación** escritos en la tarea o el PR | Lo de S + un test por criterio; test en rojo antes del código en las correcciones y en lo nuevo; docs al día |
| **L: grande o de riesgo** | Disparadores de la spec, o de cualquier tamaño con riesgo | Lo de M + **spec Aprobada** (criterios, contrato, plan y tareas, plan de pruebas) y ADR si hay una decisión difícil de revertir | Lo de M + evidencia del rojo de cada criterio, **Estado verificado**, spec **Hecha** y entrada de handoff |

Una tarea no se empieza si no cumple su DoR y no se da por terminada si no cumple su DoD. Cuando hay dudas sobre la clase, se elige la mayor.

### Reglas transversales

- **El repo gana a la memoria.** Si la memoria de un asistente contradice a `AGENTS.md`, se corrige la memoria.
- **Estados honestos:** APROBADO, FALLÓ, NO EJECUTADO, OMITIDO (con motivo). Lo no ejecutado no se reporta como aprobado.
- **Las omisiones son humanas:** un agente propone la omisión y el usuario la aprueba.
- **Lo que se toma de fuera:** de BMAD, la plantilla de PRD; de Spec Kit, el plan y las tareas dentro de la spec; de OpenSpec, nada por ahora (el formato *delta* se evalúa en v0.3.0).
- **Poda:** una regla que no se usa se quita.
- **El blueprint se aplica la metodología a sí mismo** desde su primera tarea.

## Consecuencias

- Funciona con cualquier IA que lea texto y con cualquier stack. No hay una herramienta de metodología que instalar.
- El PRD, la DoR y la evidencia de TDD, que faltaban, pasan a ser revisables, aunque no se puedan automatizar del todo.
- **Vigilar** que las specs, el TDD y el handoff se usen de verdad. Mientras no tengan uso real, se marcan como *sin validar* y bloquean la v1.0.0.
- No hay roles de agente ni tablero. Si un equipo los necesita, se reevalúa en un ADR que reemplace a este.
