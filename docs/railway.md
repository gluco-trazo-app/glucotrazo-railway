# GlucoTrazo · despliegue en Railway

Guía preparada el **30 de noviembre de 2026 (Chile)**. El equipo ejecuta los pasos en Railway; este repositorio no crea infraestructura ni pide tokens de plataforma. Las URLs públicas y evidencias permanecen pendientes hasta un despliegue real.

## 1. Requisitos y estado previo

Cuenta Railway con permiso sobre el workspace, acceso GitHub a los repos del equipo, Dockerfiles funcionales y pruebas locales aprobadas desde clon limpio. Repos en la organización `gluco-trazo-app`, con shared público e instalable por `v0.1.0`. El proyecto completo necesita ocho servicios, nueve con predicción.

Al preparar esta entrega solo se encontraron públicamente `glucotrazo-shared` y `glucotrazo-local`. La integración local previa aprobó configuración y falsos; **el flujo completo no está validado**. No iniciar el despliegue final hasta tener API, agentes, bot y portal reales y sus pruebas locales.

En el workspace local:

```bash
cd ../glucotrazo-local
git switch codex/integracion-local
bash scripts/verificar_versiones.sh
# Añadir --prediccion si se desplegará ese servicio.
```

Revisar en cada repo desplegable: Dockerfile presente, instalación de shared por el mismo tag, `git`/certificados para pip desde GitHub, uso de `HOST`/`PORT`, y rutas de salud. Las migraciones no deben ejecutarse durante el build porque necesitan conexión privada en runtime. No se modifican esos repos desde este paquete: los JSON son propuestas para que cada responsable las incorpore.

CLI opcional, ejecutada por el equipo:

```bash
npm i -g @railway/cli
railway --version
railway login
```

Registrar la versión utilizada y consultar `railway <comando> --help` si cambian las opciones. Fuentes verificadas: [login](https://docs.railway.com/cli/login), [init](https://docs.railway.com/cli/init), [link](https://docs.railway.com/cli/link), [up](https://docs.railway.com/cli/up), [logs](https://docs.railway.com/cli/logs), [down](https://docs.railway.com/cli/down) y [variable](https://docs.railway.com/cli/variable). `railway variables` es alias de `railway variable`; no guardar su salida porque puede contener secretos.

## 2. Crear el proyecto

En Railway, New Project → Empty Project, nombre `glucotrazo`, entorno `production`. Mantener todos los servicios en ese proyecto/entorno y preferentemente en una región común. Alternativa CLI desde una carpeta de trabajo del equipo: `railway init --name glucotrazo`.

Crear inicialmente los servicios vacíos que se referencian mutuamente, incluyendo `api` y `web`. Esto permite configurar los nombres, las referencias y posteriormente sus dominios sin un ciclo de arranques. Si conectar un repo dispara un build antes de completar variables, no considerar ese primer intento como la versión final; completar la configuración y volver a desplegar.

## 3. Agregar PostgreSQL

New → Database → PostgreSQL, nombre exacto `Postgres`. Verificar volumen persistente, credenciales generadas por Railway y referencia privada `Postgres.DATABASE_URL`. Eliminar cualquier TCP Proxy público que la plantilla haya creado; no se requiere acceso público a la base. No copiar contraseñas a Git.

La API usa `DATABASE_URL=${{Postgres.DATABASE_URL}}`. Debe normalizar `postgres://` o `postgresql://` al driver SQLAlchemy que implemente (la guía local espera psycopg). Confirmarlo en el código API antes del primer despliegue; no sustituirlo por `DATABASE_PUBLIC_URL` para sortear una incompatibilidad.

## 4. Variables compartidas

Project Settings → Shared Variables → entorno production. Crear cada secreto con un valor distinto: `python -c "import secrets; print(secrets.token_urlsafe(32))"`, ejecutado por el equipo en un entorno privado. No conservar capturas de esa salida. Las claves de proveedor se obtienen de sus cuentas, no se generan con ese comando.

| Variables compartidas | Servicios que las reciben |
|---|---|
| JWT_SECRET | api |
| API_TOKEN_TELEGRAM | api, telegram |
| API_TOKEN_ORQUESTADOR | api, orquestador |
| API_TOKEN_ANALISTA | api, analista |
| A2A_TOKEN_TELEGRAM | telegram, orquestador |
| A2A_TOKEN_ORQUESTADOR | orquestador, comidas, glucosa, analista |
| PREDICCION_TOKEN | api y prediccion si se usa |
| DEEPSEEK_API_KEY, DEEPSEEK_MODEL | Los cuatro agentes |

Una referencia compartida usa `${{shared.VARIABLE}}`; otra de servicio usa `${{servicio.VARIABLE}}`; una propia, `${{VARIABLE}}`. Asociar únicamente las necesarias en cada servicio. Confirmar referencias resueltas en el panel. Fuente: [variables Railway](https://docs.railway.com/variables).

## 5. Fuentes y configuración por servicio

Conectar cada servicio con su repositorio GitHub y una rama aprobada del equipo. Orden de arranque final: API → comidas/glucosa/analista → orquestador → Telegram → web. Railway no interpreta `depends_on` de este repositorio: el equipo espera salud antes de avanzar. Predicción se añade antes de activar su URL en API.

| Servicio | Repo de gluco-trazo-app | Puerto | Healthcheck | Público |
|---|---|---|---|---|
| api | glucotrazo-api | 8000 | /api/v1/health | Sí |
| comidas | agente-comidas | 8002 | /health | No |
| glucosa | agente-glucosa | 8003 | /health | No |
| analista | agente-analista | 8004 | /health | No |
| orquestador | agente-orquestador | 8001 | /health | No |
| telegram | glucotrazo-telegram | — | Sin HTTP; latido de aplicación | No |
| web | glucotrazo-web | 8080 | /health | Sí |
| prediccion | glucotrazo-prediccion, opcional | 8005 | /health | No |

Cada responsable copia `docs/railway-json/<repo>.railway.json` de este paquete como **`railway.json` en la raíz de su propio repo**, lo revisa y lo incorpora por el procedimiento del equipo. No copiar todos los archivos a la raíz de un solo servicio. Este repo de documentación no se despliega como aplicación.

Los ocho JSON usan el builder `DOCKERFILE`, `Dockerfile` raíz y reinicio `ON_FAILURE` (máximo tres reintentos). Telegram fija una réplica, desactiva suspensión y omite healthcheck HTTP. `overlapSeconds=0` reduce solapamiento, pero para evitar dos procesos polling durante una actualización el equipo debe detener primero el despliegue anterior del bot y luego desplegar el nuevo; mantener un único bot de producción y una sola región/réplica.

Los JSON se validan contra [el esquema oficial](https://railway.com/railway.schema.json), snapshot local con SHA256 en [schema/ORIGEN.md](schema/ORIGEN.md). La configuración en código prevalece sobre el panel; no define los dominios ni las variables de servicio. Fuente: [configuración como código](https://docs.railway.com/config-as-code/reference).

## 6. Variables por servicio

La plantilla completa [railway.env.example](railway.env.example) contiene todos los bloques. Es documental: **copiar solo el bloque correspondiente**, nunca cargarla entera como un `.env` global. Los valores secretos ficticios se reemplazan únicamente en Railway.

### api

| Variable | Valor |
|---|---|
| DATABASE_URL | `${{Postgres.DATABASE_URL}}` |
| JWT_SECRET | `${{shared.JWT_SECRET}}` |
| API_TOKEN_TELEGRAM / API_TOKEN_ORQUESTADOR / API_TOKEN_ANALISTA | Referencia a su variable `shared` homónima |
| ADMIN_EMAIL | `admin@ejemplo.cl`, cuenta ficticia de evaluación |
| ADMIN_PASSWORD | Secreto nuevo exclusivo de Railway |
| SEED_PASSWORD | Secreto nuevo para las cuentas ficticias, distinto del local |
| SEED_ON_START | `1` primer arranque; luego `0` |
| WEB_URL | `https://${{web.RAILWAY_PUBLIC_DOMAIN}}` |
| PREDICCION_URL | Vacío; opcional `http://${{prediccion.RAILWAY_PRIVATE_DOMAIN}}:8005` |
| PREDICCION_TOKEN | `${{shared.PREDICCION_TOKEN}}` |
| JWT_TTL_MIN / CODIGO_TTL_MIN | `120` / `10` |
| HOST / PORT / LOG_LEVEL | `::` / `8000` / `INFO` |

### orquestador

| Variable | Valor |
|---|---|
| A2A_TOKEN_TELEGRAM / A2A_TOKEN_ORQUESTADOR / API_TOKEN_ORQUESTADOR | Referencia `shared` homónima |
| DEEPSEEK_API_KEY / DEEPSEEK_MODEL | Referencia `shared` homónima; modelo confirmado en la cuenta |
| URL_COMIDAS | `http://${{comidas.RAILWAY_PRIVATE_DOMAIN}}:8002` |
| URL_GLUCOSA | `http://${{glucosa.RAILWAY_PRIVATE_DOMAIN}}:8003` |
| URL_ANALISTA | `http://${{analista.RAILWAY_PRIVATE_DOMAIN}}:8004` |
| API_URL | `http://${{api.RAILWAY_PRIVATE_DOMAIN}}:8000/api/v1` |
| AGENT_URL | `http://${{RAILWAY_PRIVATE_DOMAIN}}:8001` |
| HOST / PORT / LOG_LEVEL | `::` / `8001` / `INFO` |

### comidas

| Variable | Valor |
|---|---|
| A2A_TOKEN_ORQUESTADOR / DEEPSEEK_API_KEY / DEEPSEEK_MODEL | Referencia `shared` homónima |
| AGENT_URL | `http://${{RAILWAY_PRIVATE_DOMAIN}}:8002` |
| HOST / PORT / LOG_LEVEL | `::` / `8002` / `INFO` |

### glucosa

| Variable | Valor |
|---|---|
| A2A_TOKEN_ORQUESTADOR / DEEPSEEK_API_KEY / DEEPSEEK_MODEL | Referencia `shared` homónima |
| GLUCOSA_CRITICA_BAJA / GLUCOSA_CRITICA_ALTA | `70` / `300` |
| AGENT_URL | `http://${{RAILWAY_PRIVATE_DOMAIN}}:8003` |
| HOST / PORT / LOG_LEVEL | `::` / `8003` / `INFO` |

### analista

| Variable | Valor |
|---|---|
| A2A_TOKEN_ORQUESTADOR / API_TOKEN_ANALISTA / DEEPSEEK_API_KEY / DEEPSEEK_MODEL | Referencia `shared` homónima |
| API_URL | `http://${{api.RAILWAY_PRIVATE_DOMAIN}}:8000/api/v1` |
| AGENT_URL | `http://${{RAILWAY_PRIVATE_DOMAIN}}:8004` |
| HOST / PORT / LOG_LEVEL | `::` / `8004` / `INFO` |

### telegram

| Variable | Valor |
|---|---|
| TELEGRAM_BOT_TOKEN | Bot exclusivo de producción; no usarlo en local |
| OPENAI_API_KEY / WHISPER_MODEL | Clave de transcripción / `whisper-1` |
| API_TOKEN_TELEGRAM / A2A_TOKEN_TELEGRAM | Referencia `shared` homónima |
| API_URL | `http://${{api.RAILWAY_PRIVATE_DOMAIN}}:8000/api/v1` |
| URL_ORQUESTADOR | `http://${{orquestador.RAILWAY_PRIVATE_DOMAIN}}:8001` |
| MODO / AUDIO_MAX_S / RATE_LIMIT_POR_MINUTO / LOG_LEVEL | `polling` / `60` / `10` / `INFO` |

### web

| Variable | Valor |
|---|---|
| VITE_API_URL | `https://${{api.RAILWAY_PUBLIC_DOMAIN}}/api/v1`, durante BUILD |
| API_ORIGIN | `https://${{api.RAILWAY_PUBLIC_DOMAIN}}`, origen público para CSP |
| PORT | `8080` |

El Dockerfile debe declarar `ARG VITE_API_URL` en la etapa Node antes de `npm run build`; no basta con establecerlo después de construir. Al cambiar esa URL, reconstruir web. El navegador no puede usar `*.railway.internal`. No compartir JWT_SECRET, tokens de servicio ni claves privadas con web. Fuente: [variables en Dockerfile](https://docs.railway.com/builds/dockerfiles).

### prediccion (opcional)

| Variable | Valor |
|---|---|
| PREDICCION_TOKEN | `${{shared.PREDICCION_TOKEN}}` |
| HOST / PORT / LOG_LEVEL | `::` / `8005` / `INFO` |

### Bind y red privada

Servicios Python: escuchar en `HOST=::` y su `PORT`, verificando en el Dockerfile que se expanden las variables. En entornos creados después del 16-10-2025 el DNS privado dispone de IPv4 e IPv6; los antiguos pueden ser solo IPv6. `::` mantiene compatibilidad con estos últimos. Nginx del portal debe ofrecer el puerto configurado para el proxy público; revisar su plantilla al disponer del repo. Fuente: [funcionamiento de la red privada](https://docs.railway.com/networking/private-networking/how-it-works).

## 7. Dominios y referencias públicas

En Settings → Networking de `api` y `web`, generar dominio Railway y dirigirlo al puerto de la tabla. **No generar dominios, custom domains ni TCP proxies en agentes, bot, predicción o base.** Si ya existen, el equipo los retira antes de evaluar privacidad.

Con los dos dominios disponibles, confirmar referencias de `WEB_URL`, `VITE_API_URL` y `API_ORIGIN`. La API debe autorizar por CORS exactamente el origen HTTPS de web. Reconstruir web después de resolver su URL API; no dejar dominios de ejemplo ni comodines en CORS.

URLs reales: **pendientes**. Anotarlas en el README y en las evidencias cuando existan.

## 8. Primer despliegue y seed

El equipo despliega primero API. Su Dockerfile debe ejecutar migraciones al arrancar, luego el seed idempotente solo cuando `SEED_ON_START=1`, y finalmente iniciar el servidor. Esperar `/api/v1/health` con base sana. Confirmar cuentas ficticias de Carolina y otra familia. Cambiar `SEED_ON_START=0` y aplicar el cambio.

Continuar con especialistas y orquestador; comprobar salud y errores de autenticación. Iniciar el worker Telegram con una sola réplica y su bot exclusivo. Desplegar web reconstruida con la URL pública API. Agregar predicción solo si ya funciona; si no, conservar su URL vacía.

Alternativa CLI, **desde el repo del servicio** y con su `railway.json` revisado:

```bash
railway link --project glucotrazo --environment production --service api
railway up
```

Repetir seleccionando el servicio correcto. No ejecutar `railway up` desde este repositorio: contiene documentación y configuraciones propuestas, no el código de los servicios.

## 9. Verificación remota

Usar Bash con Python 3.11+ y base de zonas horarias (incluida en Linux/WSL; en Windows puede instalarse `tzdata`). El verificador no requiere CLI ni token Railway. Configurar URLs reales y credenciales de una cuenta ficticia **de rol usuario**, no del administrador.

En el panel revisar todos los servicios y copiar [dominios.example.json](dominios.example.json) como `dominios.local.json`. Reemplazar los dominios de ejemplo, `revisado_en` por fecha ISO8601 con zona, `evidencia_panel` por referencia de una captura sin secretos y `entorno` por el real. Incluir todos los servicios y sus listas reales de dominios públicos y TCP proxies; añadir `prediccion` si existe. El verificador exige revisión de menos de 24 horas y solo permite API/web públicas. Rechaza el ejemplo sin completar.

Ese inventario **es declarado por el equipo**, no una consulta autenticada al control de Railway. Su hash queda en evidencias para identificar la versión revisada. No se puede demostrar ausencia de exposición adivinando subdominios ni con un DNS inexistente; la captura del panel completa esa evidencia.

```bash
export API_PUBLICA='https://DOMINIO-REAL-API'
export WEB_PUBLICA='https://DOMINIO-REAL-WEB'
export PRUEBA_EMAIL='carolina@ejemplo.cl'
read -r -s -p 'Contraseña de prueba: ' PRUEBA_PASSWORD; echo
export PRUEBA_PASSWORD
export INVENTARIO_DOMINIOS="$PWD/dominios.local.json"
bash scripts/verificar_remoto.sh
unset PRUEBA_PASSWORD
```

No escribir la contraseña como argumento ni guardarla en `.env.example`. No ejecutar con `bash -x`. El verificador exige HTTPS, valida TLS, no sigue redirecciones, no guarda JWT ni cuerpos de respuesta y nunca imprime credenciales. Acepta `API_PUBLICA` con o sin `/api/v1`. `EVIDENCIAS` puede apuntar al archivo del repositorio `glucotrazo-local` para centralizar la pauta sin duplicar resultados.

Comprueba API y base, web, CORS, login, bitácora propia, 401 sin token, 403 sin rol y rechazo de escrituras con JWT personal. El POST usa una comida ficticia válida para evitar confundir una validación 422 con autorización. Si el servidor acepta el POST, la prueba falla y el equipo debe revisar ese registro ficticio; no se declara acceso protegido. Cada fallo devuelve código 1. Un resultado HTTP correcto no certifica agentes ni audio.

## 10. Operación real manual

Vincular a Carolina desde el portal con un código vigente y el bot de producción. Enviar «almorcé cazuela», después una nota de voz y la medición «glucosa 182 antes de dormir». Confirmar registros y resumen con aviso médico en web pública, con hora/fecha de Santiago. Capturar resultados depurados y registrar el `trace_id`.

Repetir el caso no vinculado desde otra cuenta: rechazo, sin registro en bitácora. La operación real y la evidencia visual se completan manualmente; el verificador no las marca como aprobadas automáticamente.

## 11. Logs y trazado

Desde una carpeta vinculada al proyecto/entorno, el equipo consulta:

```bash
railway logs --service api --lines 200
railway logs --service orquestador --lines 200
```

Buscar el mismo `trace_id` en API, orquestador, especialista y Telegram. Guardar solo las líneas JSON necesarias, sin texto de usuario, transcripciones, valores personales, tokens ni contraseñas. `railway logs` sin límite sigue el stream; `--lines` permite una inspección acotada. Registrar commits desplegados, fecha y enlaces a capturas en [EVIDENCIAS.md](../evidencias/EVIDENCIAS.md).

## 12. Costos y control del gasto

Consulta del 30-11-2026: [precios oficiales](https://railway.com/pricing). El plan Free publicado admite hasta tres servicios: no alcanza para los ocho del sistema. Hobby muestra mínimo de USD 5 y Pro mínimo de USD 20, con créditos de uso incluidos según el plan; no son un precio fijo para GlucoTrazo.

Se cobran CPU, memoria, almacenamiento persistente y salida de red. La página publica RAM a USD 0.00000386/GB/s, CPU a USD 0.00000772/vCPU/s, volúmenes a USD 0.00000006/GB/s y egress a USD 0.05/GB. El costo real depende de consumo y tiempo de cada servicio, incluso PostgreSQL. DeepSeek y OpenAI se facturan por separado. Revisar precios, límites del workspace y estimación de uso justo antes de desplegar; configurar alertas/límites disponibles en el panel. No hay una factura ni estimación medida en esta entrega.

## 13. Cómo detener y cerrar

El equipo retira el despliegue activo de cada servicio desde el panel. Alternativa documentada: `railway down --service telegram` y repetir seleccionando cada servicio; el comando elimina el último despliegue exitoso, no el servicio ni el proyecto. No asumir que eso borra volúmenes o termina la facturación de almacenamiento/plan.

Tras la evaluación y luego de conservar las evidencias y cualquier respaldo necesario, eliminar el proyecto completo desde Settings. Revisar Usage/Billing para confirmar recursos restantes y suscripción. Para ensayar recuperación antes de cerrar, retirar solo un servicio de aplicación y volver a ejecutar `railway up` desde su repo vinculado; no borrar la base para esa prueba. Fuente: [railway down](https://docs.railway.com/cli/down).

## 14. Solución de problemas y supuestos por verificar

| Síntoma | Comprobación y acción del equipo |
|---|---|
| Healthcheck API falla | Puerto, bind, migraciones, driver PostgreSQL y SELECT 1; no mover migraciones al build |
| Servicio privado inaccesible | Mismo proyecto/entorno, DNS resuelto, puerto interno y escucha IPv6 en entornos antiguos |
| Portal llama a localhost o URL vacía | `ARG VITE_API_URL` antes del build y reconstrucción con dominio real |
| Login bloqueado en navegador | `WEB_URL` y CORS exactos; `API_ORIGIN` público en CSP, no DNS privado |
| Bot recibe conflicto polling | Un bot de producción, un proceso, una réplica; detener el anterior antes de actualizar |
| Agent Card anuncia localhost | `AGENT_URL` con referencia privada y puerto correctos |
| Reinicio llega al máximo | Ver logs y corregir causa; ON_FAILURE no repara credenciales o código inválidos |
| Referencia vacía | Crear el servicio referenciado, generar dominios API/web y revisar resolución antes del build final |

Pendiente: inspeccionar Dockerfiles y versión exacta de cada servicio real cuando estén disponibles. No se certifican bind, migraciones, seed ni compatibilidad de esos repos a partir de la guía. La presencia de un `railway.json` válido no garantiza un despliegue sano ni configura privacidad por sí sola.

## 15. Modo ensayo sin LLM

Crear un entorno de ensayo separado, con `Postgres`, `api`, `web` y un `orquestador` falso privado. Para este último usar el repo `glucotrazo-local`, rama `codex/integracion-local`, **Root Directory `/falsos`**, que reutiliza su Dockerfile existente y shared testing. Start Command: `python /opt/falsos/arrancar.py orquestador 8001`. Configurar `PORT=8001`, `AGENT_URL=http://${{RAILWAY_PRIVATE_DOMAIN}}:8001` y `GLUCOTRAZO_FAKE_TOKEN=${{shared.A2A_TOKEN_TELEGRAM}}`; no generar dominio ni TCP público. Una réplica, `/health`. El lanzador no imprime el token.

El falso de local escucha en IPv4; este ensayo requiere un entorno nuevo con red dual-stack. Para un entorno antiguo, el responsable del falso debe adaptar el bind antes de usarlo. No copiar la CLI directa de shared porque su versión publicada imprime el token al arrancar.

En el inventario incluir los cuatro servicios de ensayo. Ejecutar `MODO_VERIFICACION=ensayo bash scripts/verificar_remoto.sh`: las filas quedan como `RAILWAY-ENSAYO`. No iniciar Telegram ni usar claves LLM. Después reemplazar el falso por los agentes reales, completar el inventario de ocho servicios y repetir en modo completo. Pasar el ensayo prueba API/web y permisos, **no** persistencia de mensajes por el falso ni el flujo final por Telegram.

GlucoTrazo no entrega consejo médico. Ante dudas o valores fuera de lo habitual, consulten a su equipo de salud.
