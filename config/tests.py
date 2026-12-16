"""Testes da configuração por ambiente (config/hospedagem.py, ADR 0009)."""
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from .hospedagem import armazenamentos, banco_pela_url


class BancoPelaUrlTest(SimpleTestCase):
    def test_postgres_com_porta_e_opcoes(self):
        banco = banco_pela_url("postgresql://usuario:s%40nha@host.exemplo:5432/doce?sslmode=require")
        self.assertEqual(banco, {
            "ENGINE": "django.db.backends.postgresql", "NAME": "doce", "USER": "usuario", "PASSWORD": "s@nha",
            "HOST": "host.exemplo", "PORT": "5432", "OPTIONS": {"sslmode": "require"},
        })

    def test_postgres_sem_porta_nem_opcoes(self):
        banco = banco_pela_url("postgres://usuario:senha@host.exemplo/doce")
        self.assertEqual((banco["PORT"], "OPTIONS" in banco), ("", False))

    def test_outro_banco_da_erro_claro(self):
        for url in ("mysql://u:s@host/doce", "sqlite:///db.sqlite3", "nao-e-url"):
            with self.subTest(url=url), self.assertRaises(ImproperlyConfigured):
                banco_pela_url(url)


class ArmazenamentosTest(SimpleTestCase):
    def test_sem_bucket_a_foto_fica_no_disco(self):
        self.assertEqual(armazenamentos({})["default"]["BACKEND"], "django.core.files.storage.FileSystemStorage")
        self.assertEqual(armazenamentos({"AWS_STORAGE_BUCKET_NAME": "  "})["default"]["BACKEND"],
                         "django.core.files.storage.FileSystemStorage")

    def test_com_bucket_a_foto_vai_para_o_s3(self):
        padrao = armazenamentos({"AWS_STORAGE_BUCKET_NAME": "fotos", "AWS_S3_ENDPOINT_URL": "https://s3.exemplo"})["default"]
        self.assertEqual(padrao["BACKEND"], "storages.backends.s3.S3Storage")
        self.assertEqual(padrao["OPTIONS"]["bucket_name"], "fotos")
        self.assertEqual(padrao["OPTIONS"]["endpoint_url"], "https://s3.exemplo")
        self.assertFalse(padrao["OPTIONS"]["querystring_auth"])
        self.assertFalse(padrao["OPTIONS"]["file_overwrite"])

    def test_estaticos_continuam_os_do_django(self):
        self.assertEqual(armazenamentos({"AWS_STORAGE_BUCKET_NAME": "fotos"})["staticfiles"]["BACKEND"],
                         "django.contrib.staticfiles.storage.StaticFilesStorage")

    def test_url_publica_da_foto_sem_rede(self):
        from django.core.files.storage import storages  # noqa: F401  (garante o módulo carregado)
        from storages.backends.s3 import S3Storage

        opcoes = armazenamentos({"AWS_STORAGE_BUCKET_NAME": "fotos", "AWS_ACCESS_KEY_ID": "x", "AWS_SECRET_ACCESS_KEY": "y",
                                 "AWS_S3_REGION_NAME": "us-east-1"})["default"]["OPTIONS"]
        self.assertIn("/produtos/bolo.jpg", S3Storage(**opcoes).url("produtos/bolo.jpg"))
