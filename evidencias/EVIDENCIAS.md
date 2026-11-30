# Evidencias · Railway

Equipo: pendiente de nombres. Preparación: 30-11-2026, Chile.
Proyecto, entorno, commits desplegados y URLs: pendientes de despliegue por el equipo.

Esta tabla distingue configuración preparada, ensayos locales y resultados reales. No se ejecutó ningún despliegue ni se consumieron recursos en Railway durante la preparación.

| Entorno y fecha | Solicitud | Resultado esperado | Resultado obtenido | Observaciones |
|---|---|---|---|---|
| RAILWAY · pendiente | API /api/v1/health | 200 y status/db ok | Pendiente | verificador remoto |
| RAILWAY · pendiente | Web / y /health | 200 | Pendiente | verificador remoto |
| RAILWAY · pendiente | Login Carolina y bitácora propia | 200 | Pendiente | verificador remoto |
| RAILWAY · pendiente | GET /dias sin token | 401 | Pendiente | verificador remoto |
| RAILWAY · pendiente | GET /users con JWT usuario | 403 | Pendiente | verificador remoto |
| RAILWAY · pendiente | POST /comidas sin token / con JWT persona | 401 / 401 o 403 | Pendiente | cuerpo ficticio válido, no debe guardarse |
| RAILWAY · pendiente | Solo api/web públicas | Sin dominios ni TCP públicos en servicios internos | Pendiente | Inventario declarado y capturas del panel; sin adivinar DNS |
| RAILWAY · pendiente | Mensaje Telegram → web pública | Registro visible, mismo trace_id | Pendiente | Operación manual y capturas depuradas |
| RAILWAY · pendiente | Detener y volver a desplegar | Equipo conoce el procedimiento | Pendiente | Solo el equipo ejecuta Railway |
