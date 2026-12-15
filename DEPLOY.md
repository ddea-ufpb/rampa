# Deploy — Rampa

Decisão: [ADR-0005](arquitetura/adr/ADR-0005.md). Gratuito, automático, **só com CI verde**.

```
PR ──▶ CI: lint · test · contrato · web-build ──▶ (main protegida: 4 checks + 1 aprovação) ──▶ merge
push na main ──▶ mesmos 4 checks ──▶ job deploy ──▶ Render (deploy hook) + Vercel (CLI --prod)
```

- Workflow: [`.github/workflows/ci.yml`](.github/workflows/ci.yml). O job `deploy` só roda em
  `push` na `main` e depende dos quatro checks; em PR ele nunca executa.
- Evidência de "CI que falha quando deve": [PR #4](https://github.com/ddea-ufpb/rampa/pull/4) — teste com falha intencional: job `test` vermelho, merge `BLOCKED`, fechado sem merge.

## Serviços

| Serviço | Papel | Configuração |
|---|---|---|
| **Render** | API + consumidor (Docker) | Dockerfile `api/Dockerfile`, contexto na raiz; Health Check Path `/api/saude`; **Auto-Deploy: No** (só o deploy hook publica) |
| **Neon** (`sa-east-1`) | PostgreSQL + PostGIS | A extensão PostGIS é criada pela migration `0001` |
| **Upstash** | Redis (fila, rate limit) | URL `rediss://…` |
| **Vercel** | Frontend `web/` | Projeto com Root Directory `web/`; deploy pela CLI no GitHub Actions (o plano Hobby não importa repositório de organização) |

O container da API aplica `alembic upgrade head` no boot ([`api/entrypoint.sh`](api/entrypoint.sh));
se a migration falhar, o container não sobe e o Render mantém a versão anterior.

## Variáveis de ambiente no Render

| Variável | Valor |
|---|---|
| `DATABASE_URL` | Conexão **direta** do Neon, copiada como o painel entrega (`postgresql://…?sslmode=require…`). A app converte para `postgresql+asyncpg://…?ssl=require` e remove `channel_binding`. A conexão com pooler não é usada: com asyncpg ela exigiria desligar o cache de statements, e o tráfego é baixo. |
| `REDIS_URL` | URL `rediss://` do Upstash |
| `JWT_SECRET` | **Obrigatório**, mínimo 32 caracteres (`openssl rand -hex 32`). Sem ele o container não sobe e o Render mantém a versão anterior. Trocar o valor invalida todos os logins. |
| `TURNSTILE_SECRET` | Segredo do widget Turnstile. Sem ele, ou com valor errado, só o envio sem login responde 503. |
| `TURNSTILE_HOSTNAMES` | Opcional, lista JSON dos sites onde o captcha vale. Padrão: `["rampa-web-tau.vercel.app"]`. Mudar se o endereço do frontend mudar. |
| `POSICAO_VISITANTE` | Opcional, padrão 3. Ver "IP do visitante", abaixo. |
| `CORS_ORIGENS` | Opcional, lista JSON. Padrão: `["https://rampa-web-tau.vercel.app","http://localhost:5173"]` |

## Segredos no GitHub (Settings → Secrets and variables → Actions)

| Segredo | Usado por |
|---|---|
| `RENDER_DEPLOY_HOOK_URL` | job `deploy` |
| `VERCEL_TOKEN`, `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID` | job `deploy` |
| `DATABASE_URL`, `REDIS_URL`, `JWT_SECRET` | reservados (não usados pelo CI; os testes usam service containers) |

Os jobs `lint`, `test`, `contrato` e `web-build` não usam segredos. O job `deploy` roda no
environment `producao`.

## Rodar localmente

```bash
cp .env.example .env
make up && make migrate
make test
curl localhost:58000/api/saude
cd web && npm ci && npm run dev
```

## Criar moderador em produção

Rode na sua máquina, apontando para o banco do Neon. `read -rs` evita que a URL apareça na tela ou
fique no histórico do shell; a senha do moderador é pedida em seguida, também sem eco.

```bash
read -rs DATABASE_URL && export DATABASE_URL   # cole a conexão direta do Neon e tecle Enter
make criar-moderador EMAIL=pessoa@example.com
unset DATABASE_URL
```

Se a conta já existe, o comando pede a **senha atual dela** e só então promove; a senha não muda. Isso
impede promover uma conta que outra pessoa registrou com o e-mail do moderador, já que o cadastro não
confirma e-mail. Se for esse o caso, use outro e-mail.

## Fila de relatos

`POST /api/relatos` enfileira em `relatos:ingestao` (Upstash) e um consumidor, no mesmo processo da
API, grava no banco. Se a API cair ou hibernar, os relatos esperam na fila; os que estavam sendo
gravados são retomados cerca de 1 minuto depois de ela voltar.

- **Cota do Upstash:** o plano gratuito dá 500 mil comandos por mês. Ocioso, o consumidor usa até 6 por
  minuto (no máximo ~260 mil por mês). Cada relato enviado soma alguns comandos.
- **Relatos que não puderam ser gravados** vão para `relatos:falhas` (os 1000 mais recentes) e geram um
  erro no log do Render. Para ver: console do Upstash → `XRANGE relatos:falhas - +`. Esse stream contém a
  descrição e o id do autor: não copie para issues nem PRs.

## Limites por origem

| Ação | Limite | Com o Redis fora |
|---|---|---|
| Relato sem login | 5 por hora | recusa (503) |
| Relato com login | 60 por hora por conta, contados na memória da API | recusa (503) |
| Captcha conferido | 30 em 15 min | recusa (503) |
| Login com senha errada | 10 em 15 min por e-mail + origem; 30 em 15 min por origem; 150 logins em 15 min no total | conta na memória da API |
| Registro | 20 por hora | conta na memória da API |

Cada origem tem no máximo 6 logins ou registros em andamento; o excedente recebe 503 e pode repetir em 2 s.
Quem está na mesma rede divide os limites. O Redis guarda só um código derivado do IP e do e-mail com
o `JWT_SECRET`, nunca os valores; trocar o segredo zera as contagens.

## Regras e limitações conhecidas

- **Merges na `main` são feitos pelo Ricardo.** O projeto da Vercel está no time Hobby do Ricardo,
  e o plano Hobby bloqueia deploys de commits cujo autor não é do time (`TEAM_ACCESS_REQUIRED`).
  O commit de merge leva o autor de quem clicou em merge; se outra pessoa fizer o merge, o job
  `deploy` falha na Vercel (a API no Render segue normalmente).

- **Migrations compatíveis com a versão anterior (expand/contract).** A migration roda no boot do
  container novo, antes do health check. Se o container novo falhar depois de migrar, o Render
  mantém a imagem antiga sobre o schema já novo. Logo: adicionar coluna/tabela num deploy, remover
  ou renomear só num deploy seguinte. Boots concorrentes migram um de cada vez (advisory lock em
  `nucleo/migrations/env.py`).
- **Frontend pode chegar antes da API.** O deploy hook do Render só enfileira o build; o job publica
  a Vercel em seguida, sem esperar a API ficar live. Até isso ser resolvido (Fase 6), mudanças de
  API devem ser aditivas: o frontend novo precisa funcionar com a API anterior.
- **IP do visitante.** No Render, é o **3º valor de `X-Forwarded-For` contado da direita** (medido em
  2026-12-15; os dois últimos são do Cloudflare e do balanceador). O que o cliente forja fica à esquerda
  e é ignorado. Se o Render mudar a cadeia, aparece o erro "X-Forwarded-For com N valores" no log:
  medir de novo e ajustar `POSICAO_VISITANTE`.
