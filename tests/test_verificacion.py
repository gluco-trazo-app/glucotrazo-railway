"""Ensayos HTTP locales: prueban el verificador, no el sistema desplegado."""
import contextlib
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import threading
import unittest
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('verificador', ROOT / 'scripts/verificar_remoto.py')
mod = importlib.util.module_from_spec(spec)
import sys
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)


class Endpoint(BaseHTTPRequestHandler):
    ruta_abierta = False
    redirigir = False
    token = 'jwt.ficticio.firma'

    def log_message(self, *args):
        pass

    def responder(self, codigo, contenido=None):
        self.send_response(codigo)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(contenido or {}).encode())

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', self.headers['Origin'])
        self.end_headers()

    def do_GET(self):
        if self.path == '/redirigir':
            self.send_response(302)
            self.send_header('Location', '/destino-que-no-debe-seguirse')
            self.end_headers()
        elif self.path == '/api/v1/health':
            self.responder(200, {'status': 'ok', 'db': 'ok'})
        elif self.path in {'/', '/health'}:
            self.responder(200)
        elif self.path.startswith('/api/v1/dias/'):
            if self.headers.get('Authorization') == f'Bearer {self.token}':
                self.responder(200, {'fecha': str(datetime.now(ZoneInfo('America/Santiago')).date())})
            else:
                self.responder(401)
        elif self.path == '/api/v1/users':
            self.responder(200 if self.ruta_abierta else 403)
        else:
            self.responder(418)

    def do_POST(self):
        self.rfile.read(int(self.headers.get('Content-Length', 0)))
        if self.path == '/api/v1/auth/login':
            self.responder(200, {'access_token': self.token, 'usuario': {'id': '11111111-1111-4111-8111-111111111111', 'rol': 'usuario'}})
        else:
            self.responder(403 if self.headers.get('Authorization') else 401)


class VerificacionTest(unittest.TestCase):
    def setUp(self):
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Endpoint)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f'http://127.0.0.1:{self.server.server_port}'
        Endpoint.ruta_abierta = False
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.inv = Path(self.tmp.name) / 'inventario.json'
        datos = json.loads((ROOT / 'docs/dominios.example.json').read_text(encoding='utf-8'))
        datos['revisado_en'] = datetime.now(timezone.utc).isoformat()
        datos['evidencia_panel'] = 'captura-local-de-prueba'
        for s in datos['servicios']:
            if s['nombre'] in {'api', 'web'}:
                s['dominios_publicos'] = ['127.0.0.1']
        self.inv.write_text(json.dumps(datos), encoding='utf-8')
        self.evidencias = Path(self.tmp.name) / 'EVIDENCIAS.md'

    def ejecutar(self):
        config = mod.Config(self.base + '/api/v1', self.base, 'ficticio@ejemplo.cl', 'secreto-de-prueba-no-persistir', self.inv, self.evidencias, entorno='ENSAYO-LOCAL')
        with contextlib.redirect_stdout(io.StringIO()) as salida:
            resultado = mod.ejecutar(config)
        texto = salida.getvalue() + self.evidencias.read_text(encoding='utf-8')
        self.assertNotIn(config.password, texto)
        self.assertNotIn(config.email, texto)
        self.assertNotIn(Endpoint.token, texto)
        self.assertIn('ENSAYO-LOCAL', texto)
        return resultado

    def test_http_completo_sin_persistir_credenciales(self):
        self.assertEqual(self.ejecutar(), 0)

    def test_no_da_exito_si_endpoint_admin_queda_abierto(self):
        Endpoint.ruta_abierta = True
        self.assertEqual(self.ejecutar(), 1)

    def test_inventario_incompleto_no_certifica_privacidad(self):
        self.inv.write_text('{}', encoding='utf-8')
        self.assertEqual(self.ejecutar(), 1)

    def test_detecta_proxy_publico(self):
        datos = json.loads(self.inv.read_text(encoding='utf-8'))
        datos['servicios'][0]['tcp_proxies'] = ['ejemplo.proxy.rlwy.net:1234']
        self.inv.write_text(json.dumps(datos), encoding='utf-8')
        with self.assertRaises(ValueError):
            mod.inventario_privado(self.inv, self.base, self.base)

    def test_no_sigue_redireccion(self):
        codigo, _, _ = mod.Http().pedir('GET', self.base + '/redirigir', token=Endpoint.token)
        self.assertEqual(codigo, 302)

    def test_no_acepta_http_ni_credenciales_en_urls_publicas(self):
        for url in ('http://api.ejemplo.cl', 'https://usuario:clave@api.ejemplo.cl', 'https://api.ejemplo.cl/?token=x'):
            with self.assertRaises(ValueError):
                mod.normalizar_url(url)
        self.assertEqual(mod.normalizar_url('https://api.ejemplo.cl/api/v1/', api=True), 'https://api.ejemplo.cl/api/v1')


if __name__ == '__main__':
    unittest.main()
