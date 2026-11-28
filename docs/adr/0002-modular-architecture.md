# 0002. Arquitectura modular: core, adapters, tools, quality-gates y stacks

- **Estado:** Aceptada
- **Fecha:** 2026-11-27

## Contexto

El borrador tiene tres carpetas: `plantilla/`, `herramientas/` y `stacks/`. Sus problemas:

- `plantilla/` mezcla lo independiente de la IA (`AGENTS.md`, `docs/`) con archivos de proveedores. No se pueden elegir los adaptadores.
- Las reglas que hace cumplir el CI están repartidas en varias carpetas, y los jobs `changelog` y `contract` están copiados en el CI de cada stack.
- Un proyecto instalado no registra qué versión ni qué opciones recibió.
- El instalador agrega líneas a un `.gitignore` existente sin pedir permiso y no tiene `--help`, `--dry-run` ni pruebas.

Los requisitos son independencia del stack y de la IA, nada de sobreingeniería, la separación de lo privado y nunca sobrescribir.

## Opciones consideradas

1. **Dejarlo como está:** cero esfuerzo, pero se mantienen la duplicación y el acoplamiento.
2. **Paquete o CLI** (npm o pip): versionado sencillo, pero impone un runtime y una cadena de publicación.
3. **Cinco módulos como carpetas** compuestos por un instalador en bash: *core*, *adapters*, *tools*, *quality-gates* y *stacks*.
4. **Más módulos desde ahora** (métricas, hooks, plantillas por tipo de proyecto), sin un caso real que los pida.

## Decisión

Opción 3, con la regla de dependencias de [ARCHITECTURE §2](../ARCHITECTURE.md#2-módulos) y estas precisiones:

- **Solo hay adaptador cuando hace falta.** Codex lee `AGENTS.md` directamente y no tiene adaptador. Cursor y Copilot conservan el suyo hasta confirmar que también lo leen ([ARCHITECTURE §3](../ARCHITECTURE.md#3-compatibilidad-con-agentes)).
- Lo que el instalador aporta y no es documentación va en `.blueprint/` del proyecto (`tools/`, `stack/`, `version`).
- **El instalador no sobrescribe ni modifica** archivos existentes. Modificar requiere una opción explícita, y en v0.1.0 la única es `--update-gitignore`. Tiene `--help` y `--dry-run`.
- Los nombres de archivos y carpetas van en inglés, también los instalados. La documentación queda en español por ahora.
- El blueprint usa SemVer. Los proyectos destino conservan su esquema de versiones.

## Consecuencias

- Agregar un proveedor o un stack es crear una carpeta y una fila en una tabla. No hay que tocar el core.
- Un gate se corrige en un solo lugar.
- `.blueprint/version` hace posible la reaplicación en v0.3.0.
- En los proyectos nuevos cambian las rutas y los nombres de los archivos (por ejemplo, `docs/sessions/` y `.blueprint/tools/check-changelog.sh`). Los proyectos ya adoptados no se tocan.
- **Vigilar** que no aparezcan módulos sin un caso real. Un sexto módulo requiere un ADR nuevo.
