---
name: new-spec
description: Redacta una spec del proyecto (docs/specs/) antes de programar una función grande. Usar cuando el usuario pida una función que lleve migración, cambie el contrato de la API, toque dinero, permisos, datos personales o integraciones, toque varios repos o tome más de un día; o cuando diga "haz la spec", "escribe la spec", "especifica".
---

# Nueva spec

Sigue `docs/specs/README.md`.

1. **Antes de escribir, entiende.** Lee lo que toca la función: `docs/modules.md`, el código involucrado, el contrato (`docs/contract/`) y los ADR relacionados. Revisa `docs/backlog.md` por si ya estaba anotada.
2. **Pregunta lo que no sepas** del negocio (quién la usa, qué plan, qué queda fuera). No inventes reglas de negocio.
3. Copia `docs/specs/0000-template.md` a `docs/specs/NNNN-titulo-corto.md` con el número siguiente, en estado **Borrador**, y agrégala al índice de `docs/specs/README.md`.
4. Llena:
   - **Criterios de aceptación** verificables («Dado…, cuando…, entonces…»). Incluye permisos por rol y el aislamiento entre clientes cuando apliquen.
   - **Contrato:** rutas, entrada y salida, migración compatible, y si algo rompe el contrato (`docs/contract/README.md`).
   - **Plan de pruebas:** qué test cubre cada criterio.
5. Muéstrasela al usuario y **no programes** hasta que la apruebe. Al aprobarla, cambia el estado a **Aprobada**.
6. Al programar, escribe primero los tests de los criterios (deben fallar), luego el código. El PR enlaza la spec; al mergear, estado **Hecha** con el enlace al PR.
