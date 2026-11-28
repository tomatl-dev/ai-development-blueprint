# 2026-11-27 · T4: quality gates comunes y Gitleaks

- **Repo:** ai-development-blueprint (local, sin remoto)
- **Rama:** `feature/t4-quality-gates`, desde `develop` (`7c29b2a`, el merge de T3). **Mergeada a `develop` con `--no-ff` (`5515834`)** con la autorización del usuario; la rama se conserva. Sin push. `main` sin cambios (`c0d0644`).
- **Commits de T4:**
  - `c775932` docs: spec en borrador;
  - `765b6e3` docs: spec aprobada (P1 A, P2, P3, P4 A);
  - `53c11f5` test: pruebas en rojo (4.1);
  - `fde1f9a` feat: estados honestos y marcas con motivo (4.2);
  - `1044077` feat: gate de secretos con Gitleaks fijado (4.3);
  - `c1d1615` feat: workflow común y migración de los stacks (4.4);
  - el commit de este handoff (4.5): documentación y la corrección de `contract_diff.py`.
- **Docs:** [spec 0002](../specs/0002-quality-gates.md) (Hecha; ajustes en §13), [quality-gates/README.md](../../quality-gates/README.md), [ARCHITECTURE §5](../ARCHITECTURE.md#5-quality-gates), [handoff de T3](2026-11-27-t3-installer.md)

## Qué se hizo

1. **Spec 0002:** se escribió y el usuario la aprobó con sus decisiones:
   - **P1, opción A:** Gitleaks fijado en `.blueprint/bin/`, descargado y verificado;
   - **P2:** marcas en inglés, sin aceptar las anteriores;
   - **P3:** rutas de código conservadoras sin stack;
   - **P4, opción A:** ShellCheck opcional, con una revisión única por Docker.
2. **4.1:** pruebas primero en `tools/tests/` y `tests/`. Reemplazan los casos `T4_`, que fijaban el verde falso.
3. **4.2:** `check-changelog.sh` y `check-contract.sh` con los estados y códigos de §3 y las marcas con motivo. La lógica común quedó en `tools/gate-lib.sh`.
4. **4.3:**
   - `gitleaks.env` (8.30.1), `get-gitleaks.sh` y `check-secrets.sh`;
   - controles de secretos (obligatorio) y de actionlint (opcional) en `check.sh`;
   - la revisión de ShellCheck.
5. **4.4:**
   - `quality-gates/` (README y workflow) y su instalación, con API y sin ella;
   - el `code-paths` de cada stack;
   - CI de los stacks sin los jobs comunes, lo que cierra D1 de T3.
6. **4.5:**
   - plantilla de PR con «Gates omitidos»;
   - la regla de agentes en `AGENTS.md`;
   - CONTRIBUTING, contrato, ARCHITECTURE, README y ROADMAP;
   - la corrección de `contract_diff.py`.

## Registro de pruebas por etapa

| Etapa | `tools/tests` | `tests` | Notas |
|---|---|---|---|
| 4.1, primera corrida | 33 RED, 8 GREEN, 2 OMITIDO, **11 ERROR** | 28 RED, 69 GREEN, **12 ERROR** | Los 23 ERROR eran **defectos de las pruebas**: lecturas o copias sin guarda, y un `PATH` reducido sin `bash`. Se cambiaron por aserciones |
| 4.1, registrada (`53c11f5`) | 44 RED, 8 GREEN, 2 OMITIDO | 40 RED, 69 GREEN | Los 8 GREEN son casos previos de `contract_diff`. En `tests`, 68 son previos y 1 es de caracterización (la reinstalación todavía no instalaba el workflow propio). Los 2 OMITIDO: Gitleaks real no disponible |
| 4.2 (`fde1f9a`) | Changelog, contrato y `contract_diff` en verde | — | — |
| 4.3 (`1044077`) | 54 GREEN (con el Gitleaks real) | 22 RED | Los rojos eran de 4.4: faltaban `quality-gates/` y la instalación de `gate-lib.sh` |
| 4.4 (`c1d1615`) | 54 GREEN | 105 GREEN, 4 RED | Los 4 fallos son 3 casos de 4.5. Se corrigió una prueba de 4.1 que buscaba `secrets.` y coincidía con `check-secrets.sh` |
| 4.5, revisión | 53 GREEN, **1 RED** | — | Una prueba de `contract_diff` pasaba en falso con `unittest`: el `ResourceWarning` de un archivo sin cerrar nombraba el archivo. Se endureció la prueba (RED) y se corrigió `contract_diff.py` (GREEN) |
| Final | 54 GREEN, 0 OMITIDO | 109 GREEN | `./check.sh` APROBADO |

## Estado verificado

| Control | Estado | Evidencia |
|---|---|---|
| `./check.sh` | ✅ APROBADO | `tools/tests` 54, `tests` 109, sintaxis bash de 7 scripts y **secretos** sobre el historial del blueprint |
| CA1-CA13 | ✅ APROBADO | Pruebas de la spec 0002 §10, en verde |
| CA6 con el Gitleaks real | ✅ APROBADO | `RealGitleaks`: detecta un token `ghp_` generado en la prueba, no lo imprime ni muestra el correo, y con su huella en `.gitleaksignore` da APROBADO |
| Gitleaks fijado | ✅ APROBADO | 8.30.1, `gitleaks_8.30.1_linux_x64.tar.gz`, SHA-256 `551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb`. Coincide con `checksums.txt` y con el digest de la API de GitHub |
| Historial del blueprint | ✅ APROBADO | `tools/check-secrets.sh`: sin secretos. El riesgo R2 no apareció |
| ShellCheck (P4) | ✅ APROBADO (warning o mayor) | `koalaman/shellcheck:v0.10.0` (`sha256:2097951f02e735b613f4a34de20c40f937a6c8f18ecb170612c88c34517221fb`) sobre 7 scripts: se corrigieron 1 error (SC2148) y 1 warning (SC2209). Quedan 10 SC2015 de nivel info, intencionales |
| ShellCheck en `check.sh` | ❌ NO EJECUTADO | No está instalado. Es opcional |
| actionlint | ❌ NO EJECUTADO | No está instalado. Es opcional; el workflow se valida como texto (`test_quality_gates`) |
| Verificación manual | ✅ APROBADO | Instalación con `--stack python-fastapi` en un repo temporal: `get-gitleaks.sh` real desde `.blueprint/tools/`, `.blueprint/bin/` ignorado, secretos APROBADO, CHANGELOG OMITIDO con motivo, y sin API el workflow no tiene `contract` |
| Workflow en GitHub Actions | ❌ NO EJECUTADO | No hay remoto (spec R1) |
| Merge a `develop` | ✅ APROBADO | `5515834` (`--no-ff`). Antes del merge, árbol limpio y `./check.sh` APROBADO en `ed0105f`; después, `./check.sh` APROBADO sobre `develop` (54 + 109 tests, sintaxis, secretos) |
| Push | ❌ NO EJECUTADO | Sin remoto, por decisión del usuario |

## Incidencias

1. **Ubicación de `gitleaks.env`:** quedó en `tools/` y no en `quality-gates/`, por la regla de dependencias. Está registrado en la spec §13.
2. **Contrato sin archivo:** un proyecto con API que todavía no tiene `docs/contract/openapi.json` queda en NO EJECUTADO en el gate `contract`, y el CI falla. Es lo que pide la spec (CA5). Hay dos salidas: generar el contrato o instalar con `--no-api`.
3. **Primer push de una rama nueva:** sin commit base, CHANGELOG y contrato quedan en NO EJECUTADO (R3). Está documentado en `quality-gates/README.md`: abrir un PR.
4. **Falsos verdes detectados en las pruebas:** el de `contract_diff` (por un `ResourceWarning`) y el de `secrets.` en el workflow. Los dos se corrigieron. En T3 ya había pasado algo parecido, con una coincidencia en un código de salida.
5. **Commit incompleto en 4.3:** la corrección de `test_get_gitleaks.py` (ruta absoluta de `bash`) no entró en `1044077`; en ese commit la prueba «sin curl» da ERROR. Entra en el commit de 4.5. El historial no se reescribió. A partir de ahora se revisa `git status` antes de cada commit.
6. **Referencias privadas:** siguen en el `README.md` y en los README de los stacks. Quedan para **T6**.

## Lo que sigue

1. **T5: contenido del core,** clase M, autorizada por el usuario el 2026-11-27.
2. **Pendientes de T4 sin validar**, que no cuentan como aprobados hasta que se ejecuten:
   - el workflow en GitHub Actions (necesita un remoto);
   - actionlint (no está instalado);
   - Gitleaks en plataformas distintas de Linux x86-64;
   - las acciones fijadas por SHA (ROADMAP v0.2.0).

## Para no repetir

- Con `unittest`, los `ResourceWarning` y otros avisos van a stderr. Si una prueba busca un texto en stderr, puede encontrarlo en un aviso y pasar en falso. Filtra solo los mensajes propios.
- Un `PATH` reducido en una prueba también le quita `bash` a `subprocess`. Usa la ruta absoluta (`shutil.which("bash")`).
- Buscar un texto corto en un archivo («secrets.») encuentra coincidencias que no se buscaban. Busca la construcción exacta (`${{ secrets.`).
