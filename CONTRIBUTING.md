# Contribuir al blueprint

¡Gracias por el interés! Al participar aceptas el [código de conducta](CODE_OF_CONDUCT.md). Este archivo es para quien quiera mejorar **el blueprint**. El `CONTRIBUTING.md` que se instala en los proyectos está en [`core/CONTRIBUTING.md`](core/CONTRIBUTING.md).

Las reglas completas de trabajo están en [`AGENTS.md`](AGENTS.md): sirven igual para personas y para asistentes de IA. Lo esencial:

## Antes de programar

- **Abre un issue** con la plantilla que corresponda (error o propuesta) y espera una respuesta antes de un cambio grande. Ningún módulo nuevo entra sin un caso real ([ROADMAP](docs/ROADMAP.md)).
- **Clasifica el cambio** (ADR 0001):
  - **S:** texto, estilo o una corrección local, sin cambio observable;
  - **M:** comportamiento nuevo o cambiado, acotado. Lleva criterios de aceptación y un test por criterio;
  - **L:** grande o de riesgo (seguridad, secretos, instalador, gates o varios módulos). Lleva además una spec aprobada en [`docs/specs/`](docs/specs/).

  Si dudas entre dos, elige la mayor.

## Mientras programas

- Rama `feature/<tarea>` desde `develop`. El PR va a `develop`, no a `main`.
- **Pruebas antes del código:** en M y L, deja registrado que las pruebas nuevas fallaron antes del cambio.
- Solo biblioteca estándar en Python y bash con coreutils. Ninguna dependencia nueva sin discutirla antes.
- Los scripts de `tools/` deben correr también en el bash 3.2 de macOS.
- Nada de nombres de proyectos o clientes reales, rutas personales, correos ni secretos. Los tests usan la identidad `Test <test@example.invalid>`.

## Antes del PR

```bash
tools/get-gitleaks.sh        # una vez
CHECK_STRICT=1 ./check.sh    # como en CI: necesita shellcheck y actionlint instalados
```

- Una entrada en `CHANGELOG.md` bajo **[Sin publicar]**, en el mismo commit que el cambio.
- Commits con [Conventional Commits](https://www.conventionalcommits.org/es/) en español; el cuerpo explica el **por qué**.
- Llena la plantilla del PR, con la tabla «Estado verificado». Solo APROBADO cuenta como aprobado: si algo no lo corriste, dilo.

El CI corre `check`, `changelog` y Gitleaks en macOS y Linux arm64. `main` y `develop` exigen que pasen.

## Idioma

La documentación está en español por ahora; los nombres de archivos y carpetas, en inglés. Los issues y PR en inglés también son bienvenidos.
