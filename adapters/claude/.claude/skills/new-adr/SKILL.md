---
name: new-adr
description: Registra una decisión de arquitectura o de producto difícil de revertir como ADR en docs/adr/. Usar cuando se decida algo sobre modelo de datos, integraciones, seguridad, dinero, reglas legales o el flujo de trabajo; o cuando el usuario diga "anota la decisión", "haz un ADR", "documenta por qué".
---

# Nuevo ADR

Sigue `docs/adr/README.md`.

1. Confirma que la decisión **ya se tomó** (o que el usuario quiere proponerla). Si hay opciones abiertas, pregúntalas; no decidas por el usuario.
2. Copia `docs/adr/0000-template.md` a `docs/adr/NNNN-titulo-en-forma-de-decision.md` con el número siguiente y agrégalo al índice de `docs/adr/README.md`.
3. Llena el **contexto** (el problema y las restricciones), las **opciones** reales que se consideraron con sus ventajas y desventajas, la **decisión** en una o dos frases y las **consecuencias** (qué se vuelve fácil, qué difícil, qué vigilar).
4. Un ADR aceptado **no se reescribe**. Si la decisión cambia, escribe uno nuevo y marca el viejo como «Reemplazada por NNNN».
5. Si la decisión cambia una regla que un agente debe seguir, agrégala también a «Reglas de producto» de `AGENTS.md`, con el enlace al ADR.
