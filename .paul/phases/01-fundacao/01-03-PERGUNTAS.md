# Perguntas para o grupo — antes do plano 01-03 e da Fase 2

**Para:** Ricardo e José
**Contexto:** os planos 01-01 (contratos) e 01-02 (scaffold + schema) estão concluídos e commitados.
O plano 01-03 (CI que falha quando deve + deploy só com CI verde) e o planejamento das fases 2–5
dependem das respostas abaixo. Responda **direto neste arquivo** (linha `Resposta:`) e faça commit.

Legenda: 🔴 bloqueia o 01-03 · 🟡 bloqueia a Fase 2 · 🟢 pode esperar

---

## Parte A — Plano 01-03 (CI + deploy)

### A1. Repositório e GitHub 🔴
1. Quem é admin do repositório `ddea-ufpb/rampa`? Essa pessoa precisa configurar *Actions secrets* e *branch protection*.
   Resposta:
2. O repositório é **público** ou **privado**? Isso muda limites de minutos do GitHub Actions e de planos gratuitos.
   Resposta:
3. A `main` deve exigir **PR + CI verde** para receber merge? Exigir **revisão do outro integrante**?
   Resposta:

### A2. Contas nos serviços (ADR-0005) 🔴
Para cada serviço: quem cria, com qual login (sugestão: "Continue with GitHub") e como o outro integrante terá acesso.

| Serviço | Para quê | Quem cria | Conta pessoal ou de equipe? | Outro integrante tem acesso? |
|---|---|---|---|---|
| **Vercel** | Frontend React (`web/`) | | | |
| **Render** | API + consumidor da fila (Docker, `api/Dockerfile`) | | | |
| **Neon** | PostgreSQL + PostGIS | | | |
| **Upstash** | Redis (fila + rate limit) | | | |

4. **Atenção Vercel:** o repositório está numa *organização* do GitHub (`ddea-ufpb`). Verifiquem, ao importar, se o plano gratuito (Hobby) aceita repositório de organização. Se não aceitar, escolham:
   - [ ] (a) deploy pela Vercel CLI dentro do GitHub Actions (token pessoal como secret)
   - [ ] (b) trocar para Cloudflare Pages ou Netlify
   - [ ] (c) outra: ___
   Resposta:
5. **Região** dos serviços. Sugestão: Neon em `sa-east-1` (São Paulo); no Render e no Upstash, a região disponível mais próxima do Neon. Concordam?
   Resposta:
6. Usaremos os **domínios padrão** (`*.vercel.app`, `*.onrender.com`) ou há domínio próprio?
   Resposta:

### A3. Segredos que precisaremos 🔴
Não colem valores aqui. Só confirmem quando estiverem cadastrados como **GitHub Actions secrets** (ou no painel do serviço).

| Segredo | Origem | Cadastrado? |
|---|---|---|
| `DATABASE_URL` (conexão **direta**, para migrations) | Neon | [ ] |
| `DATABASE_URL_POOLED` (conexão com pooler, para a API) | Neon | [ ] |
| `REDIS_URL` (`rediss://…`) | Upstash | [ ] |
| `RENDER_DEPLOY_HOOK_URL` ou `RENDER_API_KEY` + id do serviço | Render | [ ] |
| `VERCEL_TOKEN`, `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID` (só se A2.4 = CLI) | Vercel | [ ] |
| `JWT_SECRET` (gerar com `openssl rand -hex 32`) | gerado por vocês | [ ] |

### A4. Migrations no deploy 🔴
7. O plano gratuito do Render não tem "pre-deploy command". Proposta: o container roda `alembic upgrade head` **antes** de subir o uvicorn. Se a migration falhar, o deploy falha e a versão anterior continua no ar. OK?
   Resposta:

### A5. "CI que falha quando deve" 🔴
8. Que **evidência** a disciplina pede? Sugestão: um PR de demonstração com um teste quebrado proposital mostrando o CI vermelho e o merge bloqueado, mais um print. Basta?
   Resposta:
9. Quais checks são **obrigatórios** para o merge? Proposta: `lint` (ruff + oxlint), `test` (pytest contra PostGIS + Redis em service containers), `contrato` (openapi-spec-validator) e `web-build`.
   Resposta:

### A6. Ambiente local 🟢
10. Os dois conseguem rodar `make up && make migrate && make test`? Qual SO e Docker cada um usa? (Portas padrão do projeto: 55432, 56379 e 58000.)
    Resposta:

---

## Parte B — Planejamento das fases 2–5

### B1. Divisão de trabalho 🟡
11. Proposta do roadmap: fases **2+3 (relato + moderação)** com um integrante e **4+5 (consulta + mapa)** com o outro, em paralelo após a Fase 1. Quem fica com qual? Preencher também a coluna "Responsável" do `CONTRATOS.md` e do `README.md`.
    Resposta:
12. O **FI-01 de cada integrante** (seções 7 e 8 no nível do módulo) é pré-requisito do README. Quando fica pronto?
    Resposta:
13. **Datas das entregas intermediárias** ("a cada seção de implementação"): há datas fixas da disciplina? Hoje o roadmap usa Fase 1 → 03/12, 2 → 07/12, 3 e 4 → 10/12, 5 → 14/12 e entrega final → 17/12.
    Resposta:

### B2. Autenticação e papéis (Fase 2) 🟡
14. O cadastro exige **confirmação de e-mail**? Sugestão: não, para caber no prazo.
    Resposta:
15. **Expiração do token** JWT. Sugestão: 24 h, sem refresh token.
    Resposta:
16. Como nasce o **primeiro moderador**? Sugestão: comando de linha (`make criar-moderador EMAIL=…`), sem tela. Quem serão os moderadores na demonstração?
    Resposta:
17. **Exclusão de conta:** o schema hoje impede apagar um usuário que tem relatos (`ON DELETE RESTRICT`). Na v0.1 a exclusão de conta fica **fora do escopo**, ou o relato vira anônimo quando a conta é apagada?
    Resposta:

### B3. Relato anônimo (Fase 2) 🟡
18. Quem cria a conta **Cloudflare** (gratuita) para obter as chaves do **Turnstile** (site key + secret)?
    Resposta:
19. Limite anônimo de **5 relatos/hora por IP** (REQ-07): está bom? (Atrás do proxy do Render, o IP vem do `X-Forwarded-For`.)
    Resposta:
20. Telas **R03/R04** ainda divergem do contrato: R03 exige login e usa `descricao_opcional`; R04 cita 202/201. Podemos ajustar o texto das telas para: anônimo permitido com captcha, campo `descricao` e resposta 202?
    Resposta:

### B4. Fotos 🟡
21. O README cita fotos do ponto ("não podem expor pessoas"), mas o contrato **não tem fotos**. Para a v0.1: fotos **fora do escopo**, ou entram (com armazenamento privado e moderação)? Sugestão: fora, pelo prazo.
    Resposta:

### B5. Confiabilidade (Fase 3) 🟢
22. Confirmam os parâmetros da ADR-0004? Pesos: logado 1,0, anônimo 0,5, semente OSM 0,3. Raio de concordância 15 m. Meia-vida 180 dias.
    Resposta:

### B6. Semente OSM e categorias (Fase 4) 🟡
23. **Conflito de categorias:** o contrato só tem `rampa`, `piso_tatil`, `elevador` e `banheiro`. A maior parte do corpus OSM é `wheelchair=yes|limited|no` (acesso geral ao local), e o gabarito usa `acesso_geral`. Escolham:
    - [ ] (a) acrescentar a categoria `acesso_geral` ao contrato e ao schema
    - [ ] (b) importar só os itens que mapeiam para as 4 categorias e descartar o resto
    - [ ] (c) outra: ___
    Resposta:
24. Tabela de mapeamento tag OSM → categoria. Proposta: `tactile_paving=yes` → `piso_tatil`, `kerb=lowered|flush` e `ramp=yes` → `rampa`, `toilets:wheelchair=yes` → `banheiro`. E `wheelchair=no|limited`: entram como relato de barreira ou são descartados?
    Resposta:
25. A coleta (Trabalho 2) ainda vai mudar o `corpus.jsonl`? A semente deve ler **qual versão** e **quando**? O gabarito tem 39 itens e o script prevê 40: é intencional?
    Resposta:

### B7. Mapa e gestor (Fase 5) 🟢
26. **Regiões** para agregação: bairros de João Pessoa. Fonte dos polígonos: OSM (`boundary=administrative`, `admin_level=10`)? IBGE? Prefeitura?
    Resposta:
27. Formato de exportação para o gestor: CSV e GeoJSON bastam? Algum gestor/órgão real para validar?
    Resposta:

### B8. Qualidade e medição (Fase 6) 🟢
28. O p95 < 500 ms (cenário 4) será medido **localmente** (`docker compose`) por causa do cold start do Render, como diz a ADR-0005. A disciplina aceita?
    Resposta:
29. Há exigência de **cobertura mínima** de testes ou de formato de relatório de desempenho?
    Resposta:

---

*Gerado em 2026-11-30 ao pausar após o plano 01-02. Próximo passo, depois das respostas 🔴: `/paul:plan` para o 01-03.*
