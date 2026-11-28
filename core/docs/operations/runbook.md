# Runbook

Guías para operar {{PROJECT}}. Cada sección es una tarea concreta, con los comandos exactos.

## Desplegar

<!-- pasos, en orden; qué se despliega primero (API antes que clientes) -->

## Regresar a la versión anterior

<!-- revertir el merge; restaurar respaldo si hubo migración -->

## Respaldos y restauración

<!-- dónde están, cada cuánto, cómo restaurar uno -->

## Corregir datos en producción

1. Primero un respaldo.
2. Filtra por un dato único y confirma con `RETURNING` (o equivalente) que tocaste exactamente las filas esperadas.
3. Anótalo en [corrections.md](corrections.md).

## Incidentes

<!-- dónde ver logs, a quién avisar, cómo diagnosticar lo más común -->

## No repetir (lecciones)

Errores que ya pasaron y cómo evitarlos. Cuando algo salga mal, agrega aquí la lección.

- **Desplegar primero la API y después los clientes** cuando cambia la forma de una respuesta.
