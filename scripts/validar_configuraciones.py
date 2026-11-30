"""Esquema oficial y restricciones de GlucoTrazo. Sin acciones Railway."""
import hashlib
import json
from pathlib import Path
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_SHA = '0302fd53109298d9c277dbaedae772630506d8da43636e69875268a8782dd68f'
REPOS = {'glucotrazo-api', 'agente-orquestador', 'agente-comidas', 'agente-glucosa', 'agente-analista', 'glucotrazo-telegram', 'glucotrazo-web', 'glucotrazo-prediccion'}


def main():
    raw = (ROOT / 'docs/schema/railway.schema.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest() == SCHEMA_SHA, 'Cambió el snapshot del esquema: revisarlo antes de aceptar'
    esquema = json.loads(raw)
    Draft202012Validator.check_schema(esquema)
    validador = Draft202012Validator(esquema)
    archivos = list((ROOT / 'docs/railway-json').glob('*.railway.json'))
    assert {p.name.removesuffix('.railway.json') for p in archivos} == REPOS
    for archivo in archivos:
        config = json.loads(archivo.read_text(encoding='utf-8'))
        validador.validate(config)
        assert set(config) == {'$schema', 'build', 'deploy'}
        assert config['$schema'] == 'https://railway.com/railway.schema.json'
        assert config['build'] == {'builder': 'DOCKERFILE', 'dockerfilePath': 'Dockerfile'}
        deploy = config['deploy']
        assert set(deploy) <= {'healthcheckPath', 'healthcheckTimeout', 'restartPolicyType', 'restartPolicyMaxRetries', 'numReplicas', 'sleepApplication', 'overlapSeconds'}
        assert deploy['restartPolicyType'] == 'ON_FAILURE' and deploy['numReplicas'] == 1
        if archivo.name == 'glucotrazo-telegram.railway.json':
            assert 'healthcheckPath' not in deploy and deploy['sleepApplication'] is False
            assert deploy['overlapSeconds'] == 0
        else:
            assert deploy['healthcheckPath'] == ('/api/v1/health' if archivo.name == 'glucotrazo-api.railway.json' else '/health')
        print(f'OK: {archivo.name}')


if __name__ == '__main__':
    main()
