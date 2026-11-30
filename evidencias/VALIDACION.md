# Validación de la preparación

Fecha: 30-11-2026, Chile. Entorno: local. Este documento no certifica un despliegue Railway.

Comprobaciones ejecutadas en Windows con Python 3.11. ShellCheck 0.10.0 se ejecutó en un contenedor de análisis con montaje de solo lectura. Las pruebas localhost requieren permiso de red local fuera del sandbox; al repetirlas con ese permiso, las seis aprobaron.

| Comprobación | Resultado | Alcance |
|---|---|---|
| JSON de ocho servicios contra esquema oficial | Aprobado, ocho archivos | `python scripts/validar_configuraciones.py`; snapshot y SHA256 verificados |
| Sintaxis Bash y ShellCheck | Aprobado, sin advertencias | `bash -n` y `shellcheck -S warning` del wrapper |
| Ensayos HTTP locales del verificador | Seis aprobados | Caso correcto, permisos admin abiertos, inventario incompleto, TCP público, redirect rechazado y URLs inseguras; sin credenciales en evidencia |
| Búsqueda de posibles secretos | Sin coincidencias | Archivos versionados de este paquete; repetir antes de publicar cambios |
| Dockerfiles de servicios reales | Pendiente | Repositorios no disponibles públicamente al preparar esta entrega |
| Verificación remota contra URLs reales | Pendiente | El equipo debe desplegar y completar variables |
| Telegram → bitácora pública | Pendiente | Operación manual |

Fuentes verificadas: documentación oficial Railway sobre configuración como código, variables, Dockerfiles, red privada, CLI y precios. Los enlaces y la fecha de consulta se incluyen en `docs/railway.md`. El snapshot del esquema y su hash están en `docs/schema/`.

Repositorios existentes consultados sin modificar: `glucotrazo-local` en `e283eddf0cefabc2beb056e9d7436f2f17c89ee1` y `glucotrazo-shared` en `bce63ece10cd4f910405e90ae7a10f91a3327949`. No se ejecutaron `railway init`, `up`, `down` ni llamadas autenticadas a Railway. La publicación de este paquete en GitHub no equivale a desplegar la aplicación.
