# Documentación de {{PROJECT}}

Seguimos **docs-as-code**: la documentación vive en el repo, cambia en el mismo PR que el código y se revisa igual. La estructura sigue **[Diátaxis](https://diataxis.fr/)**: cada documento responde a una necesidad distinta.

| Necesito… | Tipo | Documento |
|---|---|---|
| Saber qué se construye, para quién y cómo se mide | Producto | [prd.md](prd.md) |
| Entender cómo está armado y por qué | Explicación | [architecture.md](architecture.md), [adr/](adr/README.md) |
| Consultar qué hace un módulo | Referencia | [modules.md](modules.md), [integrations/](integrations/) |
| Saber qué rutas ofrece la API y qué las rompe | Referencia | [contract/](contract/README.md) <!-- if:api --> |
| Hacer una tarea concreta | Guía práctica | [operations/runbook.md](operations/runbook.md) |
| Saber qué significa un término | Referencia | [glossary.md](glossary.md) |
| Arrancar el proyecto | Tutorial | el README del repositorio |
| Proponer una función grande | Proceso | [specs/](specs/README.md) |
| Retomar la última sesión | Historial | [sessions/](sessions/README.md) |
| Saber qué cambió | Historial | [CHANGELOG.md](../CHANGELOG.md) |
| Contribuir | Proceso | [CONTRIBUTING.md](../CONTRIBUTING.md) |
| Ideas y deuda técnica | Backlog | [backlog.md](backlog.md) |

## Regla de oro

Un cambio no está terminado hasta que su documentación también lo está.
