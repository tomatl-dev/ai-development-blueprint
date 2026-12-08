# Changelog: AI Development Blueprint

Todos los cambios notables. Formato [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/); versiones con [SemVer](https://semver.org/lang/es/). Mientras sea `0.x`, una versión menor puede traer cambios incompatibles, que se anotan aquí.

Tipos: **Agregado**, **Cambiado**, **Corregido**, **Eliminado**, **Seguridad**.

## [Sin publicar]

### Agregado
- `install.sh` revisa el entorno al inicio: con bash < 4 o sin GNU coreutils (como en macOS) se detiene y dice qué instalar, en vez de fallar a mitad del camino. El runner de macOS del CI lo comprueba con el bash 3.2 del sistema.
- README: sección «Limitaciones conocidas» e instrucciones para macOS; plantilla de issue «Probé el blueprint» para recoger la experiencia de quien lo pruebe.

### Cambiado
- El job `gitleaks (macos-latest)` corre solo en los push a `develop` y `main`: en los PR su runner se quedaba en cola por capacidad de GitHub y aparecía cancelado. Linux arm64 sigue corriendo en cada PR.

### Corregido
- `lint-on-edit.py` ya no da un falso positivo de ruff (`B007`, variable de ciclo sin usar) en un proyecto que lintea con las reglas `B`: la búsqueda de la regla pasa a `first_rule`, sin `for…else`. Sin cambio de comportamiento. Lo encontró la actualización de un proyecto real.
- El gate de CHANGELOG compara desde el merge-base de la base y la rama, no desde la punta de la base. Si la rama destino avanzaba después de crear la rama, sus cambios se leían al revés: daba APROBADO cuando la base había quitado líneas del CHANGELOG (por ejemplo, al liberar una versión) y FALLÓ cuando había cambiado código. Sin ancestro común queda en NO EJECUTADO. Lo encontró la revisión independiente de un proyecto real, que ya lo traía parchado. Para adoptarlo en un proyecto instalado: `install.sh --diff` y copiar `gate-lib.sh` y `check-changelog.sh`.

## [0.3.0] - 2026-12-02

Actualizar un proyecto ya instalado: `install.sh --diff` y todo lo que salió del primer proyecto real (nombres anteriores en español, skills adaptadas a cada proyecto y `maturity.py` corregido).

### Agregado
- `install.sh --diff` (spec 0005): para actualizar un proyecto ya instalado. Solo lee; toma las opciones de `.blueprint/version`, reconoce los nombres anteriores de `install-aliases.tsv` (no propone duplicados) y separa lo que es del blueprint (actualizable, con diff y `cp`) de lo que es del proyecto. Sale con 1 si hay algo nuevo o actualizable. Al actualizar un proyecto real, reinstalar proponía 17 copias vacías con los nombres actuales y mezclaba archivos del blueprint con documentos del proyecto en «Pendientes».

### Corregido
- `install.sh` (sin `--diff`) creaba duplicados en inglés en proyectos con los nombres anteriores en español: ahora respeta `install-aliases.tsv`, adapta las skills de Claude Code a los nombres del proyecto y avisa si las opciones difieren de las registradas en `.blueprint/version`. Pasó en el primer proyecto real (spec 0005 §12).
- `install.sh --diff` daba dos falsos avisos en el primer proyecto real: proponía como «Nuevos» los ejemplos de `.blueprint/stack/` que el proyecto ya había revisado y borrado, y marcaba como «Actualizable» el workflow solo porque el proyecto usa su propia ruta de contrato (aplicar ese diff habría roto el gate). Ahora conserva la ruta del proyecto y anota los ejemplos borrados en una línea.
- `tools/maturity.py` no reconocía la estructura en español de instalaciones anteriores (`docs/sesiones/`, `docs/contrato/` y el ADR de adopción `NNNN-adoptar-…`) y calificaba de menos a esos proyectos. Lo encontró la actualización de un proyecto real.


## [0.2.1] - 2026-12-01

Presentación del repo público (README, comunidad y código de conducta) y acciones de GitHub al día. Sin cambios en el comportamiento del instalador ni de los gates.

### Agregado
- `CODE_OF_CONDUCT.md` en español, inspirado en el Contributor Covenant 2.1, enlazado desde el README y `CONTRIBUTING.md`. Era lo único que le faltaba al perfil de comunidad de GitHub.
- Archivos de comunidad del repo público: `CONTRIBUTING.md` (para contribuir al blueprint; el que se instala sigue en `core/`), `SECURITY.md` con el reporte privado de vulnerabilidades, plantillas de issue (error y propuesta, sin issues en blanco) y la plantilla de PR del propio repo. Antes, GitHub solo encontraba el README y la licencia.
- README: título con el nombre del proyecto, badges de CI, release y licencia, para quién es y qué problema resuelve, un resumen en inglés, inicio rápido con `git clone`, una tabla de antes y después con `tools/maturity.py` y la sección «Cómo se construyó este repo».

### Cambiado
- `actions/checkout` pasa de v4.4.0 a **v7.0.1** y `actions/setup-python` de v5.6.0 a **v7.1.0** (propuesta de Dependabot), en el CI del repo, en `quality-gates.yml` y en los CI de los stacks. Quita el aviso de Node.js 20 obsoleto. Los proyectos ya instalados no cambian; para adoptarlo, copia los `uses:` nuevos.

### Corregido
- `tools/maturity.py` decía «1 archivos de prueba»; ahora «Archivos de prueba: 1».

## [0.2.0] - 2026-12-01

Repo público con licencia MIT y CI propio en GitHub Actions; guardas del agente (hooks de Claude Code), autoauditoría de madurez, revisión de términos privados y Gitleaks en macOS y Linux arm64.

**Cambio en lo que se instala:** las acciones de `quality-gates.yml` y de los CI de los stacks ahora van fijadas por SHA. Los proyectos ya instalados no cambian; para adoptarlo, copia los `uses:` nuevos.

### Agregado
- Gitleaks en macOS (arm64 y x86-64) y Linux arm64: `gitleaks.env` fija sus checksums oficiales y `get-gitleaks.sh` elige el de la plataforma, verifica con `sha256sum` o, en macOS, con `shasum`. El job `gitleaks-platforms` del CI lo valida en runners reales de Linux arm64 y macOS. Hasta ahora, fuera de Linux x86-64 el gate de secretos quedaba en NO EJECUTADO.
- `tools/check-private-terms.py`: busca en los archivos versionados, o con `--staged` en lo preparado para el commit, los términos de una lista privada que vive fuera del repo. Nunca imprime el término, solo su número en la lista. Falla si la lista está versionada. `./check.sh` lo corre: obligatorio si hay lista, NO EJECUTADO opcional si no. El README trae el gancho de pre-commit. Hasta ahora esta revisión se hacía a mano.
- `tools/maturity.py`: autoauditoría de madurez 0-5 de cualquier proyecto, con las 8 categorías de la lista rápida del README. Da 0, 1, 3 o 5 solo con evidencia del repo (nunca 5 sin un workflow que lo haga cumplir), deja en «Revisar a mano» lo que no se ve desde el repo, y saca Markdown o JSON para comparar antes y después de instalar la metodología. Solo lee.
- Hooks de Claude Code en `adapters/claude/` (spec 0004): `protect-env.py` hace cumplir la regla de no leer `.env` y `.env.*` (salvo `.env.example`), con `permissions.deny` de respaldo; `lint-on-edit.py` corre el linter de `.blueprint/lint-on-edit` sobre cada archivo editado y le muestra los errores al agente en el momento. Los stacks traen un `lint-on-edit` de ejemplo. Hasta ahora la regla de `.env` dependía de que el agente la obedeciera.
- `.github/dependabot.yml`: Dependabot abre cada semana, hacia `develop`, un PR que actualiza los SHA de las acciones de GitHub, para que fijarlas por SHA no deje al repo sin parches. `quality-gates/README.md` explica cómo usarlo en un proyecto.
- CI del propio repo en GitHub Actions (`.github/workflows/ci.yml`, spec 0003): el job `check` corre `./check.sh` en modo estricto con Python 3.10 y 3.x, con Gitleaks y actionlint de versión fija y SHA-256 verificado; el job `changelog` aplica a este repo el gate de CHANGELOG que el blueprint distribuye. Hasta ahora todo se validaba solo en local.
- Modo estricto de `check.sh` (`CHECK_STRICT=1`): ShellCheck y actionlint pasan a obligatorios, así que un NO EJECUTADO falla. Otro valor que no sea vacío, `0` o `1` es uso incorrecto (código 2). Sin la variable, nada cambia.
- `LICENSE` con la licencia MIT, decidida en el PRD (§8). El repo ya es público y, sin este archivo, nadie tenía permiso legal de reusarlo.

### Cambiado
- Acciones de GitHub fijadas por SHA, con la etiqueta en un comentario, en `quality-gates.yml` y en los CI de los stacks (riesgo R4 de la spec 0002).
- `check.sh` corre ShellCheck con severidad warning o mayor, el estándar con que se validó v0.1.0, y actionlint revisa también `.github/workflows/` del propio repo.
- `AGENTS.md`, PRD y ROADMAP reflejan que el repo es público en GitHub desde el 2026-12-01; ya no dicen «privado y local, sin remoto».

### Corregido
- `get-gitleaks.sh` fallaba en el bash 3.2 de macOS: leía el «…» pegado a `$version` como parte del nombre de la variable. Lo atrapó el job `gitleaks-platforms`; las variables pegadas a texto no ASCII van ahora entre llaves, con una prueba que lo exige en `tools/*.sh`.
- El `.gitignore` del blueprint no excluía `.env`: lo detectó `tools/maturity.py` al auditar el propio repo.
- `tests/test_check_sh.py` ya no hereda `CHECK_STRICT` del entorno: en CI habría fallado.

## [0.1.0] - 2026-11-27

Primera versión del blueprint (MVP, liberación local sin publicar): instalador no destructivo e idempotente, quality gates comunes con Gitleaks, contenido del core con DoR y DoD por clase, adaptadores según el soporte nativo de `AGENTS.md` y blueprint neutral.

### Agregado
- Pruebas de neutralidad escritas antes del cambio (T6): sin restos del piloto en lo distribuible, `check-api-contract.mjs` configurable y notas de seguridad de los stacks. 6 en rojo.
- Plantilla de PRD de una página (`core/docs/prd.md`), enlazada desde el índice de `docs/` y desde `AGENTS.md` (T5).
- Pruebas del contenido del core escritas antes del cambio (T5): PRD, spec con plan y tareas, PR con clase y test en rojo, DoR y DoD por clase en CONTRIBUTING, CHANGELOG sin CalVer, adaptadores según el soporte nativo de `AGENTS.md` y `AGENTS.md` instalado con menos de 150 líneas. 18 en rojo; 1 de caracterización.
- Módulo `quality-gates/` (T4, tarea 4.4): catálogo de gates (`README.md`) y workflow común `github/quality-gates.yml`, con los jobs `secrets`, `changelog` y `contract`, permisos de solo lectura e historial completo. `install.sh` lo instala como `.github/workflows/quality-gates.yml`: sin el job `contract` con `--no-api`, y con `CODE_PATHS` del `code-paths` del stack elegido. También instala `gate-lib.sh`, `check-secrets.sh`, `get-gitleaks.sh` y `gitleaks.env` en `.blueprint/tools/`, y agrega `.blueprint/bin/` al `.gitignore` del proyecto.
- Gate de secretos (T4, tarea 4.3): `tools/check-secrets.sh` corre Gitleaks con `--redact` sobre el historial (o sobre `<base>..HEAD`) y muestra solo regla, archivo, línea, commit y huella; nunca el secreto ni el autor. `tools/get-gitleaks.sh` descarga la versión fijada en `tools/gitleaks.env` (Gitleaks 8.30.1, Linux x86-64), verifica su SHA-256 y la deja en `.blueprint/bin/`, ignorada por git. `./check.sh` tiene un control **obligatorio** de secretos y uno **opcional** de `actionlint`.
- Pruebas de los quality gates escritas antes de implementarlos (T4, tarea 4.1): estados, códigos y marcas de `check-changelog.sh` y `check-contract.sh`; `check-secrets.sh` con un Gitleaks falso y con el real; `get-gitleaks.sh` con un `curl` falso; el workflow común, los `code-paths` de los stacks, la plantilla de PR y la instalación con API y sin ella. Contra el código anterior: 84 en rojo, 2 omitidos (Gitleaks real no disponible) y 1 de caracterización en verde.
- Spec `docs/specs/0002-quality-gates.md` de los quality gates y Gitleaks (T4), **Aprobada** el 2026-11-27 con las decisiones del usuario: Gitleaks fijado en `.blueprint/bin/`, marcas en inglés, rutas de código conservadoras sin stack y ShellCheck opcional, con una revisión única por Docker.
- `install.sh` registra la instalación en `.blueprint/version` (versión de `VERSION`, fecha de la primera instalación, adaptadores, stack y API) e instala las herramientas en `.blueprint/tools/`, sin sus tests. La fecha se conserva en las reinstalaciones, también en otro día; sin `.blueprint/version`, se recupera del ADR 0001 solo si coincide con la plantilla salvo su campo de fecha.
- Revisiones de configuración del destino (PRD F4), sin corregir nada: `CLAUDE.md` sin `@AGENTS.md`, `.gitignore` con líneas faltantes, CI que ya revisa el CHANGELOG y remotos de git con credenciales (sin mostrar la URL). Sin git, esa revisión queda NO EJECUTADO.
- `--update-gitignore`: agrega al `.gitignore` existente solo las líneas que faltan; no toca un enlace simbólico ni un archivo con varios enlaces duros.
- `VERSION` en la raíz (`0.1.0-dev`): única fuente de la versión del blueprint (T3).
- Documentos de diseño de v0.1.0: `docs/PRD.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`, `docs/IMPLEMENTATION_PLAN.md`; ADR 0001 (metodología propia) y 0002 (arquitectura modular), aceptados.
- El repo se aplica su metodología: `AGENTS.md`, `CLAUDE.md`, este CHANGELOG y la bitácora `docs/sessions/`.
- `./check.sh`: corre los tests, revisa la sintaxis de los scripts y, si está instalado, `shellcheck`. Informa APROBADO, FALLÓ o NO EJECUTADO; termina con 1 si un obligatorio falla o no se ejecuta.
- Handoff de T3 (`docs/sessions/2026-11-27-t3-installer.md`) con el estado verificado; handoff de T0 y T1 con hashes y estado final; criterios de aceptación y mapa de renombres de T2 en el plan.
- Pruebas de caracterización de `check-changelog.sh` y `check-contract.sh` sobre repos git temporales con identidad ficticia; pruebas de `check.sh`.
- Tests del repo: `test_links` (enlaces relativos de los `.md`), `test_layout` (estructura modular) y `test_install_smoke` (instalación en una ruta con espacios).
- Pruebas del instalador escritas antes de implementarlo (T3, tarea 3.1): `tests/test_install.py` con los criterios CA1-CA25 de la spec 0001, `tests/test_legacy_markers.py` (marcas y rutas heredadas, con la excepción vigilada de los workflows de stack) y un caso de `test_links` sin excepciones. Contra el `install.sh` anterior: 74 en rojo, 2 de caracterización en verde.
- Spec `docs/specs/0001-installer.md` del instalador (T3), **Aprobada** el 2026-11-27, con su matriz de trazabilidad y los ajustes de la revisión final (seguridad de rutas, SemVer estricto en `VERSION`, idempotencia con conflictos previos, recuperación de la fecha desde el ADR 0001 y pruebas de fechas); decisiones de T3 en el plan (pruebas en `tests/`, versión en `VERSION`, idempotencia en cualquier día, dependencia con T4).

### Cambiado
- `VERSION` pasa de `0.1.0-dev` a `0.1.0` y coincide con esta sección (T7, spec 0001 R7). Una prueba lo vigila.
- Blueprint neutral (T6): sin nombres de proyectos reales ni restos del piloto en lo distribuible (README, stacks, `contract_diff.py`). `check-api-contract.mjs` es configurable: contrato, archivo de llamadas y expresión del cliente HTTP, por argumento (`--resources`, `--call-re`) o variable (`CONTRACT`, `API_RESOURCES`, `API_CALL_RE`). Las notas de los stacks suman la validación de secretos al arrancar (python) y nada de tokens en `localStorage` (node).
- Contenido del core (T5): `CONTRIBUTING.md` es la única fuente de la DoR y la DoD por clase (S, M y L), con la regla de PRs encadenados y la alternativa cuando no se puede proteger la rama de producción. `AGENTS.md` y el ADR 0001 instalado la enlazan sin copiarla. La spec suma «Plan y tareas», el PR suma «Clase» y «Test en rojo», la sesión suma «Tarea y clase», y el CHANGELOG de plantilla ya no impone CalVer.
- Documentación de proceso (T4, tarea 4.5): la plantilla de PR tiene la sección «Gates omitidos»; `AGENTS.md` (core y blueprint) dice que un agente no agrega marcas de omisión ni toca `.gitleaksignore` sin aprobación; CONTRIBUTING y `docs/contract/README.md` del core describen los gates comunes y las marcas nuevas. ARCHITECTURE §4 y §5, el README y el ROADMAP, al día. Spec 0002 en **Hecha**.
- Los CI de los stacks ya no repiten los gates comunes (CHANGELOG y compatibilidad del contrato): quedan en `quality-gates.yml`. Cada stack trae `code-paths`, y python-fastapi conserva `contract-export` (contrato al día). Con esto se cierra la dependencia D1 de T3 y `test_legacy_markers` pasa sin excepciones.
- **Cambio incompatible** (serie 0.x, T4): `check-changelog.sh` y `check-contract.sh` informan estados honestos con la línea final `Resultado: <ESTADO>` y códigos comunes: APROBADO, NO APLICA y OMITIDO (0), FALLÓ (1), uso incorrecto (2) y NO EJECUTADO (3). Sin commit base, o sin el contrato en el commit revisado, ya no salen en verde: quedan NO EJECUTADO. Las marcas de omisión pasan a `[skip-changelog: <motivo>]` y `[breaking-contract: <motivo>]` y exigen motivo; `[sin changelog]` y `[rompe contrato]` ya no omiten, y el mensaje sugiere la marca nueva. Sin expresión de rutas, cuenta como código todo salvo `CHANGELOG.md`, `docs/` y `*.md`. `check-contract.sh` compara los contratos commiteados en la base y en el head, y `contract_diff.py` termina con 2 si no puede leer un contrato.
- Documentación del instalador (T3, tarea 3.6): sección «Instalar en un proyecto» del README con opciones, códigos de salida, requisitos y plataformas sin validar; ARCHITECTURE §4 con el código 1, `VERSION`, los enlaces simbólicos y las reinstalaciones; §9 con `VERSION` como fuente de la versión. Los README de los stacks avisan que sus workflows no son operativos hasta T4. Spec 0001 en **Hecha** y plan de T3 completo.
- `install.sh` planifica en una carpeta temporal propia y compara byte a byte antes de escribir: cada archivo queda **Creado**, **Omitido (idéntico)** o **Pendiente de revisión** con su motivo, y lo resume al final. `--dry-run` muestra el mismo resumen sin escribir. Nunca sobrescribe: publica con `ln -T` desde un temporal, crea las carpetas de a una y no sigue enlaces simbólicos dentro del destino. No instala artefactos temporales (`__pycache__/`, `*.pyc`, `.DS_Store`…). Los ejemplos del stack van a `.blueprint/stack/` y dejan de instalarse `.plantilla-stack/` y `.github/scripts/`. Si una escritura falla, termina con 1 y la siguiente corrida completa la instalación.
- **Cambio incompatible** (serie 0.x): `install.sh` tiene una interfaz nueva (T3, spec 0001): `install.sh [opciones] <destino> <nombre> <descripción>` con `--help`, `--dry-run`, `--no-api` (alias `--sin-api`), `--adapters`, `--stack` y `--update-gitignore`. El stack ya no es el cuarto argumento posicional: si se pasa, termina con 2 y sugiere `--stack`. Valida los argumentos (código 2), `VERSION` con SemVer 2.0.0 estricto (código 1) y el destino (código 3) antes de escribir nada.
- Marcas de las plantillas en inglés: `{{PROJECT}}`, `{{DESCRIPTION}}`, `{{DATE}}` y `<!-- if:api -->` (antes `{{PROYECTO}}`, `{{DESCRIPCION}}`, `{{FECHA}}` y `<!-- si:api -->`). El ADR 0001 de la plantilla conserva su fecha.
- `core/CONTRIBUTING.md` apunta a `.blueprint/tools/check-changelog.sh`.
- Estructura modular de ARCHITECTURE §2 con nombres en inglés (T2): `plantilla/` se reparte en `core/` y `adapters/{claude,cursor,copilot}/`; `herramientas/` y `check-changelog.sh` pasan a `tools/`; `instalar.sh` pasa a `install.sh`. Movidos con `git mv`, así que el historial se conserva.
- Rutas instaladas en inglés: `docs/{architecture,modules,glossary,backlog}.md`, `docs/{sessions,contract,operations,integrations}/`, plantillas `*template*`, skills `new-spec`, `new-adr` y `close-session`, y `tools/` en lugar de `herramientas/`. `check-contract.sh` usa por defecto `docs/contract/openapi.json`.
- `install.sh` cambia solo en las rutas: instala los mismos archivos que antes, con los nombres nuevos.
- `README.md` con la estructura nueva y la tabla de compatibilidad con agentes; `AGENTS.md` sin la nota de transición.

### Corregido
- `contract_diff.py` cierra los archivos que lee y, si no puede leer un contrato, nombra el archivo en el mensaje. Una prueba pasaba en falso porque un `ResourceWarning` nombraba el archivo; ahora solo cuentan los mensajes propios.
- Hallazgos de ShellCheck 0.10.0 en los scripts de bash (1 error y 1 warning; quedan solo 10 notas SC2015 intencionales).
- `core/docs/README.md` ya no enlaza al README del proyecto destino, que el blueprint no instala: lo nombra como texto. `test_links` pasa sin excepciones.

### Eliminado
- `adapters/cursor/`: Cursor lee `AGENTS.md` de forma nativa (documentación oficial). `--adapters cursor` se acepta y no copia nada, y el adaptador por defecto pasa a `claude,copilot` (T5).

### Seguridad
- La revisión de remotos de `install.sh` también detecta credenciales en `remote.*.pushurl`, sin mostrar la URL.
- `.gitignore` excluye todo `docs/research/` (material privado), no solo el informe de auditoría.

Antes de esta sección: cuatro commits de borrador (plantilla, herramientas, stacks e instalador), sin versión publicada.
