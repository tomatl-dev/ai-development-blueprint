# NNNN. Título corto de la función

- **Estado:** Borrador | Aprobada | Hecha | Descartada
- **Fecha:** AAAA-MM-DD
- **PR:** (al programarla)
- **Alcance:** <!-- quién la usa; plan o permiso si aplica -->

## Problema

Quién tiene el problema y por qué importa, en dos o tres frases. Sin solución todavía.

## Propuesta

Qué va a poder hacer la persona, en lenguaje del negocio. Qué queda **fuera** de esta versión.

## Criterios de aceptación

Verificables, uno por línea. Cada uno se vuelve un test o un paso de la prueba manual.

- [ ] Dado …, cuando …, entonces …
- [ ] …

## Contrato

Rutas o APIs (propias o externas) nuevas o cambiadas, con su entrada y salida. ¿Algo rompe a quien las usa? Migración y valor para los datos existentes. Variables de entorno.

Si hay API propia: ¿rompe el contrato ([docs/contract/](../contract/README.md))? <!-- if:api -->

## Plan y tareas

Cómo se construye, en tareas pequeñas. Cada tarea se puede revisar sola y dice qué criterios cierra. La primera escribe las pruebas en rojo.

| # | Tarea | Criterios |
|---|---|---|
| 1 | Pruebas de los criterios, en rojo | Todos |
| 2 | … | … |

## Plan de pruebas

- Automáticas: qué test cubre cada criterio (unitarios, integración, E2E).
- Manual / producción: qué se prueba en la pantalla y en producción después de desplegar.

## Riesgos y preguntas abiertas

- …
