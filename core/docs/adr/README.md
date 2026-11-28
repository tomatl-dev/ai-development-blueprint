# Registro de decisiones de arquitectura (ADR)

Un ADR guarda **una** decisión importante: el contexto, las opciones que se consideraron, lo que se eligió y sus consecuencias. Así, con el tiempo se entiende *por qué* el sistema es como es, no solo *cómo*. Formato de [Michael Nygard](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions).

## Reglas

- Un archivo por decisión: `NNNN-titulo-corto.md`, con numeración consecutiva. Copia [0000-template.md](0000-template.md).
- Estados: **Propuesta**, **Aceptada**, **Reemplazada por NNNN** u **Obsoleta**.
- Un ADR aceptado no se reescribe. Si la decisión cambia, se crea uno nuevo que lo reemplaza.
- Se escribe uno cuando la decisión cuesta trabajo revertir: modelo de datos, integraciones, seguridad, dinero o reglas legales.

## Índice

| # | Decisión | Estado |
|---|---|---|
| [0001](0001-adopt-this-methodology.md) | Adoptar esta metodología de desarrollo | Propuesta |
