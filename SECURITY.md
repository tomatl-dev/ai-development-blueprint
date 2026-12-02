# Seguridad

El blueprint incluye guardas de seguridad: el gate de secretos con Gitleaks, los hooks que protegen `.env` y el instalador que revisa remotos con credenciales. Un fallo en ellos puede dejar pasar un secreto en los proyectos que lo usan, así que se atiende primero.

## Reportar una vulnerabilidad

**No abras un issue público.** Usa el reporte privado de GitHub: pestaña **Security** del repo → **Report a vulnerability**. Solo lo ven quienes mantienen el repo.

Incluye:
- qué componente falla (`tools/check-secrets.sh`, `adapters/claude/.claude/hooks/protect-env.py`, `install.sh`…) y en qué versión (`VERSION`);
- cómo reproducirlo, con datos inventados: **nunca pegues un secreto real**, ni siquiera uno ya revocado;
- qué esperabas y qué pasó.

## Qué esperar

- Acuse de recibo en un plazo de 7 días.
- Si se confirma, la corrección sale en una versión nueva y el CHANGELOG la anota en **Seguridad**, con crédito para quien la reportó si así lo quiere.

## Versiones con soporte

Solo la versión más reciente publicada en [Releases](https://github.com/tomatl-dev/ai-development-blueprint/releases). Mientras el blueprint esté en `0.x`, una corrección no se lleva a versiones anteriores.

## Fuera de alcance

- Vulnerabilidades de Gitleaks, actionlint, ShellCheck o de las acciones de GitHub: repórtalas en sus proyectos. Aquí sí cuenta si el blueprint las usa mal o fija una versión con un problema conocido.
- Secretos en un proyecto que instaló el blueprint: eso es de ese proyecto.
