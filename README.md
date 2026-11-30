# GlucoTrazo · preparación del despliegue Railway

Repositorio del **Prompt 11**, independiente de los servicios y de `glucotrazo-local`. Contiene la guía operativa, configuración propuesta para cada servicio y verificación remota. El equipo realiza los cambios y los despliegues en Railway siguiendo [la guía completa](docs/railway.md).

**Estado:** despliegue preparado, no ejecutado. Las URLs de API y web, la operación real Telegram y sus evidencias están pendientes. La integración anterior aprobó herramientas y agentes falsos; falta validar el sistema con los servicios reales. No se crearon servicios ni se consumieron recursos en Railway durante esta preparación.

## Entregables

- [Guía Railway](docs/railway.md): proyecto, PostgreSQL, variables, red, dominios, orden de despliegue, demo, costos, cierre y ensayo sin LLM.
- [Ocho configuraciones](docs/railway-json): cada responsable revisa y copia la de su repo como `railway.json`; no son ocho aplicaciones contenidas aquí.
- [Plantilla de variables por servicio](docs/railway.env.example), sin claves reales.
- [Verificador remoto](scripts/verificar_remoto.sh) con credenciales por entorno y [tabla de evidencias](evidencias/EVIDENCIAS.md).
- [Inventario de dominios de ejemplo](docs/dominios.example.json): revisión declarada del panel, sin acceso a la cuenta Railway.
- [Validación de la preparación](evidencias/VALIDACION.md) y CI, independientes de la verificación del despliegue real.

## Validar este paquete

Python 3.11+ (recomendado 3.12), Bash y ShellCheck para lint. En Linux/WSL:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python scripts/validar_configuraciones.py
python -m unittest discover -s tests -v
bash -n scripts/verificar_remoto.sh
shellcheck -S warning scripts/verificar_remoto.sh
```

En PowerShell, usar `.\.venv\Scripts\python.exe` tras crear el entorno con `python -m venv .venv`; ejecutar Bash y ShellCheck mediante WSL o las herramientas disponibles. La copia del esquema oficial queda fijada por hash para que la validación pueda repetirse sin consultar Railway. Las pruebas HTTP usan únicamente localhost y archivos temporales; **no son pruebas de GlucoTrazo desplegado**.

## Despliegue en Railway

Seguir [docs/railway.md](docs/railway.md). Todos los servicios viven en el mismo proyecto y entorno; solo API y web tienen dominio público. El bot es un worker polling con una sola réplica. Este repo no tiene Dockerfile ni servicio propio.

| Recurso público | URL |
|---|---|
| API | Pendiente del equipo |
| Portal web | Pendiente del equipo |

Para la verificación real, exportar `API_PUBLICA`, `WEB_PUBLICA`, `PRUEBA_EMAIL`, `PRUEBA_PASSWORD` e `INVENTARIO_DOMINIOS` como explica la guía y ejecutar `bash scripts/verificar_remoto.sh`. Sale en 1 si hay errores o evidencia incompleta. No pasar contraseñas por argumentos ni persistirlas en Git. La operación Telegram → web y el trazado se registran manualmente después.

Para mantener una portada común, se incluye [el bloque propuesto para el README de integración](docs/README-integracion.propuesto.md). No se modificaron los repositorios de otros servicios ni el repositorio local existente. El equipo puede copiar la guía y el verificador dentro de `glucotrazo-local` si desea el layout original del prompt; el script resuelve sus evidencias respecto de su propia carpeta raíz.

GlucoTrazo no entrega consejo médico. Ante dudas o valores fuera de lo habitual, consulten a su equipo de salud.
