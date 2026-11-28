# Specs

Una spec describe **qué** se va a construir y **cómo sabremos que quedó bien**, antes de programarlo. Es corta (una o dos pantallas) y se escribe con quien pide la función, no después. Es la preparación (DoR) de un cambio de clase **L** ([CONTRIBUTING](../../CONTRIBUTING.md)); un cambio M solo necesita sus criterios de aceptación en la tarea o el PR.

## Cuándo se escribe

Sí, si la función cumple al menos una de estas:

- lleva migración o cambia el contrato de la API;
- toca dinero, permisos, datos personales o una integración externa;
- toca varios repos;
- toma más de un día.

No, para correcciones pequeñas, textos o ajustes de estilo: basta el PR.

## Cómo

1. Copia [0000-template.md](0000-template.md) a `NNNN-titulo-corto.md` con el número siguiente.
2. Estado **Borrador** mientras se platica. Se programa solo cuando el usuario la aprueba: estado **Aprobada**.
3. El PR enlaza la spec. Los **criterios de aceptación** se vuelven tests (o pasos de la prueba manual, si no se pueden automatizar).
4. Al mergear: estado **Hecha**, con el enlace al PR. Si la idea se abandona: **Descartada**, con el porqué.
5. Si en la spec sale una decisión difícil de revertir, va además como [ADR](../adr/).

Una spec **Hecha** no se reescribe: si la función cambia mucho, se escribe una nueva que la cite.

## Índice

| # | Spec | Estado |
|---|---|---|

