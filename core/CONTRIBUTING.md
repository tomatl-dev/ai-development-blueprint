# Cómo contribuir a {{PROJECT}}

## Flujo de trabajo

1. **Clasifica el cambio** (S, M o L, abajo) y cumple su preparación antes de empezar. Un cambio L empieza con una spec en [docs/specs/](docs/specs/README.md) y se programa cuando está **Aprobada**.
2. Trabaja en la rama de integración (<!-- p. ej. `develop` -->). Lo grande o experimental va en `feature/<nombre>`, lo urgente en `fix/<nombre>`.
3. Commits pequeños con [Conventional Commits](https://www.conventionalcommits.org/es/) (`feat:`, `fix:`, `refactor:`, `docs:`, `test:`, `ci:`, `chore:`). El cuerpo explica el **por qué**. `BREAKING CHANGE:` si algo deja de ser compatible.
4. Entra por *pull request* con el CI en verde. La rama de producción solo recibe merges de la de integración.
5. Cada sesión de trabajo termina con su entrada en [docs/sessions/](docs/sessions/README.md).

## Clases de cambio: Definition of Ready y Definition of Done

La clase depende del tamaño y del **riesgo**. Si un cambio pequeño toca seguridad, secretos, dinero, permisos, datos personales, el contrato o una migración, es **L**. Si dudas, elige la mayor. No se empieza sin la preparación (DoR) ni se da por terminado sin el cierre (DoD).

| Clase | Ejemplos | Definition of Ready | Definition of Done |
|---|---|---|---|
| **S: menor** | Texto, estilo o corrección local sin cambio observable | Qué y por qué, en una frase | Gates en APROBADO; CHANGELOG si cambia código (o `[skip-changelog: <motivo>]` aprobado) |
| **M: normal** | Comportamiento nuevo o cambiado, acotado a un módulo | Lo de S + **criterios de aceptación** en la tarea o el PR | Lo de S + un test por criterio, visto en rojo antes del código (campo «Test en rojo» del PR) y docs al día |
| **L: grande o de riesgo** | Los casos de [docs/specs/](docs/specs/README.md), o cualquier tamaño con riesgo | Lo de M + **spec Aprobada** (criterios, contrato, plan y tareas, pruebas) y ADR si hay una decisión difícil de revertir | Lo de M + **Estado verificado** con evidencia, spec **Hecha** y entrada en [docs/sessions/](docs/sessions/README.md) |

### PRs encadenados

Un cambio L se entrega en varios PRs pequeños, uno por tarea de la spec, cuando revisarlo de una vez sería difícil:

- cada PR parte del anterior (no de la rama de integración) y lo dice en su descripción: «Depende de #N»;
- se revisan y mergean **en orden**. Al mergear uno, el siguiente se rebasa sobre la rama de integración antes de mergearse;
- cada PR deja el CI en verde por sí solo. Si un PR intermedio necesita las pruebas en rojo de la tarea 1, se marca como borrador hasta que el siguiente las ponga en verde;
- la spec enlaza todos los PRs y pasa a **Hecha** con el último.

## Integración continua

El CI corre en cada PR y en cada push a las ramas principales:

- **gates comunes** (`.github/workflows/quality-gates.yml`, scripts en `.blueprint/tools/`):
  - secretos con Gitleaks: `check-secrets.sh` (en local, `get-gitleaks.sh` primero). Un falso positivo va a `.gitleaksignore`, con revisión humana;
  - el código cambiado trae entrada en el CHANGELOG: `check-changelog.sh`. Si no aplica, `[skip-changelog: <motivo>]` en el commit;
  - el contrato de la API no rompe a los clientes: `check-contract.sh`. Si es a propósito, `[breaking-contract: <motivo>]`; ver [docs/contract/](docs/contract/README.md). <!-- if:api -->
- del stack: lint, tests, auditoría de dependencias y, con API, el contrato al día.

Cada gate termina en APROBADO, NO APLICA, OMITIDO, FALLÓ o NO EJECUTADO. Un gate que no pudo correr hace fallar el CI. Una omisión exige motivo y se anota en «Gates omitidos» del PR.

**Secretos:** nunca en el repo, ni en la URL del remoto de git (`git remote -v` no debe mostrar tokens), ni en variables que terminan en el navegador (`VITE_`, `NEXT_PUBLIC_`, `REACT_APP_`…). Al adoptar esta metodología en un front, revisa el build (`dist/`) en busca de claves.

**Protege la rama de producción** en cuanto se pueda: PR obligatorio con CI en verde, sin *force push* y, con más de una persona, una aprobación de alguien que no sea el autor.

**Si no se puede proteger** (plan del proveedor, permisos o repo sin servidor de CI), la regla se cumple a mano y se deja escrita:

- nadie hace push directo a la rama de producción: solo merges desde la de integración, con el CI (o `./check.sh` y los gates de `.blueprint/tools/` en local) en verde **antes** del merge;
- el merge lo hace una persona; un agente no mergea ni despliega sin que se lo pidan en ese momento;
- cada merge a producción deja en el PR, o en la entrada de [docs/sessions/](docs/sessions/README.md), los estados de los gates y quién lo aprobó;
- si algo entró sin cumplirlo, se anota en [docs/operations/corrections.md](docs/operations/corrections.md).

## Definición de terminado: lista común

Además de lo que pide su clase, un cambio está terminado cuando:

- [ ] Tiene tests y la suite pasa.
- [ ] Si cambia el esquema de datos, tiene su migración compatible con los datos existentes.
- [ ] Si cambia la API, el contrato está regenerado. <!-- if:api -->
- [ ] El [CHANGELOG](CHANGELOG.md) lo menciona en **[Sin publicar]**.
- [ ] La documentación está al día:
  - módulo o regla nueva → [docs/modules.md](docs/modules.md);
  - integración o variable de entorno nueva → [docs/integrations/](docs/integrations/) y el `.env.example`;
  - decisión difícil de revertir → [ADR](docs/adr/README.md);
  - corrección hecha a mano en producción → [docs/operations/corrections.md](docs/operations/corrections.md);
  - comando o regla que cambia → [AGENTS.md](AGENTS.md).
- [ ] Si tiene interfaz, se probó en la pantalla (computadora y celular), no solo con los tests.

## Estado verificado (entregas grandes)

Al cerrar una entrega grande, deja en el PR una tabla con **evidencia**. «Listo» significa «probado donde importa», no «programado».

| Componente | Estado | Evidencia |
|---|---|---|
| Tests | ✅ / ⚠️ / ❌ | `NNN passed` |
| Migración | | versión aplicada |
| Interfaz | | capturas en computadora y celular |
| Producción | | la ruta nueva responde; prueba de punta a punta |

Lo que quede en ⚠️ o ❌ se anota como pendiente. Si algo salió mal, su lección va en [«No repetir»](docs/operations/runbook.md#no-repetir-lecciones).

## Al publicar

En el CHANGELOG, renombra **[Sin publicar]** a la versión que se publica, con el esquema que el proyecto anotó en su cabecera, y abre un **[Sin publicar]** vacío.
