"""Verificación HTTP externa. Sin SDK Railway, sin tokens de plataforma."""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]


def normalizar_url(valor, api=False, ensayo=False):
    partes = urlsplit(valor)
    local = ensayo and partes.hostname in {'127.0.0.1', 'localhost', '::1'}
    if partes.scheme != 'https' and not (local and partes.scheme == 'http'):
        raise ValueError('Las URLs públicas deben usar HTTPS')
    if not partes.hostname or partes.username is not None or partes.password is not None or partes.query or partes.fragment:
        raise ValueError('URL inválida: sin credenciales, query ni fragmento')
    if partes.path.rstrip('/') not in (('', '/api/v1') if api else ('',)):
        raise ValueError('API_PUBLICA admite origen o /api/v1; WEB_PUBLICA requiere solo origen')
    if not re.fullmatch(r'[A-Za-z0-9.:-]+', partes.netloc) or partes.hostname.endswith('.railway.internal'):
        raise ValueError('Usa un dominio público válido')
    return f'{partes.scheme}://{partes.netloc}' + ('/api/v1' if api else '')


class SinRedireccion(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None  # No reenviar credenciales ni confundir redirects con éxito.


class Http:
    def __init__(self):
        self.cliente = build_opener(SinRedireccion())

    def pedir(self, metodo, url, token=None, cuerpo=None, headers=None):
        cabeceras = {'Accept': 'application/json', **(headers or {})}
        if token:
            cabeceras['Authorization'] = f'Bearer {token}'
        datos = None
        if cuerpo is not None:
            datos = json.dumps(cuerpo).encode()
            cabeceras['Content-Type'] = 'application/json'
        req = Request(url, data=datos, headers=cabeceras, method=metodo)
        try:
            with self.cliente.open(req, timeout=20) as r:
                return r.status, r.read(1_000_000), dict(r.headers.items())
        except HTTPError as exc:
            return exc.code, b'', dict(exc.headers.items())
        except (URLError, TimeoutError, OSError, ValueError):
            return 0, b'', {}  # No persistir mensajes que puedan incluir el request.


def inventario_privado(ruta, api, web, modo='completo'):
    contenido = Path(ruta).read_bytes()
    datos = json.loads(contenido)
    fecha = datetime.fromisoformat(datos['revisado_en'])
    if fecha.tzinfo is None or not timedelta(0) <= datetime.now(timezone.utc) - fecha <= timedelta(hours=24):
        raise ValueError('Inventario sin fecha válida y reciente (24 horas)')
    if datos.get('proyecto') != 'glucotrazo' or not datos.get('entorno') or datos.get('evidencia_panel') in (None, '', 'PENDIENTE'):
        raise ValueError('Faltan proyecto, entorno o referencia de evidencia del panel')
    servicios = datos['servicios']
    if not isinstance(servicios, list):
        raise ValueError('servicios debe ser una lista')
    nombres = [s['nombre'] for s in servicios]
    obligatorios = {'Postgres', 'api', 'web', 'orquestador'}
    if modo == 'completo':
        obligatorios |= {'comidas', 'glucosa', 'analista', 'telegram'}
    permitidos = obligatorios | {'comidas', 'glucosa', 'analista', 'telegram', 'prediccion'}
    if len(nombres) != len(set(nombres)) or not obligatorios <= set(nombres) or not set(nombres) <= permitidos:
        raise ValueError('Inventario duplicado, incompleto o con servicios no revisados')
    for servicio in servicios:
        nombre = servicio['nombre']
        dominios, proxies = servicio['dominios_publicos'], servicio['tcp_proxies']
        if not isinstance(dominios, list) or not isinstance(proxies, list) or proxies:
            raise ValueError('Hay proxy TCP público o formato de inventario incorrecto')
        if nombre in {'api', 'web'}:
            esperado = urlsplit(api if nombre == 'api' else web).hostname
            if dominios != [esperado]:
                raise ValueError('Los dominios declarados no coinciden con las URLs verificadas')
        elif dominios:
            raise ValueError('Un servicio interno tiene dominio público declarado')
    return hashlib.sha256(contenido).hexdigest()


@dataclass
class Config:
    api: str
    web: str
    email: str
    password: str
    inventario: Path
    evidencias: Path
    modo: str = 'completo'
    entorno: str = 'RAILWAY'

    @classmethod
    def del_entorno(cls):
        requeridas = ('API_PUBLICA', 'WEB_PUBLICA', 'PRUEBA_EMAIL', 'PRUEBA_PASSWORD', 'INVENTARIO_DOMINIOS')
        if any(not os.environ.get(n) for n in requeridas):
            raise ValueError('Define API_PUBLICA, WEB_PUBLICA, PRUEBA_EMAIL, PRUEBA_PASSWORD e INVENTARIO_DOMINIOS en el entorno')
        modo = os.environ.get('MODO_VERIFICACION', 'completo')
        if modo not in {'completo', 'ensayo'}:
            raise ValueError('MODO_VERIFICACION debe ser completo o ensayo')
        return cls(
            normalizar_url(os.environ['API_PUBLICA'], api=True),
            normalizar_url(os.environ['WEB_PUBLICA']),
            os.environ['PRUEBA_EMAIL'], os.environ['PRUEBA_PASSWORD'],
            Path(os.environ['INVENTARIO_DOMINIOS']),
            Path(os.environ.get('EVIDENCIAS', ROOT / 'evidencias/EVIDENCIAS.md')),
            modo, 'RAILWAY-ENSAYO' if modo == 'ensayo' else 'RAILWAY',
        )


def ejecutar(config, http=None):
    http = http or Http()
    filas = []
    fecha = datetime.now(ZoneInfo('America/Santiago'))

    def registrar(caso, esperado, obtenido, ok, nota='Sin cuerpos de respuesta ni credenciales'):
        filas.append((caso, esperado, str(obtenido), bool(ok), nota))
        print(f"{'OK' if ok else 'FALLO'}: {caso} ({obtenido})")

    def pedir(caso, metodo, url, esperados, token=None, cuerpo=None, headers=None, validar=None):
        codigo, contenido, cabeceras = http.pedir(metodo, url, token, cuerpo, headers)
        ok = codigo in esperados
        if ok and validar:
            try:
                ok = bool(validar(contenido, cabeceras))
            except (ValueError, KeyError, TypeError):
                ok = False
        registrar(caso, '/'.join(map(str, esperados)), codigo or 'sin conexión', ok)
        return codigo, contenido

    pedir('API health y base', 'GET', config.api + '/health', (200,), validar=lambda b, h: json.loads(b).get('status') == 'ok' and json.loads(b).get('db') == 'ok')
    pedir('Web inicio', 'GET', config.web + '/', (200,))
    pedir('Web health', 'GET', config.web + '/health', (200,))
    pedir('CORS para origen exacto del portal', 'OPTIONS', config.api + '/auth/login', (200,), headers={'Origin': config.web, 'Access-Control-Request-Method': 'POST', 'Access-Control-Request-Headers': 'content-type'}, validar=lambda b, h: {k.lower(): v for k, v in h.items()}.get('access-control-allow-origin') == config.web)
    pedir('GET /dias sin token', 'GET', config.api + '/dias/' + str(fecha.date()), (401,))
    codigo, contenido = pedir('Login usuario ficticio', 'POST', config.api + '/auth/login', (200,), cuerpo={'email': config.email, 'password': config.password})
    token, usuario = None, str(uuid4())
    if codigo == 200:
        try:
            login = json.loads(contenido)
            token = login['access_token']
            usuario = str(UUID(login['usuario']['id']))
            if not isinstance(token, str) or not re.fullmatch(r'[A-Za-z0-9._~-]+', token) or login['usuario']['rol'] != 'usuario':
                raise ValueError('La prueba requiere JWT y rol usuario')
        except (ValueError, KeyError, TypeError):
            registrar('Contrato login y rol usuario', 'JWT con usuario válido', 'inválido', False)
            token = None
    registro = {'usuario_id': usuario, 'trace_id': f'verificacion-remota-{uuid4()}', 'fecha': str(fecha.date()), 'origen': 'texto', 'registro': {'momento': 'otro', 'hora': '12:00', 'alimentos': [{'nombre': 'alimento ficticio de verificación', 'porcion': 'una porción', 'carbohidratos_g': 10, 'confianza': 'media'}], 'carbohidratos_total_g': 10}}
    pedir('POST /comidas sin token', 'POST', config.api + '/comidas', (401,), cuerpo=registro)
    if token:
        pedir('Bitácora propia', 'GET', config.api + '/dias/' + str(fecha.date()), (200,), token=token, validar=lambda b, h: isinstance(json.loads(b), dict) and json.loads(b).get('fecha') == str(fecha.date()))
        pedir('GET /users con rol usuario', 'GET', config.api + '/users', (403,), token=token)
        pedir('POST /comidas con JWT de persona', 'POST', config.api + '/comidas', (401, 403), token=token, cuerpo=registro)
    else:
        registrar('Bitácora y permisos del JWT usuario', '200/403/401 o 403', 'no verificable', False)
    try:
        sha = inventario_privado(config.inventario, config.api, config.web, config.modo)
        registrar('Inventario de dominios y TCP', 'Solo api/web públicas', 'inventario conforme', True, 'Declarado por equipo; requiere panel. SHA256 ' + sha)
    except (ValueError, KeyError, TypeError, OSError):
        registrar('Inventario de dominios y TCP', 'Inventario completo y reciente', 'ausente o no conforme', False)
    config.evidencias.parent.mkdir(parents=True, exist_ok=True)
    nuevo = not config.evidencias.exists()
    with config.evidencias.open('a', encoding='utf-8', newline='\n') as archivo:
        if nuevo:
            archivo.write('| Entorno y fecha | Solicitud | Resultado esperado | Resultado obtenido | Observaciones |\n|---|---|---|---|---|\n')
        for caso, esperado, obtenido, ok, nota in filas:
            archivo.write(f"| {config.entorno} · {fecha.isoformat()} | {caso} | {esperado} | {obtenido} | {'OK' if ok else 'FALLO'} · {nota} |\n")
    print('Operación manual pendiente: enviar «almorcé cazuela» al bot de producción, comprobar la bitácora pública y buscar el mismo trace_id con railway logs en api y orquestador. Guardar capturas depuradas.')
    if config.modo == 'ensayo':
        print('Modo ensayo: este resultado no certifica los agentes reales ni el flujo Telegram.')
    return int(any(not fila[3] for fila in filas))


if __name__ == '__main__':
    try:
        codigo = ejecutar(Config.del_entorno())
    except (ValueError, OSError, KeyError):
        print('No se pudo verificar: revisa variables requeridas, URLs HTTPS, zona horaria y ruta de evidencias. No se muestran valores privados.', file=sys.stderr)
        codigo = 1
    raise SystemExit(codigo)
