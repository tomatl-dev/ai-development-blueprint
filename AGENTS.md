# AGENTS.md: AI Development Blueprint

Contexto para cualquier asistente de IA (Claude Code, Codex, Cursor, Copilot…) y para personas. Es la **fuente única** de reglas de trabajo de este repo. Si algo aquí contradice a la memoria de un agente o a otro archivo de instrucciones, gana este archivo.

## Qué es

Un framework de desarrollo asistido por IA, reutilizable e independiente del stack y del proveedor. Se instala en otros proyectos sin sobrescribir nada. Este repo **se aplica a sí mismo** la metodología que distribuye.

- Idioma: documentación y respuestas en español. Nombres de archivos y carpetas en inglés.
- Versionado: SemVer (`CHANGELOG.md`).
- Repo **público** en GitHub desde el 2026-12-01. Push, tags y releases, solo cuando el usuario lo pida.
- Licencia: MIT (`LICENSE`).

## Dónde está cada cosa

| Necesito | Archivo |
|---|---|
| Qué se construye y por qué | `docs/PRD.md` |
| Módulos, gates, compatibilidad, privacidad | `docs/ARCHITECTURE.md` |
| Tareas de la versión actual y sus criterios | `docs/IMPLEMENTATION_PLAN.md` |
| Versiones futuras | `docs/ROADMAP.md` |
| Decisiones | `docs/adr/` |
| Specs de tareas grandes (clase L) | `docs/specs/` |
| Dónde se quedó la última sesión | `docs/sessions/` (la entrada más reciente) |
| Qué cambió | `CHANGELOG.md` |

**Estructura (ARCHITECTURE §2):** `core/` (lo que recibe todo proyecto), `adapters/{claude,copilot}/` (solo apuntan a `AGENTS.md`; Cursor y Codex lo leen sin adaptador), `tools/` (scripts con tests), `quality-gates/` (catálogo y workflow común), `stacks/` (solo lo que depende del lenguaje) e `install.sh`. Respeta la regla de dependencias: `core` no depende de nada, los adaptadores solo apuntan a `AGENTS.md` y los stacks no repiten los gates comunes.

## Cómo se trabaja

1. **Al empezar:** lee la entrada más reciente de `docs/sessions/` y la tarea en curso del plan.
2. **Una tarea a la vez**, en este orden:
   1. criterios de aceptación;
   2. pruebas antes del código, registrando el rojo en lo nuevo;
   3. implementación;
   4. `./check.sh`;
   5. revisión del diff;
   6. evidencia;
   7. handoff.
3. **Pide aprobación** al usuario antes de cada commit y antes de pasar a la siguiente tarea.
4. **Al cerrar** («cierra la sesión», «genera el handoff»): entrada en `docs/sessions/` con estado verificado y lo que sigue.

### Clases de cambio (ADR 0001)

| Clase | Antes de empezar (DoR) | Para terminar (DoD) |
|---|---|---|
| **S**: texto, estilo, corrección local sin cambio observable | Qué y por qué | `./check.sh` en APROBADO; CHANGELOG si cambia código |
| **M**: comportamiento nuevo o cambiado, acotado | Lo de S + criterios de aceptación | Lo de S + un test por criterio, rojo registrado y docs al día |
| **L**: grande o de riesgo (seguridad, secretos, instalador, gates, varios módulos) | Lo de M + spec **Aprobada** en `docs/specs/` y ADR si aplica | Lo de M + **Estado verificado**, spec **Hecha** y handoff |

Si dudas entre dos clases, elige la mayor.

## Comandos

```bash
./check.sh                                         # todas las validaciones; 0 solo si todos los obligatorios pasan
CHECK_STRICT=1 ./check.sh                          # como en CI: shellcheck y actionlint también obligatorios
tools/get-gitleaks.sh                              # una vez: Gitleaks fijado en .blueprint/bin/ (lo exige el control de secretos)
python3 tools/check-private-terms.py               # términos privados (lista en ~/.config/blueprint/private-terms.txt)
python3 -m unittest discover -s tools/tests        # tests de las herramientas
python3 -m unittest discover -s tests              # tests del propio repo (check.sh)
```

## Estados honestos

- Cada control termina en **APROBADO**, **FALLÓ**, **NO EJECUTADO** u **OMITIDO** (con motivo). Solo APROBADO cuenta como aprobado.
- Nunca reportes como aprobado algo que no corriste. Si no corriste los tests, dilo.
- **No agregues** marcas de omisión de gates (`[skip-changelog: <motivo>]`, `[breaking-contract: <motivo>]`) ni entradas en `.gitleaksignore` sin la aprobación explícita del usuario. Proponlas con su motivo.

## Restricciones

- No hagas commits, push, merges, tags, remotos ni despliegues sin que el usuario lo pida en ese momento. **No reescribas el historial.**
- No modifiques otros repositorios ni proyectos.
- No instales dependencias globales. Lo que haga falta se pide primero.
- Solo lo que está en el MVP (`docs/IMPLEMENTATION_PLAN.md`). Lo demás va al ROADMAP.

## Privacidad

- `docs/research/` es **privado** y está fuera de git. No copies su contenido a otros archivos. Cítalo como «la auditoría de origen».
- Lo distribuible no lleva nombres de proyectos o clientes reales, rutas personales, correos ni datos de otros proyectos.
- En logs, mensajes de error, tests y documentación no muestres secretos, credenciales, URLs con tokens ni correos. Los tests usan la identidad `Test <test@example.invalid>`.
- Nunca leas, muestres ni commitees `.env` o similares. Agrega los archivos por nombre.

## Git

- `develop` es la rama de integración; cada tarea va en `feature/<tarea>` y se mergea a `develop` con `--no-ff`. Antes de mergear, revisa que la base sea `develop`.
- Commits con [Conventional Commits](https://www.conventionalcommits.org/es/) en español; el cuerpo explica el **por qué**.
- Entrada en `CHANGELOG.md` bajo **[Sin publicar]** en el mismo commit que el cambio.
