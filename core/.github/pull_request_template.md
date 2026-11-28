## Qué cambia y por qué

<!-- Una o dos frases. Enlaza el ADR si hay una decisión de por medio. -->

**Clase:** <!-- S, M o L (ver CONTRIBUTING); si dudas, la mayor -->
**Spec:** <!-- docs/specs/NNNN-….md en L; «no aplica» en S y M -->
**Test en rojo:** <!-- en M y L: commit o salida donde las pruebas nuevas fallaron antes del código; «no aplica» en S -->

## Cómo se probó

<!-- Tests nuevos, pasos manuales, capturas. -->

## Estado verificado

| Componente | Estado | Evidencia |
|---|---|---|
| Tests | | |
| Producción | | |

## Gates omitidos

<!-- Si un commit lleva [skip-changelog: <motivo>] o [breaking-contract: <motivo>], o si se agregó una huella a .gitleaksignore, anótalo aquí con su motivo para que lo revise una persona. Si no, deja «Ninguno». -->

| Gate | Commit | Motivo |
|---|---|---|
| | | |

## Definición de terminado

- [ ] Cada criterio de aceptación de la spec tiene su test
- [ ] Tests nuevos o ajustados; la suite pasa
- [ ] Migración compatible (si cambia el esquema)
- [ ] Contrato de la API regenerado (si cambia la API) <!-- if:api -->
- [ ] CHANGELOG en **[Sin publicar]**
- [ ] Docs al día
