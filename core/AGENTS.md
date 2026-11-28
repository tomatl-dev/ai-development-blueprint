# AGENTS.md: {{PROJECT}}

Contexto para cualquier asistente de IA (Claude Code, Codex, Cursor, Copilot…) y para personas nuevas. Es la **fuente única** de reglas de trabajo. Si algo aquí contradice a la memoria de un agente o a otro archivo de instrucciones, gana este archivo.

> Mantenlo corto (menos de ~150 líneas). Lo que es referencia larga va en `docs/` y aquí solo se enlaza.

## Qué es

{{DESCRIPTION}}

- Stack: <!-- lenguaje y versión, framework, base de datos, herramienta de tests -->
- Idioma del producto, de la documentación y de las respuestas al usuario: <!-- p. ej. español de México -->

## Dónde está cada cosa

| Necesito | Archivo |
|---|---|
| Qué se construye y para quién | `docs/prd.md` |
| Cómo está armado | `docs/architecture.md` |
| Qué hace cada módulo | `docs/modules.md` |
| Por qué se decidió algo | `docs/adr/` |
| Integraciones externas | `docs/integrations/` |
| Contrato de la API | `docs/contract/` <!-- if:api --> |
| Operar, desplegar, lecciones | `docs/operations/runbook.md` («No repetir») |
| Qué cambió | `CHANGELOG.md` |
| Qué se va a construir y cómo se acepta | `docs/specs/` |
| Dónde se quedó la última sesión | `docs/sessions/` (la entrada más reciente) |
| Ideas y deuda técnica | `docs/backlog.md` |
| Términos del negocio | `docs/glossary.md` |
| Flujo, clases de cambio (S/M/L), DoR y DoD | `CONTRIBUTING.md` |

## Cómo se trabaja una sesión

1. **Al empezar:** lee la entrada más reciente de `docs/sessions/`.
2. **Clasifica el cambio** (S, M o L) y cumple su preparación y su cierre: están en `CONTRIBUTING.md`. Si dudas, elige la mayor.
   - **L** (migración, contrato, dinero, permisos, datos personales, integración, varios repos o más de un día): primero una spec en `docs/specs/` y **no se programa hasta que el usuario la aprueba**.
   - En **M** y **L**, los criterios de aceptación se vuelven tests, escritos y vistos en rojo antes del código.
3. **Decisión difícil de revertir:** ADR en `docs/adr/`.
4. **Al cerrar** («cierra la sesión», «genera el handoff»): entrada en `docs/sessions/` con estado verificado y lo que sigue.

## Comandos

```bash
# <!-- un comando por línea, el que de verdad se usa, con un comentario -->
# tests:
# lint:
# correr local:
# migraciones:
# regenerar el contrato de la API: <!-- if:api -->
```

## Reglas de código

- <!-- dónde va la lógica de negocio y qué hacen las capas -->
- <!-- validación de entrada -->
- <!-- reglas de seguridad propias: multi-cliente, permisos, datos personales -->
- Toda ruta nueva o cambiada actualiza el contrato (`docs/contract/`). Un cambio que rompe a los clientes se marca `[breaking-contract: <motivo>]` y se avisa al usuario. <!-- if:api -->

## Reglas de producto (decisiones vigentes)

- <!-- las que un agente podría contradecir sin querer; cada una con su ADR -->

## Git y despliegue

- **Gates:** un agente no agrega marcas de omisión (`[skip-changelog: <motivo>]`, `[breaking-contract: <motivo>]`) ni toca `.gitleaksignore` sin la aprobación explícita del usuario. Las propone con su motivo, y quedan en «Gates omitidos» del PR.
- Ramas: <!-- p. ej. develop para trabajar, main = producción -->
- Commits con [Conventional Commits](https://www.conventionalcommits.org/es/); el cuerpo explica el **por qué**.
- El agente **no** mergea a la rama de producción, no despliega y no corre nada contra producción salvo que el usuario lo pida en ese momento.
- Nunca leas, muestres ni commitees secretos (`.env` y similares). Agrega archivos por nombre.

## Definición de terminado

La de cada clase está en `CONTRIBUTING.md` (única fuente). Lo mínimo, en cualquier clase: gates en APROBADO (o OMITIDO con motivo aprobado), entrada en `CHANGELOG.md` si cambia código, y nada se reporta como aprobado sin haberlo corrido. Si cambia una regla o un comando de este archivo, se actualiza aquí.
