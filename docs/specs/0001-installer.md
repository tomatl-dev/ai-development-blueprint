# 0001. Instalador no destructivo e idempotente

- **Estado:** Hecha (2026-11-27). Aprobada el mismo día con los ajustes de la revisión final (§14). Estado verificado en el [handoff de T3](../sessions/2026-11-27-t3-installer.md)
- **Fecha:** 2026-11-27
- **Tarea:** T3, clase L ([IMPLEMENTATION_PLAN §4](../IMPLEMENTATION_PLAN.md#t3-instalador--clase-l-spec-docsspecs0001-installermd))
- **Rama:** `feature/t3-installer`
- **Requisitos:** [PRD](../PRD.md) F1-F8, N2, N3 y N4 · **Diseño:** [ARCHITECTURE §4](../ARCHITECTURE.md#4-proyecto-instalado), [ADR 0002](../adr/0002-modular-architecture.md)
- **Decisiones del usuario (2026-11-27):**
  - las pruebas del instalador van en `tests/` (P1);
  - la versión sale de un archivo `VERSION` (P2);
  - la idempotencia vale en cualquier día, conservando la fecha de la primera instalación (P3);
  - ajustes de la revisión final: seguridad de rutas, SemVer estricto, idempotencia con conflictos previos, recuperación de la fecha y pruebas de fechas.

  Ver §14.

## 1. Problema

`install.sh` copia el blueprint a un proyecto, pero:
- no tiene `--help`, `--dry-run` ni validación de argumentos;
- modifica un `.gitignore` existente sin pedir permiso;
- no distingue un archivo idéntico de un conflicto;
- no registra qué se instaló;
- copia artefactos temporales (`__pycache__`);
- deja las herramientas en rutas heredadas (`.github/scripts/`, `tools/`, `.plantilla-stack/`).

Quien lo corre sobre un proyecto existente no puede saber de antemano qué va a pasar ni comprobar después que no se tocó nada suyo.

## 2. Objetivo

Que cualquiera pueda instalar el blueprint en un proyecto nuevo o existente con un comando, sabiendo antes qué va a pasar (`--dry-run`), con la garantía de que **ningún archivo existente se sobrescribe**, y que correrlo de nuevo, cualquier día, dé el mismo resultado.

## 3. Alcance

**Dentro:**
- reescritura de `install.sh` con la interfaz de §5;
- archivo `VERSION` en la raíz del blueprint, como única fuente de la versión;
- cambio de las marcas de las plantillas a inglés;
- instalación en `.blueprint/` (`version`, `tools/` y `stack/`);
- conservación de la fecha de la primera instalación;
- seguridad de rutas: no seguir enlaces simbólicos dentro del destino (§7.8);
- detección de configuraciones existentes (PRD F4);
- la deuda de T2 (§12);
- pruebas de integración;
- documentación del instalador: README, ARCHITECTURE §4 (código de salida 1) y CHANGELOG.

**Fuera:**
- el workflow `quality-gates.yml` y su instalación, y los cambios de estados de `check-changelog.sh` y `check-contract.sh` (**T4**);
- la migración de los workflows de los stacks (**T4**, §13);
- el contenido nuevo del core: PRD, DoR y DoD en `CONTRIBUTING` y el límite de líneas de `AGENTS.md` (**T5**). La plantilla del ADR 0001 **conserva su fecha**;
- la neutralización de referencias privadas (**T6**);
- el cambio de `VERSION` a `0.1.0` (**T7**);
- reaplicar o actualizar un proyecto ya instalado, y `--diff` (**v0.3.0**, PRD F16);
- `--force` u otra forma de sobrescribir: no existe en v0.1.0;
- Windows nativo y macOS: **sin validar** (§13, R1).

## 4. Requisitos

### Funcionales

| # | Requisito | Origen |
|---|---|---|
| RF1 | Copia el core a un proyecto nuevo o existente. **Nunca sobrescribe** un archivo existente y no modifica ninguno sin una opción explícita | PRD F1 |
| RF2 | `--help` y `--dry-run`. `--dry-run` no escribe nada en el destino y muestra el mismo resumen que una instalación real | PRD F2 |
| RF3 | Valida **todos** los argumentos, el archivo `VERSION` y el destino **antes** de escribir nada, con mensajes claros y códigos de salida documentados | PRD F2; P2 |
| RF4 | Clasifica cada archivo como **Creado**, **Omitido (idéntico)**, **Pendiente de revisión** (con motivo) o **Modificado** (solo `.gitignore` con `--update-gitignore`), y lo resume al final | PRD F3 |
| RF5 | Detecta y reporta, sin corregir, estas configuraciones existentes: `CLAUDE.md` sin `@AGENTS.md`, `.gitignore` sin `.env` u otras líneas, un CI que ya revisa el CHANGELOG, un remoto con credenciales (sin mostrar la URL) y un `.blueprint/version` previo | PRD F4 |
| RF6 | `--adapters` acepta `claude`, `cursor`, `copilot` y `codex`. Con `codex` no copia nada y lo dice: Codex lee `AGENTS.md` de forma nativa | PRD F5 |
| RF7 | `--stack` acepta un stack de `stacks/`. Sus ejemplos van a `.blueprint/stack/`, para revisarlos a mano | PRD F6 |
| RF8 | `--no-api` y su alias `--sin-api`: el proyecto queda sin contrato, sin herramientas de contrato y sin las líneas marcadas `<!-- if:api -->` | PRD F7 |
| RF9 | Registra en `.blueprint/version` la versión leída de `VERSION`, las opciones usadas y la fecha de la primera instalación. La versión **no** se duplica como constante en `install.sh` | PRD F8; P2 |
| RF10 | No instala artefactos temporales ni de ejecución (§7.4) | Deuda de T2 |
| RF11 | Instala `.blueprint/tools/` sin los tests internos del blueprint, y `check-changelog.sh` funciona desde ahí | Deuda de T2 |
| RF12 | **La fecha de la primera instalación se conserva.** Una instalación posterior, en cualquier día, no modifica el ADR 0001 existente ni lo reporta como conflicto solo por la fecha. Sin `.blueprint/version`, la fecha se recupera del ADR solo si coincide con la plantilla salvo por su campo de fecha | P3; revisión final |
| RF13 | **Seguridad de rutas:** no sigue enlaces simbólicos en ningún componente de una ruta dentro del destino, todas las escrituras (incluido `--update-gitignore`) quedan dentro del destino resuelto, y publicar un archivo nunca sobrescribe ni escribe dentro de una carpeta existente | Revisión final |

### No funcionales

| # | Requisito | Origen |
|---|---|---|
| RNF1 | **Idempotente en cualquier día:** repetir la instalación con los mismos argumentos, aunque sea otro día, no crea ni modifica archivos y no introduce conflictos nuevos (los Pendientes son los mismos de la corrida anterior). Si la primera instalación fue limpia, la repetición da 0 pendientes. Los conflictos preexistentes pueden seguir pendientes. Los **avisos** informativos no cuentan como conflictos | PRD N2; P3; revisión final |
| RNF2 | **Rutas con espacios** en el destino y en el blueprint | PRD N3 |
| RNF3 | **Sin datos sensibles en la salida:** no muestra URLs de remotos, credenciales, contenido de archivos del destino ni variables de entorno | PRD N4 |
| RNF4 | **No destructivo, comprobado:** los checksums de los archivos preexistentes son iguales antes y después | PRD §6 |
| RNF5 | **Dependencias:** bash ≥ 4 y coreutils; git es opcional (solo para RF5, remotos). No usa Python | PRD N1 |
| RNF6 | **Sin efectos fuera del destino**, salvo una carpeta temporal propia en `$TMPDIR`, que se borra al terminar, también con error o Ctrl-C | — |

## 5. Interfaz

```
./install.sh [opciones] <destino> <nombre> <descripción>

  -h, --help              Muestra esta ayuda y termina con 0. No valida nada más.
  -n, --dry-run           Simula: mismo resumen, sin escribir en el destino.
      --no-api            El proyecto no ofrece API propia. Alias: --sin-api.
      --adapters LISTA    Separados por comas: claude, cursor, copilot, codex.
                          Por defecto: claude,cursor,copilot.
      --stack NOMBRE      Uno de stacks/ (python-fastapi, node-vite).
      --update-gitignore  Agrega al .gitignore existente las líneas que falten.
      --                  Fin de las opciones (para un destino que empieza con «-»).
```

- Las opciones pueden ir antes o después de los argumentos posicionales. `--adapters` y `--stack` aceptan también la forma `--opción=valor`.
- Cada opción se puede dar **una sola vez**; repetirla es un error de uso.
- `--help` no lee `VERSION` ni valida el resto de los argumentos, así que funciona aunque el blueprint esté incompleto.
- **Cambio incompatible:** el stack como cuarto argumento posicional desaparece. Si se pasa, sale con código 2 y sugiere `--stack`. Se anota en el CHANGELOG, como permite la serie 0.x.

### Códigos de salida

| Código | Significado | ¿Escribió algo? |
|---|---|---|
| `0` | Terminó. Puede haber pendientes de revisión. También lo devuelve `--help` | Sí, salvo con `--dry-run` |
| `1` | Fallo durante la escritura, o error interno: `VERSION` inexistente, vacío o inválido; blueprint incompleto; sin carpeta temporal; marca sin reemplazar | Solo si el fallo fue en la escritura; nunca en un error interno |
| `2` | Uso incorrecto: opción desconocida o repetida, falta o sobra un argumento, valor inválido, adaptador o stack inexistente | No |
| `3` | Destino inválido: es un archivo, es o está dentro de la carpeta del blueprint, o no hay permisos de escritura | No |

El código `1` es nuevo respecto de ARCHITECTURE §4. Se agrega allí en esta tarea.

Cuando hay varios errores, el orden de las comprobaciones decide el código: primero los argumentos (2), después `VERSION` (1) y por último el destino (3).

### Salida

```
SIMULACIÓN (--dry-run): no se escribió nada en el destino.      ← solo con --dry-run
Destino: <ruta tal como se pasó>
Blueprint 0.1.0-dev · Adaptadores: claude, cursor, copilot · Stack: ninguno · API: sí
codex: lee AGENTS.md de forma nativa; no se instala adaptador.  ← solo con codex

Creados (N):
  AGENTS.md
  …
Omitidos, idénticos (N):
  …
Pendientes de revisión (N):
  CLAUDE.md: ya existe con contenido distinto
  .gitignore: faltan 2 líneas (.env, .claude/settings.local.json); usa --update-gitignore
  git remote «origin»: la URL incluye credenciales (no se muestra); quítalas con git remote set-url
Modificados (N):                                                 ← solo con --update-gitignore
  .gitignore: 2 líneas agregadas
Avisos (N):                                                      ← informativos; no son conflictos
  el blueprint ya está instalado (versión 0.1.0-dev, desde 2026-11-27)
  remotos de git: NO EJECUTADO (git no está instalado)

Siguiente: …
```

- Las rutas se muestran **relativas al destino**. Los errores de uso van a stderr, con una línea de ayuda.
- Una sección vacía se imprime con `(0)` y sin lista, para que una prueba o una persona pueda leer los totales.
- **Pendientes** son conflictos o configuraciones que necesitan una decisión humana. **Avisos** son informativos (instalación previa idéntica, revisiones no ejecutadas, origen de la fecha) y no cuentan para la idempotencia.

## 6. Versión y proyecto instalado

### `VERSION` (blueprint)

- Está en la raíz del blueprint y es la **única fuente de verdad** de la versión. Contenido inicial: `0.1.0-dev`. T7 lo cambia a `0.1.0`.
- **Formato válido:** una sola línea con una versión **SemVer 2.0.0** estricta, seguida opcionalmente de un salto de línea final. Se valida con la expresión oficial de semver.org, en ERE de bash (`[[ =~ ]]`), sin dependencias:

  ```
  ^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(-((0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*)(\.(0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*))*))?(\+([0-9A-Za-z-]+(\.[0-9A-Za-z-]+)*))?$
  ```

- **No es válido:**
  - que no exista, esté vacío o tenga solo espacios;
  - un prefijo `v`;
  - espacios o tabuladores alrededor;
  - más de una línea, caracteres de control o `\r\n`;
  - ceros a la izquierda en el núcleo (`01.2.3`) o en un identificador numérico de prerrelease (`1.2.3-01`);
  - identificadores vacíos (`1.2.3-alpha..beta`, `1.2.3-`, `1.2.3+`);
  - versión incompleta (`1.2`).
- **Válidos** (también se prueban): `0.1.0-dev`, `1.0.0-alpha.1`, `1.0.0-0.3.7`, `1.0.0-x-y-z.--`, `1.0.0+build.5` y `1.0.0-rc.1+sha.5114f85`.
- `install.sh` lo lee y lo valida en la fase 2 (§7.1), antes de mirar el destino. Si no es válido: código 1, con un mensaje que dice qué falló sin mostrar el contenido completo, y no se escribe nada.

### Proyecto instalado

```
<destino>/
├── AGENTS.md, CONTRIBUTING.md, CHANGELOG.md, .gitignore*     ← core
├── .github/pull_request_template.md                         ← core
├── docs/…                                                   ← core (docs/contract/ solo con API)
├── CLAUDE.md, .claude/skills/…                              ← adaptador claude
├── .cursor/rules/agents.mdc                                 ← adaptador cursor
├── .github/copilot-instructions.md                          ← adaptador copilot
└── .blueprint/
    ├── version
    ├── tools/  check-changelog.sh, y con API check-contract.sh y contract_diff.py (sin tests)
    └── stack/  ejemplos del stack elegido (solo con --stack)
```

\* `.gitignore` se **crea** si no existe, con el contenido de `core/.gitignore.blueprint` sin los comentarios. Si existe, nunca se toca sin `--update-gitignore`.

Se dejan de instalar `.github/scripts/check-changelog.sh`, `tools/` en la raíz y `.plantilla-stack/`.

### `.blueprint/version`

```
# Generado por install.sh del AI Development Blueprint. No lo edites a mano.
version=0.1.0-dev
installed=2026-11-27
adapters=claude,cursor,copilot
stack=none
api=yes
```

- `version` se copia de `VERSION`. `installed` es la **fecha de la primera instalación** (§7.5): no cambia en las corridas siguientes y coincide con la fecha del ADR 0001 instalado.
- Se escribe **al final**, solo si todo lo demás terminó sin errores. Así, un fallo parcial no deja registrada una instalación completa.

## 7. Comportamiento

### 7.1 Fases

1. **Argumentos.** Se leen y validan. Con error: código 2 y no se toca el sistema de archivos.
2. **Blueprint.** Se lee y valida `VERSION` y se comprueba que existan `core/`, `adapters/` y `tools/`. Con error: código 1 y no se escribe nada.
3. **Destino.** Se valida (§7.2). Con error: código 3 y no se escribe nada. Se determina la fecha de instalación (§7.5).
4. **Plan.** Cada archivo se procesa en una carpeta temporal propia (`mktemp -d` en `$TMPDIR`, fuera del destino): se reemplazan las marcas y se aplica `--no-api`. Después se revisa su ruta (§7.8), se compara con el destino byte a byte (§7.3) y se decide la acción. Se corren las revisiones de RF5. Si queda una marca `{{…}}` sin reemplazar en lo procesado, sale con código 1 antes de escribir.
5. **Escritura**, solo sin `--dry-run`. Justo antes de cada archivo se repite la revisión de ruta de §7.8. Las carpetas se crean de a una, sin `mkdir -p`. El archivo se copia a un temporal creado con `mktemp` en su carpeta de destino y se publica con `ln -T` (enlace duro, sin interpretar el destino como carpeta): falla si el destino ya existe, así que nunca sobrescribe. Después se borra el temporal. `.blueprint/version` va al final.
6. **Resumen** (§5) y código de salida.

Un `trap` borra la carpeta temporal y cualquier archivo temporal propio a medio escribir. Se dispara al salir, con error, con Ctrl-C o con `TERM`.

### 7.2 Validación

**Argumentos** (código 2):
- opción desconocida o repetida;
- falta `--stack` o `--adapters` sin valor;
- faltan o sobran posicionales (con la pista de `--stack` si sobra uno);
- `<nombre>` o `<descripción>` vacíos, solo espacios o con caracteres de control (salto de línea, CR o tabulador);
- `--adapters` vacío o con un adaptador desconocido (el mensaje lista los válidos);
- `--stack` desconocido (el mensaje lista los de `stacks/`).

**Blueprint** (código 1): `VERSION` inexistente, vacío o inválido (§6), o falta `core/`, `adapters/` o `tools/`.

**Destino** (código 3):
- existe y no es una carpeta (es un archivo, o un enlace a un archivo);
- su ruta resuelta (`cd -P`) es la carpeta del blueprint o está dentro de ella;
- existe y no tiene permisos de escritura y ejecución;
- no existe, y su ancestro existente más cercano no es una carpeta con permiso de escritura;
- una carpeta **existente** dentro del destino, donde habría que crear algo, no tiene permiso de escritura (el mensaje dice cuál).

Si el destino no existe, se crea en la fase 5. Con `--dry-run` no se crea.

### 7.3 Acción por archivo

| Situación del destino | Acción | Reporte |
|---|---|---|
| No existe | Se crea | Creado |
| Existe, es un archivo regular y es idéntico byte a byte a lo procesado | Nada | Omitido (idéntico) |
| Existe con contenido distinto | Nada | Pendiente: «ya existe con contenido distinto» |
| Es un enlace simbólico (aunque apunte a algo idéntico) | Nada; no se sigue | Pendiente: «es un enlace simbólico» |
| Es una carpeta | Nada | Pendiente: «la ruta es una carpeta» |
| Un componente de la ruta es un archivo (por ejemplo, `docs` es un archivo) | Nada | Pendiente: «`docs` es un archivo» |
| Un componente de la ruta es un enlace simbólico (por ejemplo, `docs` → carpeta externa) | Nada; no se sigue | Pendiente: «la ruta pasa por un enlace simbólico (`docs`)» (§7.8) |

La comparación es siempre **byte a byte**. El ADR 0001 sale idéntico en las reinstalaciones porque se procesa con la fecha recuperada (§7.5), no porque se tolere una diferencia.

Los archivos copiados conservan los permisos de su origen; por ejemplo, los scripts siguen siendo ejecutables.

### 7.4 Qué no se instala

- **Artefactos temporales:** carpetas `__pycache__/`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/` y `node_modules/`; archivos `*.pyc`, `*.pyo`, `.DS_Store`, `*.swp`, `*~` y `.coverage`.
- `tools/tests/` y `core/.gitignore.blueprint` (este se usa solo para el `.gitignore`).
- `VERSION`: no se copia como archivo; su valor va a `.blueprint/version`.
- Con `--no-api`: `docs/contract/`, `check-contract.sh` y `contract_diff.py`. Además, se borra cada línea marcada `<!-- if:api -->`. Con API, se quita solo la marca.

### 7.5 Marcas y fecha de instalación

**Marcas:**
- `{{PROJECT}}`, `{{DESCRIPTION}}`, `{{DATE}}` y `<!-- if:api -->`.
- Se reemplazan solo en los archivos de texto procesados en la fase 4, nunca en archivos del destino.
- Los valores se escapan para `sed`, incluidos `\`, `&`, `|` y `/`. Un nombre como `A & B / C\D` queda literal.

**Qué fecha se usa** para `{{DATE}}` y para `installed` (P3, revisión final). Se usa la primera de estas tres que se pueda verificar:
1. **`.blueprint/version`:** si existe en el destino, es un archivo regular (no un enlace) y tiene un `installed=AAAA-MM-DD` válido, esa fecha.
2. **ADR recuperable:** si no se pudo usar `.blueprint/version` y existe `docs/adr/0001-adopt-this-methodology.md` (archivo regular, sin enlaces en su ruta), se intenta recuperar su fecha. Se recupera solo si el archivo coincide con la plantilla procesada en todo menos en su campo de fecha. Es decir:
   - tiene el mismo número de líneas;
   - todas las líneas, salvo `- **Fecha:** …`, son iguales byte a byte;
   - esa línea es exactamente `- **Fecha:** AAAA-MM-DD`, con una fecha de calendario válida.

   Si se cumple, se usa esa fecha y se emite el aviso «fecha de instalación recuperada del ADR 0001».
3. **Hoy** (`date +%F`), en cualquier otro caso. Si el ADR existía pero no se pudo verificar, se emite el aviso «no se pudo recuperar la fecha del ADR 0001; se usa la de hoy». El ADR, distinto de lo que se generaría, queda Pendiente como cualquier archivo.

Con esa fecha se procesan **todas** las plantillas, y después se compara byte a byte:
- **Reinstalación con `.blueprint/version`:** el ADR y `.blueprint/version` salen idénticos (Omitidos).
- **Instalación parcial reanudada sin `.blueprint/version`, con un ADR recuperable:** el ADR sale Omitido y `.blueprint/version` se crea con la **misma** fecha, así que quedan coherentes.
- **`.blueprint/version` y ADR con fechas distintas** (por ejemplo, un ADR editado a mano): manda `.blueprint/version` y el ADR queda Pendiente, porque difiere. No se oculta.

**Alcance de la recuperación (R5):**
- solo el campo `- **Fecha:**` de `docs/adr/0001-adopt-this-methodology.md`, fijo en `install.sh`, en una lista de un elemento;
- ningún otro archivo ni otra línea aportan fecha, y ninguno tiene tolerancia en la comparación. Si en el futuro otra plantilla lleva `{{DATE}}`, se procesa con la fecha elegida y se compara byte a byte.

La plantilla del core **no cambia**: `core/docs/adr/0001-adopt-this-methodology.md` conserva su `{{DATE}}` (antes `{{FECHA}}`).

### 7.6 Revisiones de configuración (RF5)

| Revisión | Cuándo | Reporte (en Pendientes) |
|---|---|---|
| `CLAUDE.md` existe y no tiene una línea `@AGENTS.md` | Con el adaptador `claude` | «no importa AGENTS.md» |
| `.gitignore` existe y le faltan líneas de `core/.gitignore.blueprint` | Sin `--update-gitignore` | «faltan N líneas (…); usa --update-gitignore». Con la opción: Modificado, solo se agregan líneas |
| `.github/workflows/*.yml` o `*.yaml` mencionan `CHANGELOG` o `check-changelog` | Siempre | «posible gate duplicado: <archivo>» |
| Un remoto `http(s)` con usuario o token en la URL (`https://algo@…`) | Si el destino es un repo git y git está disponible | «la URL incluye credenciales (no se muestra)». Solo se nombra el remoto |
| `.blueprint/version` existe | Siempre | Si es idéntico al que se generaría: **Aviso** «el blueprint ya está instalado (versión X, desde AAAA-MM-DD)», que no cuenta como conflicto. Si difiere (otra versión u otras opciones): Pendiente, como cualquier archivo |

La salida de git se captura y nunca se imprime. Si git no está instalado, la revisión de remotos queda **NO EJECUTADO** en Avisos, con su motivo, y no bloquea.

### 7.7 Fallos parciales

- Si falla una escritura (disco lleno, permisos que cambiaron a mitad de la corrida), se detiene en el primer error y sale con código 1.
- El resumen muestra lo creado hasta ese momento y el archivo que falló, con el motivo.
- No se escribe `.blueprint/version`.
- Se sugiere volver a correr el mismo comando: lo ya creado sale como **Omitido (idéntico)**. Si es otro día, la fecha se recupera del ADR (§7.5), así que el ADR sale idéntico y `.blueprint/version` se crea con su misma fecha. La segunda corrida completa la instalación.
- **No hay rollback automático:** borrar archivos en el destino es justo lo que el instalador promete no hacer, y la idempotencia cubre la recuperación.

### 7.8 Seguridad de rutas

El destino se resuelve **una sola vez** (`cd -P`; ver §7.2). Llamémoslo *R*. Toda escritura debe quedar físicamente dentro de *R*.

- **Sin enlaces en componentes intermedios.** Para cada archivo se recorre su ruta componente a componente desde *R*. Si algún componente existente es un enlace simbólico (aunque apunte dentro de *R*), el archivo queda Pendiente: «la ruta pasa por un enlace simbólico (`<componente>`)». No se sigue el enlace, no se crea nada a través de él y no se lee nada a través de él. Aplica a todas las rutas, y en especial a `docs/`, `.github/`, `.blueprint/`, `.claude/` y `.cursor/`.
- **El archivo final tampoco se sigue:** si es un enlace, queda Pendiente (§7.3).
- **Comprobación justo antes de escribir.** La ruta física de la carpeta de destino (`cd -P … && pwd -P`) debe ser exactamente *R* más la ruta relativa esperada. Si no coincide (por ejemplo, porque algo cambió entre el plan y la escritura), ese archivo no se escribe y sale con código 1, como un fallo parcial.
- **Creación de carpetas:** de a una, con `mkdir` sin `-p`. Después de crear cada una, se comprueba que sea una carpeta real y no un enlace.
- **Publicación sin sobrescribir:**
  - el temporal se crea con `mktemp` dentro de la carpeta de destino ya verificada, así que tampoco pisa nada;
  - se publica con `ln -T` (`--no-target-directory`). Si el destino existe, como archivo, enlace o carpeta, `ln` falla y no crea nada dentro de una carpeta existente;
  - el error se trata como un Pendiente que apareció a mitad de la corrida: se registra y se borra el temporal.
- **`--update-gitignore`:** solo agrega líneas si `.gitignore` está en *R* y es un archivo regular, no un enlace, con un solo enlace duro (`nlink` = 1, para no modificar un archivo compartido con otra ruta). Si no, el `.gitignore` queda Pendiente con su motivo y no se toca.
- **Lecturas** de las revisiones de §7.6 (`CLAUDE.md`, workflows, `.blueprint/version`, ADR): no siguen enlaces. Un enlace se reporta como Pendiente y no se lee.

## 8. Criterios de aceptación

| # | Dado / cuando / entonces |
|---|---|
| CA1 | Dado un destino que no existe, cuando se instala, entonces se crean el core, los tres adaptadores, `.blueprint/tools/` y `.blueprint/version`, y termina con 0 |
| CA2 | Dado un proyecto existente con archivos propios (algunos con el mismo nombre que los del blueprint), cuando se instala, entonces los checksums de **todos** sus archivos son iguales antes y después, y cada coincidencia distinta aparece en Pendientes con su motivo |
| CA3 | Dado un proyecto donde la primera instalación fue **limpia** (0 pendientes), cuando se repite el mismo comando, entonces sale «Creados (0)», «Modificados (0)» y «Pendientes de revisión (0)», y el árbol queda igual. El aviso «el blueprint ya está instalado» aparece en Avisos y no cuenta como conflicto |
| CA4 | Dado cualquier destino (inexistente, vacío o con archivos), cuando se corre con `--dry-run`, entonces el árbol (rutas, tipos, contenido, permisos y fechas de modificación) queda igual byte a byte, un destino inexistente sigue sin existir, y el resumen coincide con el de la instalación real |
| CA5 | `--help` y `-h` imprimen la interfaz de §5 y terminan con 0 sin escribir nada, aunque haya otros argumentos o `VERSION` no sea válido |
| CA6 | Cada caso de argumentos inválidos de §7.2 termina con 2, con un mensaje en stderr y sin crear el destino |
| CA7 | Un destino que es un archivo, que es o está dentro del blueprint, o que no tiene permisos de escritura (incluida una subcarpeta existente) termina con 3, sin escribir nada |
| CA8 | Con `--adapters codex`, solo se instalan el core y `.blueprint/`, ningún archivo de adaptador, y la salida dice que Codex lee `AGENTS.md`. Con `--adapters claude,cursor`, no se instala `.github/copilot-instructions.md` |
| CA9 | `--stack python-fastapi` deja sus archivos en `.blueprint/stack/`. `--stack inexistente` termina con 2 y lista los stacks disponibles |
| CA10 | `--no-api` y `--sin-api` dan el mismo árbol: sin `docs/contract/`, sin herramientas de contrato y sin líneas con `if:api` |
| CA11 | Las revisiones de §7.6 aparecen en Pendientes. Un remoto `https://usuario:token@…` genera el aviso, y ni la URL, ni el usuario, ni el token aparecen en stdout ni en stderr |
| CA12 | Sin `--update-gitignore`, un `.gitignore` existente queda con el mismo checksum. Con la opción, solo se agregan las líneas que faltan y sale como Modificado |
| CA13 | `.blueprint/version` tiene `version` (igual al contenido de `VERSION`), `installed`, `adapters`, `stack` y `api` con los valores usados. No queda ninguna marca `{{…}}` en el destino. Un nombre con `& / \ |` queda literal |
| CA14 | Funciona con espacios en la ruta del destino y en la del blueprint |
| CA15 | Con `__pycache__/`, `*.pyc` y `.DS_Store` en el blueprint, ninguno aparece en el destino. `tools/tests/` y `VERSION` no se instalan como archivos |
| CA16 | En un destino instalado (repo git temporal, identidad de prueba), `.blueprint/tools/check-changelog.sh` falla con código sin CHANGELOG y pasa con CHANGELOG |
| CA17 | Si una escritura falla a mitad de la corrida, termina con 1, lista lo creado, no escribe `.blueprint/version` y no deja temporales. Una segunda corrida, también en otro día, completa la instalación |
| CA18 | `test_links` pasa sin `TEMPLATE_LINKS`. El `grep` de marcas y rutas heredadas da 0 en `core adapters stacks install.sh` y en un destino instalado, salvo los dos workflows de stack (§13) |
| CA19 | La carpeta temporal de `$TMPDIR` queda vacía después de cada corrida, también con error |
| CA20 | **`VERSION` inválido:** si no existe, está vacío o es inválido según SemVer 2.0.0 (cada caso de §6, incluidos `01.2.3`, `1.2.3-01` y `1.2.3-alpha..beta`), `install.sh` termina con 1, nombra el problema y no crea ni modifica nada en el destino, ni siquiera con `--dry-run`. Cada caso válido de §6 se acepta. El `VERSION` del repo es válido y `install.sh` no contiene la versión como literal |
| CA21 | **Fechas distintas:** dado un proyecto instalado el día D1, cuando se vuelve a instalar el día D2 ≠ D1 (simulado, sin cambiar el reloj del sistema), entonces el ADR 0001 y `.blueprint/version` conservan D1, sus checksums no cambian, salen como Omitidos y el resumen da «Creados (0)», «Modificados (0)» y «Pendientes de revisión (0)». La prueba **demuestra** que la simulación funciona sin exigir que `date` se llame en la reinstalación: D1 ≠ D2; la primera instalación (destino nuevo, D1) dejó D1 y el registro del `date` falso tiene su llamada; y una instalación de control en otro destino nuevo el día D2 deja D2 en el ADR y en `installed`, con su llamada registrada |
| CA22 | **Recuperación sin `.blueprint/version`:** dada una instalación parcial del día D1 (con el ADR 0001 y sin `.blueprint/version`), cuando se reanuda el día D2, entonces el ADR sale Omitido con D1 intacta, `.blueprint/version` se crea con `installed=D1` (fecha coherente con el ADR) y aparece el aviso «fecha recuperada del ADR 0001». Si el ADR tiene cualquier otra diferencia (un carácter en otra línea, una línea de más o de menos, la fecha en otra línea, una fecha inválida o texto extra en la línea de la fecha), no se recupera: se usa D2, aparece el aviso «no se pudo recuperar», y el ADR queda Pendiente con su contenido intacto. Otra plantilla de prueba con `{{DATE}}` no aporta fecha |
| CA23 | **Dependencias mínimas:** con un `PATH` sin `python3` ni `python`, la instalación termina con 0 y da el mismo árbol. Sin `git`, la revisión de remotos queda NO EJECUTADO, con su motivo, y el resto de la instalación termina con 0 |
| CA24 | **Reinstalación con conflictos previos:** dado un proyecto con archivos propios que chocan con el blueprint, cuando se instala dos veces con los mismos argumentos (también en días distintos), entonces la segunda corrida da «Creados (0)» y «Modificados (0)», sus Pendientes son **exactamente** los de la primera (ni uno nuevo), y los checksums de todo el árbol no cambian entre corridas |
| CA25 | **Seguridad de rutas:** con `docs`, `.github` y `.blueprint` como enlaces simbólicos a carpetas **externas** al destino, y con `.gitignore` como enlace a un archivo externo, cuando se instala (también con `--update-gitignore`), entonces nada se escribe a través de ellos. El árbol externo queda igual byte a byte (instantánea), cada archivo afectado queda Pendiente con «pasa por un enlace simbólico», y el resto se instala. Si una ruta donde va un archivo es una **carpeta**, no se crea nada dentro de ella (`ln -T`). Un `.gitignore` con dos enlaces duros no se modifica |

## 9. Plan de implementación y tareas

Cada tarea es un commit en `feature/t3-installer`, con su entrada en el CHANGELOG, y necesita la aprobación del usuario antes de commitear.

| # | Tarea | Criterios |
|---|---|---|
| 3.1 | **Pruebas primero:** `tests/test_install.py` con los criterios CA1-CA25, más la ampliación de `tests/test_links.py` y `tests/test_legacy_markers.py`. Se corren contra el `install.sh` actual y se **registra el rojo**. Los casos que ya pasan se marcan como caracterización, con su motivo | Todos |
| 3.2 | **Contenido del blueprint:** archivo `VERSION` (`0.1.0-dev`), marcas a inglés (`{{FECHA}}` pasa a `{{DATE}}`, sin quitar la fecha), enlace del README de `docs/` como texto, `CONTRIBUTING.md` con `.blueprint/tools/` y se quita `TEMPLATE_LINKS` | CA13, CA18 y CA20 (archivo) |
| 3.3 | **`install.sh`, interfaz:** lectura de opciones, `--help`, validación de argumentos, de `VERSION` (SemVer 2.0.0 estricto) y del destino, y códigos 1, 2 y 3 en la validación | CA5, CA6, CA7, CA9 (parte) y CA20 |
| 3.4 | **`install.sh`, plan y escritura:** carpeta temporal, exclusiones, `--no-api`, adaptadores, stack, seguridad de rutas (§7.8), acción por archivo, `--dry-run`, escritura con `ln -T`, fallo parcial y resumen | CA1-CA4, CA8-CA10, CA14, CA15, CA17, CA19, CA23, CA24 y CA25 |
| 3.5 | **`install.sh`, `.blueprint/`, fecha y revisiones:** `.blueprint/version` y `.blueprint/tools/`, fecha de la primera instalación y su recuperación desde el ADR (solo su campo de fecha), avisos, `.gitignore` y `--update-gitignore` con las protecciones de §7.8, y revisiones de §7.6 | CA11-CA13, CA16, CA21, CA22 y CA25 (`.gitignore`) |
| 3.6 | **Documentación y cierre:** README (instalación), ARCHITECTURE §4 (código 1 y `VERSION`), CHANGELOG (cambio incompatible del stack posicional), plan, spec en **Hecha** y handoff | — |

## 10. Plan de pruebas

- **Dónde:** `tests/test_install.py`, que `./check.sh` corre como obligatorio. Las pruebas del instalador son del blueprint; las de las herramientas siguen en `tools/tests/` (P1).
- **Cómo:** `unittest` y `subprocess`. Cada caso usa una carpeta temporal **con espacios** y un `TMPDIR` propio (para CA19). Los repos git usan la identidad `Test <test@example.invalid>` y no leen la configuración global (`_gitrepo.py`).
- **Instantánea del árbol** para CA2, CA3, CA4, CA21, CA22, CA24 y CA25 (también de las carpetas externas): ruta, tipo, tamaño, SHA-256, modo y `mtime_ns` de cada entrada, incluidas las carpetas.
- **Blueprint de prueba** (CA14, CA15, CA20): copia temporal de `core adapters tools stacks install.sh VERSION` en una ruta con espacios. Según el caso, se le agregan `__pycache__/x.pyc` y `.DS_Store`, o se cambia `VERSION`:
  - **inválidos:** inexistente, vacío, solo espacios, `v0.1.0`, `1.2`, `0.1.0 ` (espacio final), dos líneas, `\r\n`, `01.2.3`, `1.2.3-01`, `1.2.3-alpha..beta`, `1.2.3-` y `1.2.3+`;
  - **válidos:** los de §6.

  El `VERSION` del repo nunca se modifica.
- **Fechas distintas sin tocar el reloj** (CA21, CA22, CA24, R6):
  - un `date` falso, primero en `PATH`, responde a `date +%F` con la fecha que fija la prueba (D1 = `2001-02-03`, D2 = `2002-03-04`). Las dos están lejos de la fecha real, para que no coincidan por casualidad;
  - el falso anota cada llamada en un registro de la prueba y delega cualquier otro uso en el `date` real;
  - **lo que demuestra la simulación:** que D1 ≠ D2, y que dos instalaciones en destinos nuevos (la primera, con D1, y una de control, con D2) dejan cada una su fecha simulada en el ADR y en `installed`, con su llamada en el registro. Si el falso no se usara, quedaría la fecha real y la prueba fallaría;
  - **lo que no se exige:** que `date` se llame en una reinstalación, que puede no necesitarlo porque usa la fecha recuperada;
  - no se agregan variables ni ganchos de prueba a `install.sh`.
- **Fallo parcial** (CA17, CA22): un `ln` falso, primero en `PATH`, que falla en la llamada N. La reanudación se corre con el `date` falso en otra fecha, y se comprueba que `installed` coincide con la fecha del ADR.
- **Enlaces simbólicos** (CA25): carpetas externas en otra carpeta temporal, con archivos señuelo. En el destino, `docs`, `.github` y `.blueprint` apuntan a ellas y `.gitignore` apunta a un archivo externo. Se toma la instantánea de lo externo antes y después, y se verifica que no cambió. Otros dos casos: una carpeta en la ruta de un archivo, y un `.gitignore` con un segundo enlace duro.
- **Sin la versión como constante** (CA20): `install.sh` no contiene el valor de `VERSION` como literal. Además, un blueprint de prueba con `VERSION` = `9.9.9-test` instala `version=9.9.9-test`.
- **Dependencias** (RNF5, CA23): una corrida con un `PATH` sin `python3` ni `python` instala igual, y otra sin `git` deja la revisión de remotos en NO EJECUTADO.
- **Permisos** (CA7): `chmod 555` sobre el destino o una subcarpeta. Si las pruebas corren como root, ese caso queda **OMITIDO** con su motivo (`skipTest`), nunca como aprobado.
- **Privacidad** (CA11): un remoto `https://usuario:token-de-prueba@example.invalid/r.git`. Se comprueba que ni `usuario`, ni `token-de-prueba`, ni la URL aparecen en la salida.
- **Manual, al cerrar:** instalar en una carpeta temporal y leer el `AGENTS.md` resultante (lista de liberación, §6 del plan).

## 11. Casos límite

| Caso | Comportamiento esperado |
|---|---|
| Destino que empieza con `-` | Requiere `--`; sin él, es una opción desconocida (2) |
| Destino que es un enlace simbólico a una carpeta | Se acepta y se instala en la carpeta a la que apunta |
| Destino con caracteres Unicode | Igual que cualquier ruta |
| Nombre con `& / \ | ' " $` y acento grave | Queda literal (CA13) |
| Nombre con salto de línea | 2 |
| Un archivo del destino es un enlace simbólico | Pendiente; no se sigue (§7.3) |
| `docs`, `.github` o `.blueprint` son enlaces simbólicos (a carpetas externas o internas) | Lo que va por ellos queda Pendiente; nada se escribe ni se lee a través de ellos (§7.8, CA25) |
| `.gitignore` es un enlace o tiene varios enlaces duros, con `--update-gitignore` | No se modifica; Pendiente con su motivo (CA25) |
| La ruta de un archivo del blueprint es una carpeta en el destino | Pendiente; `ln -T` no crea nada dentro (CA25) |
| `docs` existe como archivo en el destino | Los archivos de `docs/` quedan pendientes; el resto se instala |
| Segunda corrida otro día | Se usa la fecha de `.blueprint/version`: todo Omitido (CA21) |
| Segunda corrida otro día sin `.blueprint/version` | Si el ADR es recuperable, se usa su fecha: el ADR sale Omitido y `.blueprint/version` se crea con esa fecha (CA22). Si no, se usa la de hoy, con aviso, y el ADR queda Pendiente |
| `.blueprint/version` y el ADR con fechas distintas | Manda `.blueprint/version`; el ADR queda Pendiente (no se oculta la diferencia) |
| Proyecto con conflictos previos, reinstalado | Los mismos Pendientes, ninguno nuevo (CA24) |
| `installed=` inválido en `.blueprint/version` (por ejemplo, `2026-13-40`) | Se ignora para elegir la fecha (se intenta el ADR y, si no, hoy), y `.blueprint/version` queda Pendiente porque su contenido difiere |
| Segunda corrida con otras opciones | Los archivos nuevos se crean y `.blueprint/version` queda pendiente: no hay reaplicación hasta v0.3.0 |
| `VERSION` con `\r\n`, prefijo `v`, espacios, ceros a la izquierda o identificadores vacíos | 1, sin escribir nada (CA20) |
| `--dry-run` con un destino inexistente | No se crea; el resumen lista todo como Creado |
| `--stack` junto con `--no-api` | Se acepta; los ejemplos del stack se copian tal cual (son para revisar a mano) |
| git no instalado | La revisión de remotos queda NO EJECUTADO y el resto sigue |
| `$TMPDIR` sin permisos | 1 antes de escribir: «no se pudo crear la carpeta temporal» |
| Ctrl-C a mitad de la escritura | El `trap` limpia los temporales. Lo creado queda y una segunda corrida completa la instalación |
| Corriendo como root | Los permisos no limitan: CA7 (permisos) queda OMITIDO en las pruebas |

## 12. Resolución de la deuda de T2

| Deuda | Resolución | Criterio |
|---|---|---|
| Enlace `core/docs/README.md → ../README.md` | Pasa a texto sin enlace («el README del repositorio»). Se quita `TEMPLATE_LINKS`. El instalador no crea ni toca el README del destino | CA18 |
| `__pycache__` y otros artefactos | Lista de exclusión de §7.4 | CA15 |
| `check-changelog.sh` en proyectos instalados | Se instala en `.blueprint/tools/`, sin tests. Las pruebas de integración corren en el blueprint contra un destino temporal | CA16 |
| Marcas y rutas heredadas | Marcas en inglés; `.blueprint/tools/` y `.blueprint/stack/` | CA13 y CA18 |

## 13. Riesgos y dependencias con T4

| # | Riesgo o dependencia | Mitigación |
|---|---|---|
| D1 | Los workflows de los stacks (`stacks/*/.github/workflows/ci.yml`) llaman a `.github/scripts/check-changelog.sh` y `tools/check-contract.sh`, que dejan de instalarse | **No son operativos hasta T4**, que los migra a `.blueprint/tools/` y quita sus jobs comunes. Se dice en el README de cada stack y en el plan. La excepción del `grep` lista solo esos dos archivos, y un test la vigila: falla si la ruta vieja aparece en otro archivo **o** si desaparece de uno de los dos, para obligar a quitar la excepción |
| D2 | T4 cambia los estados de `check-changelog.sh` y `check-contract.sh` (NO EJECUTADO sin commit base) | T3 no los cambia. CA16 solo prueba los casos con commit base, que T4 conserva |
| D3 | T4 instala `.github/workflows/quality-gates.yml` | Queda fuera de T3. La acción por archivo de §7.3 ya cubre ese archivo cuando llegue |
| R1 | `sed`, `stat` y `ln` difieren entre GNU y BSD (macOS); `ln -T` es de GNU coreutils | No se usa `sed -i` (se procesa en la carpeta temporal). macOS queda **sin validar** en el README |
| R2 | La reescritura puede romper lo que hoy funciona | Pruebas primero (3.1), más `test_install_smoke` |
| R3 | El código de salida 1 y `VERSION` cambian ARCHITECTURE §4 | Se actualiza en la tarea 3.6 |
| R4 | El stack posicional deja de funcionar | Mensaje con la alternativa y entrada en el CHANGELOG. El blueprint es 0.x y no tiene usuarios externos |
| R5 | Recuperar la fecha del ADR podría ocultar un cambio real | No hay tolerancia en la comparación: la fecha solo se **recupera** del campo `- **Fecha:**` del ADR 0001, y solo si el resto coincide byte a byte con la plantilla. Después, toda comparación es byte a byte. CA22 prueba cada tipo de diferencia, y que otra plantilla con `{{DATE}}` no aporta fecha |
| R6 | El `date` falso podría no usarse y la prueba pasaría en falso | Dos instalaciones en destinos nuevos (D1 y control D2) deben dejar su fecha simulada y su llamada en el registro, con D1 ≠ D2. No se exige que `date` se llame en la reinstalación (CA21) |
| R7 | Un `VERSION` válido pero desactualizado respecto del CHANGELOG | `VERSION` es la única fuente de verdad. En **T7** se verifica que coincide con la versión publicada en `CHANGELOG.md` (criterio agregado a T7 en el plan) |
| R8 | Carrera entre la revisión de la ruta y la escritura (alguien cambia el destino mientras se instala) | Se revisa justo antes de cada archivo, el temporal se crea con `mktemp` y se publica con `ln -T`, que nunca sobrescribe. El riesgo residual frente a un proceso concurrente malicioso queda fuera de alcance y documentado |

## 14. Decisiones del usuario (2026-11-27)

- **P1. Ubicación de las pruebas:** `tests/test_install.py`. Las pruebas del instalador son del blueprint; las de las herramientas siguen en `tools/tests/`.
- **P2. Fuente de la versión:** el archivo `VERSION` en la raíz, con `0.1.0-dev`, es la única fuente de verdad. `install.sh` lo lee y lo valida antes de modificar el destino y no duplica la versión como constante. La versión instalada va a `.blueprint/version`. T7 cambia `VERSION` a `0.1.0`. Hay pruebas para `VERSION` inexistente, vacío e inválido.
- **P3. Fecha del ADR:** no hay excepciones a la idempotencia entre días. Se conserva la fecha de la primera instalación, y las instalaciones posteriores no modifican el ADR ni dan falsos conflictos por la fecha. Hay una prueba con fechas distintas que no cambia el reloj del sistema. La fecha **no** se quita de la plantilla (T5).
- **Riesgos (revisión del 2026-11-27):**
  - R5: la tolerancia se limita exclusivamente al campo de fecha del ADR, y cualquier otra diferencia se detecta;
  - R6: las pruebas demuestran que se simulan dos fechas distintas;
  - R7: `VERSION` es la única fuente de verdad, y T7 verifica su coherencia con `CHANGELOG.md`.
- **Revisión final (aprobada con ajustes):**
  1. **Seguridad de rutas:** no seguir enlaces simbólicos en componentes intermedios, que toda escritura quede dentro del destino resuelto (en especial `docs/`, `.github/` y `.blueprint/`), y que `ln` no sobrescriba ni use una carpeta existente como destino. Lo mismo para `--update-gitignore`, con pruebas de enlaces a carpetas externas (§7.8, RF13, CA25).
  2. **`VERSION`:** SemVer 2.0.0 estricto, con `01.2.3`, `1.2.3-01` y `1.2.3-alpha..beta` como inválidos y sin dependencias nuevas (§6, CA20).
  3. **Idempotencia:** sin archivos nuevos ni modificados y sin conflictos nuevos; 0 pendientes si la primera fue limpia; los conflictos previos pueden seguir; los avisos no cuentan. Hay una prueba de reinstalación con conflictos previos (RNF1, CA3, CA24).
  4. **Recuperación de instalaciones parciales:** sin `.blueprint/version`, la fecha se recupera del ADR solo si coincide con la plantilla salvo por su campo de fecha válido; si no, se usa hoy, con aviso. La fecha queda coherente entre el ADR y `.blueprint/version` (§7.5, CA22).
  5. **Pruebas de fechas:** no se exige que `date` se llame en una reinstalación. Se mantienen D1 y D2, el registro de llamadas y la instalación de control (CA21, R6).

## 15. Trazabilidad

| Requisito | Criterios | Pruebas propuestas (`tests/test_install.py`, salvo que se indique) |
|---|---|---|
| RF1 No sobrescribe (F1) | CA1, CA2, CA12 | `test_destino_inexistente_instala_todo`, `test_proyecto_existente_checksums_iguales`, `test_conflictos_listados_con_motivo`, `test_gitignore_sin_opcion_no_cambia` |
| RF2 `--help`, `--dry-run` (F2) | CA4, CA5 | `test_help_termina_en_0_sin_escribir` (también con `VERSION` inválido), `test_dry_run_no_modifica_destino` (inexistente, vacío y con archivos), `test_dry_run_mismo_resumen_que_real` |
| RF3 Validación previa (F2, P2) | CA6, CA7, CA9, CA20 | `test_argumentos_invalidos_codigo_2` (un subtest por caso de §7.2), `test_destino_invalido_codigo_3` (archivo, blueprint, dentro del blueprint), `test_sin_permisos_codigo_3`, `test_subcarpeta_sin_permisos_codigo_3`, `test_stack_inexistente_codigo_2`, `test_version_invalida_codigo_1_sin_escribir` (un subtest por caso inválido de §6, también con `--dry-run`), `test_version_valida_semver` (un subtest por caso válido) |
| RF4 Resumen y estados (F3) | CA2, CA3, CA12, CA24 | `test_conflictos_listados_con_motivo`, `test_enlace_simbolico_queda_pendiente`, `test_componente_archivo_queda_pendiente`, `test_segunda_corrida_idempotente`, `test_avisos_no_cuentan_como_pendientes`, `test_update_gitignore_solo_agrega` |
| RF5 Configuraciones existentes (F4) | CA11 | `test_claude_md_sin_import_pendiente`, `test_ci_con_changelog_pendiente`, `test_remoto_con_credenciales_no_se_muestra`, `test_blueprint_version_previo_identico_es_aviso`, `test_blueprint_version_previo_distinto_pendiente`, `test_sin_git_revision_no_ejecutada` |
| RF6 Adaptadores y Codex (F5) | CA8 | `test_adapters_codex_solo_core`, `test_adapters_subconjunto`, `test_adapters_desconocido_codigo_2` |
| RF7 Stack (F6) | CA9 | `test_stack_en_blueprint_stack`, `test_stack_inexistente_codigo_2` |
| RF8 `--no-api`, `--sin-api` (F7) | CA10 | `test_no_api_sin_contrato`, `test_sin_api_es_alias` |
| RF9 `.blueprint/version` desde `VERSION` (F8, P2) | CA13, CA17, CA20 | `test_version_con_opciones`, `test_version_sale_del_archivo_version` (`9.9.9-test`), `test_install_sh_sin_version_literal`, `test_version_del_repo_es_valida`, `test_fallo_parcial_sin_version` |
| RF10 Sin artefactos temporales | CA15 | `test_no_instala_artefactos_temporales`, `test_no_instala_tests_de_tools` |
| RF11 `.blueprint/tools/` funciona | CA16 | `test_check_changelog_funciona_instalado` |
| RF12 Fecha de la primera instalación y su recuperación (P3, R5, R6) | CA21, CA22 | `test_reinstalar_otro_dia_conserva_fecha` (D1, D2 y control en destinos nuevos, con registro), `test_reanudar_parcial_otro_dia_recupera_fecha_del_adr` (`installed` = fecha del ADR), `test_adr_no_recuperable_usa_hoy_y_queda_pendiente` (un subtest por tipo de diferencia), `test_fecha_fuera_de_su_campo_no_se_recupera`, `test_otra_plantilla_con_date_no_aporta_fecha`, `test_version_y_adr_con_fechas_distintas_adr_pendiente`, `test_installed_invalido_queda_pendiente` |
| RF13 Seguridad de rutas (revisión final) | CA25 | `test_enlace_en_docs_github_blueprint_no_se_sigue` (instantánea de las carpetas externas), `test_update_gitignore_no_sigue_enlace`, `test_update_gitignore_con_enlace_duro_no_modifica`, `test_carpeta_en_ruta_de_archivo_no_recibe_nada` |
| RNF1 Idempotente en cualquier día (N2, P3, revisión final) | CA3, CA21, CA24 | `test_segunda_corrida_idempotente`, `test_reinstalar_otro_dia_conserva_fecha`, `test_reinstalar_con_conflictos_previos_mismos_pendientes` (mismo día y otro día), `test_avisos_no_cuentan_como_pendientes` |
| RNF2 Espacios (N3) | CA14 | `test_blueprint_y_destino_con_espacios`; `tests/test_install_smoke.py` |
| RNF3 Sin datos sensibles (N4) | CA11 | `test_remoto_con_credenciales_no_se_muestra` |
| RNF4 Checksums | CA2, CA21, CA24, CA25 | `test_proyecto_existente_checksums_iguales`, `test_reinstalar_otro_dia_conserva_fecha`, `test_reinstalar_con_conflictos_previos_mismos_pendientes`, `test_enlace_en_docs_github_blueprint_no_se_sigue` |
| RNF5 Dependencias mínimas (N1) | CA23 | `test_sin_git_revision_no_ejecutada` (git opcional), `test_instala_sin_python_en_path` (un `PATH` sin `python3` ni `python`) |
| RNF6 Sin efectos fuera del destino | CA4, CA19 | `test_dry_run_no_modifica_destino`, `test_tmpdir_queda_limpio` (también con error) |
| Fallos parciales | CA17, CA22 | `test_fallo_parcial_codigo_1_y_reanudable` (reanuda en otra fecha, con la fecha coherente) |
| Marcas sin reemplazar | CA13 | `test_sin_marcas_en_destino`, `test_nombre_con_caracteres_especiales` |
| Deuda de T2 | CA15, CA16, CA18 | `tests/test_links.py` (sin excepciones), `tests/test_legacy_markers.py` (`grep` con excepción vigilada, D1) |
