"""Banco de dados e fotos pelo ambiente, para publicar em hospedagem serverless como a Vercel (ADR 0009).

Sem as variáveis, nada muda: SQLite e a pasta media/ locais, como no desenvolvimento.
"""
from urllib.parse import parse_qsl, unquote, urlparse

from django.core.exceptions import ImproperlyConfigured

ESQUEMAS_POSTGRES = {"postgres", "postgresql"}


def banco_pela_url(url):
    """Converte DATABASE_URL (postgresql://usuario:senha@host:5432/banco?sslmode=require) em DATABASES['default']."""
    partes = urlparse(url)
    if partes.scheme not in ESQUEMAS_POSTGRES:
        raise ImproperlyConfigured("DATABASE_URL deve começar com postgresql://")
    banco = {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": unquote(partes.path.lstrip("/")),
        "USER": unquote(partes.username or ""),
        "PASSWORD": unquote(partes.password or ""),
        "HOST": partes.hostname or "",
        "PORT": str(partes.port or ""),
    }
    opcoes = dict(parse_qsl(partes.query))
    if opcoes:
        banco["OPTIONS"] = opcoes
    return banco


def armazenamentos(ambiente):
    """STORAGES: a foto vai para um bucket S3 (ou compatível: R2, Supabase...) quando AWS_STORAGE_BUCKET_NAME existe.

    Em serverless o disco não guarda o que o admin envia, então a foto precisa ficar fora do servidor.
    """
    armazenamentos = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
    bucket = ambiente.get("AWS_STORAGE_BUCKET_NAME", "").strip()
    if bucket:
        opcoes = {
            "bucket_name": bucket,
            "access_key": ambiente.get("AWS_ACCESS_KEY_ID", ""),
            "secret_key": ambiente.get("AWS_SECRET_ACCESS_KEY", ""),
            "region_name": ambiente.get("AWS_S3_REGION_NAME") or None,
            "endpoint_url": ambiente.get("AWS_S3_ENDPOINT_URL") or None,
            "custom_domain": ambiente.get("AWS_S3_CUSTOM_DOMAIN") or None,
            "querystring_auth": False,  # fotos do cardápio são públicas: URL simples, sem assinatura
            "file_overwrite": False,  # nome repetido ganha sufixo, como no disco
        }
        armazenamentos["default"] = {"BACKEND": "storages.backends.s3.S3Storage", "OPTIONS": opcoes}
    return armazenamentos
