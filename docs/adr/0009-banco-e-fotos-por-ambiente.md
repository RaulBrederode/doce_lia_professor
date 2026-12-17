# ADR 0009 — O banco e as fotos vêm do ambiente: SQLite e a pasta `media/` só no desenvolvimento

Data: 2026-12-16 · Status: aceito

## Contexto

Hospedagem serverless, como a Vercel, roda o Django como função: o disco não guarda nada entre uma execução e outra. O `db.sqlite3` e a pasta `media/` (fotos enviadas pelo admin) se perderiam, e cada computador teria um banco diferente.

## Decisão

`config/hospedagem.py`, usado pelo `config/settings.py`:
- **`DATABASE_URL`** (`postgresql://usuario:senha@host:5432/banco`): se existe, o banco é o PostgreSQL dela (`banco_pela_url`); se não, o SQLite local como sempre.
- **`AWS_STORAGE_BUCKET_NAME`**: se existe, as fotos vão para um bucket S3 ou compatível (`armazenamentos`, com `django-storages`); se não, ficam em `media/`. As fotos são públicas: URL simples, sem assinatura, e nome repetido ganha sufixo.
- **`STATIC_ROOT`** fixo em `staticfiles/` (ignorado no Git): a Vercel roda o `collectstatic` no build e serve pela CDN.
- Com `DEBUG=False`, o Django confia no cabeçalho `X-Forwarded-Proto` do proxy, redireciona para HTTPS, protege os cookies de sessão e CSRF e ativa HSTS por uma hora. O período inicial deve ser aumentado somente depois de confirmar que o domínio funciona integralmente por HTTPS.

Sem nenhuma variável, o projeto roda exatamente como antes.

## Alternativas descartadas

- **`dj-database-url`**: faz a mesma leitura da URL, mas é pacote novo para 20 linhas (regra "pacote novo só se o Django não resolve").
- **Migrar de vez para PostgreSQL**: obrigaria todo aluno a instalar um servidor para estudar. O SQLite local continua valendo.
- **Fotos no banco** (campo binário): incha o banco e o Django não serve isso bem.
- **WhiteNoise** para os estáticos: a Vercel já serve `STATIC_ROOT` pela CDN.

## Consequências

- Publicar exige criar o banco e o bucket fora do projeto, rodar `migrate` e `createsuperuser` do computador contra o banco da nuvem e cadastrar as variáveis no painel da hospedagem (passo a passo no `README.md`).
- Quem muda de SQLite para PostgreSQL leva os dados com `dumpdata` e `loaddata`; as fotos antigas precisam ser enviadas ao bucket.
- O `requirements.txt` ganhou `psycopg`, `django-storages` e `boto3`, com as dependências deles.
- Testes em `config/tests.py`. O que não dá para testar sem serviço externo (conexão real, envio ao bucket) fica por conta da primeira publicação.
