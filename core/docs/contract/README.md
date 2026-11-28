# Contrato de la API

El contrato (OpenAPI u otro esquema) vive en esta carpeta y se **genera** del código; no se edita a mano.

- **Generar:** <!-- comando del stack, p. ej. `python -m app.scripts.export_openapi` -->
- **En CI:** el stack revisa que el archivo esté al día, y el gate `contract` lo compara con el del commit base (`.blueprint/tools/check-contract.sh`).
- **Rompe** a los clientes: una ruta o método que desaparece, un parámetro o campo de entrada obligatorio nuevo, un campo que desaparece o deja de venir siempre en una respuesta, un cambio de tipo, valores nuevos en un enum de respuesta.
- **No rompe:** una ruta nueva, un campo nuevo en la respuesta, un campo de entrada nuevo opcional.
- Un cambio que rompe a propósito lleva `[breaking-contract: <motivo>]` en el commit y se anota en «Gates omitidos» del PR. Se despliegan juntos la API y sus clientes (primero la API).
