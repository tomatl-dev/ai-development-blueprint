# 0001. Adoptar esta metodología de desarrollo

- **Estado:** Propuesta
- **Fecha:** {{DATE}}

## Contexto

El trabajo se hace en buena parte con asistentes de IA, en sesiones que no se recuerdan entre sí. Sin reglas escritas en el repo, el contexto vive en la cabeza de alguien o en la memoria de un asistente, «listo» significa cosas distintas, y los cambios que rompen a los clientes se descubren en producción.

## Opciones consideradas

1. Sin proceso escrito: rápido al principio, frágil con el tiempo o con más gente.
2. Un marco pesado (BMAD, Spec Kit completo): mucha ceremonia para un equipo chico.
3. **Metodología ligera en el repo:** `AGENTS.md` como fuente única para cualquier IA; specs cortas antes de lo grande; ADR; contrato de la API revisado en CI; CHANGELOG; bitácora de sesiones; Definición de terminado con evidencia.

## Decisión

Opción 3. Las reglas viven en el repo, se revisan como el código y el CI hace cumplir lo que se puede automatizar (tests, lint, CHANGELOG, contrato, dependencias). Cada cambio se clasifica como S, M o L según su tamaño y riesgo, con su preparación y su cierre en `CONTRIBUTING.md`: así lo pequeño no carga con la ceremonia de lo grande.

## Consecuencias

- Cualquier persona o IA retoma el trabajo leyendo `AGENTS.md` y la última entrada de `docs/sessions/`.
- Cuesta unos minutos por cambio (CHANGELOG, docs) y una spec por función grande.
- Hay que podar: si una regla no se usa, se quita de `AGENTS.md`.
