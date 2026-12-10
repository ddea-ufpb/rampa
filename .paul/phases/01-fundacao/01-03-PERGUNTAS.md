# Perguntas para o grupo — antes do plano 01-03 e da Fase 2

**Para:** Ricardo e José **Contexto:** os planos 01-01 (contratos) e 01-02 (scaffold + schema) estão concluídos e commitados. O plano 01-03 (CI que falha quando deve + deploy só com CI verde) e o planejamento das fases 2–5 dependem das respostas abaixo. Responda **direto neste arquivo** (linha `Resposta:`) e faça commit.

Legenda: 🔴 bloqueia o 01-03 · 🟡 bloqueia a Fase 2 · 🟢 pode esperar

---

## Parte A — Plano 01-03 (CI + deploy)

### A1. Repositório e GitHub 🔴

1. Quem é admin do repositório `ddea-ufpb/rampa`? Essa pessoa precisa configurar *Actions secrets* e *branch protection*. Resposta: O professor (criador da organização ddea-ufpb) e Ricardo têm permissão de Admin no repositório. Os Actions secrets já foram configurados pelo Ricardo.
2. O repositório é **público** ou **privado**? Isso muda limites de minutos do GitHub Actions e de planos gratuitos. Resposta: Público
3. A `main` deve exigir **PR + CI verde** para receber merge? Exigir **revisão do outro integrante**? Resposta: Sim, a `main` deve exigir PR + CI verde para receber merge. A revisão obrigatória do outro integrante pode ser habilitada para manter o controle entre a dupla, com opção de bypass para emergências de entrega.

### A2. Contas nos serviços (ADR-0005) 🔴

Para cada serviço: quem cria, com qual login (sugestão: "Continue with GitHub") e como o outro integrante terá acesso.

| Serviço | Para quê | Quem cria | Conta pessoal ou de equipe? | Outro integrante tem acesso? |
| --- | --- | --- | --- | --- |
| **Vercel** | Frontend React (`web/`) | Ricardo | Pessoal (login via GitHub) | Sim, compartilhamento de acesso/credenciais com José |
| **Render** | API + consumidor da fila (Docker, `api/Dockerfile`) | Ricardo | Pessoal (login via GitHub) | Sim, compartilhamento de acesso/credenciais com José |
| **Neon** | PostgreSQL + PostGIS | Ricardo | Pessoal (login via GitHub) | Sim, compartilhamento de acesso/credenciais com José |
| **Upstash** | Redis (fila + rate limit) | Ricardo | Pessoal (login via GitHub) | Sim, compartilhamento de acesso/credenciais com José |

4. **Atenção Vercel:** o repositório está numa *organização* do GitHub (`ddea-ufpb`). Verifiquem, ao importar, se o plano gratuito (Hobby) aceita repositório de organização. Se não aceitar, escolham:
   * \[x\] (a) deploy pela Vercel CLI dentro do GitHub Actions (token pessoal como secret)
   * \[ \] (b) trocar para Cloudflare Pages ou Netlify
   * \[ \] (c) outra: \__\_ Resposta: Opção (a) — o plano Hobby da Vercel bloqueia importação direta de repositórios de organizações do GitHub; o deploy via Vercel CLI dentro do GitHub Actions resolve sem custo.
5. **Região** dos serviços. Sugestão: Neon em `sa-east-1` (São Paulo); no Render e no Upstash, a região disponível mais próxima do Neon. Concordam? Resposta: Sim, concordamos. Neon em `sa-east-1` (São Paulo) e Render/Upstash na região disponível mais próxima (ex.: `us-east-1` ou `sa-east-1` quando disponível) para minimizar latência.
6. Usaremos os **domínios padrão** (`*.vercel.app`, `*.onrender.com`) ou há domínio próprio? Resposta: Usaremos os domínios padrão gratuitos (`*.vercel.app` e `*.onrender.com`).

### A3. Segredos que precisaremos 🔴

Não colem valores aqui. Só confirmem quando estiverem cadastrados como **GitHub Actions secrets** (ou no painel do serviço).

| Segredo | Origem | Cadastrado? |
| --- | --- | --- |
| `DATABASE_URL` (conexão **direta**, para migrations) | Neon | \[x\] |
| `DATABASE_URL_POOLED` (conexão com pooler, para a API) | Neon | \[x\] |
| `REDIS_URL` (`rediss://…`) | Upstash | \[ \] |
| `RENDER_DEPLOY_HOOK_URL` ou `RENDER_API_KEY` + id do serviço | Render | \[x\] |
| `VERCEL_TOKEN`, `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID` (só se A2.4 = CLI) | Vercel | \[x\] |
| `JWT_SECRET` (gerar com `openssl rand -hex 32`) | gerado por vocês | \[x\] |

### A4. Migrations no deploy 🔴

7. O plano gratuito do Render não tem "pre-deploy command". Proposta: o container roda `alembic upgrade head` **antes** de subir o uvicorn. Se a migration falhar, o deploy falha e a versão anterior continua no ar. OK? Resposta: OK, aprovado. Rodar `alembic upgrade head` no entrypoint antes de iniciar o `uvicorn` garante atomicidade e rollback automático pelo Render em caso de erro de schema.

### A5. "CI que falha quando deve" 🔴

8. Que **evidência** a disciplina pede? Sugestão: um PR de demonstração com um teste quebrado proposital mostrando o CI vermelho e o merge bloqueado, mais um print. Basta? Resposta: Sim, basta manter esse PR de demonstração no histórico do repositório (ou documentado com print) evidenciando o workflow falhando e o botão de merge bloqueado pela branch protection.
9. Quais checks são **obrigatórios** para o merge? Proposta: `lint` (ruff + oxlint), `test` (pytest contra PostGIS + Redis em service containers), `contrato` (openapi-spec-validator) e `web-build`. Resposta: Sim, aprovados os quatro checks obrigatórios (`lint`, `test`, `contrato` e `web-build`).

### A6. Ambiente local 🟢

10. Os dois conseguem rodar `make up && make migrate && make test`? Qual SO e Docker cada um usa? (Portas padrão do projeto: 55432, 56379 e 58000.) Resposta: Ricardo usa Windows (ainda vai testar subir os containers locais com Docker). Falta confirmar o SO e o ambiente Docker do José."

---

## Parte B — Planejamento das fases 2–5

### B1. Divisão de trabalho 🟡

11. Proposta do roadmap: fases **2+3 (relato + moderação)** com um integrante e **4+5 (consulta + mapa)** com o outro, em paralelo após a Fase 1. Quem fica com qual? Preencher também a coluna "Responsável" do `CONTRATOS.md` e do `README.md`. Resposta: Ricardo fica com as fases 2+3 (relato + moderação) e José fica com as fases 4+5 (consulta + mapa).
12. O **FI-01 de cada integrante** (seções 7 e 8 no nível do módulo) é pré-requisito do README. Quando fica pronto? Resposta: O FI-01 de Ricardo já está no repositório.
13. **Datas das entregas intermediárias** ("a cada seção de implementação"): há datas fixas da disciplina? Hoje o roadmap usa Fase 1 → 03/12, 2 → 07/12, 3 e 4 → 10/12, 5 → 14/12 e entrega final → 17/12. Resposta: Pode utilizar as datas definidas no roadmap.

### B2. Autenticação e papéis (Fase 2) 🟡

14. O cadastro exige **confirmação de e-mail**? Sugestão: não, para caber no prazo. Resposta: Não exige confirmação de e-mail na v0.1 para simplificar o fluxo e caber no prazo.
15. **Expiração do token** JWT. Sugestão: 24 h, sem refresh token. Resposta: Concordamos com expiração de 24 horas sem refresh token para a v0.1.
16. Como nasce o **primeiro moderador**? Sugestão: comando de linha (`make criar-moderador EMAIL=…`), sem tela. Quem serão os moderadores na demonstração? Resposta: Sim, o primeiro moderador será criado via CLI (`make criar-moderador EMAIL=…`). Os moderadores na demonstração serão Ricardo e José.
17. **Exclusão de conta:** o schema hoje impede apagar um usuário que tem relatos (`ON DELETE RESTRICT`). Na v0.1 a exclusão de conta fica **fora do escopo**, ou o relato vira anônimo quando a conta é apagada? Resposta: Na v0.1 a exclusão de conta fica fora do escopo, mantendo a regra atual `ON DELETE RESTRICT` do schema.

### B3. Relato anônimo (Fase 2) 🟡

18. Quem cria a conta **Cloudflare** (gratuita) para obter as chaves do **Turnstile** (site key + secret)? Resposta: Ricardo criará a conta gratuita no Cloudflare e compartilhará as chaves (Site Key e Secret Key) com o José.
19. Limite anônimo de **5 relatos/hora por IP** (REQ-07): está bom? (Atrás do proxy do Render, o IP vem do `X-Forwarded-For`.) Resposta: Sim, o limite de 5 relatos/hora por IP (lendo o cabeçalho `X-Forwarded-For` atrás do proxy do Render) está adequado.
20. Telas **R03/R04** ainda divergem do contrato: R03 exige login e usa `descricao_opcional`; R04 cita 202/201. Podemos ajustar o texto das telas para: anônimo permitido com captcha, campo `descricao` e resposta 202? Resposta: Sim, aprovado ajustar as especificações das telas R03/R04 para refletir exatamente o contrato: envio anônimo permitido com captcha Turnstile, campo `descricao` e status HTTP 202 (processamento assíncrono via fila).

### B4. Fotos 🟡

21. O README cita fotos do ponto ("não podem expor pessoas"), mas o contrato **não tem fotos**. Para a v0.1: fotos **fora do escopo**, ou entram (com armazenamento privado e moderação)? Sugestão: fora, pelo prazo. Resposta: Fotos ficam fora do escopo da v0.1 para priorizar o fluxo principal de relatos georreferenciados, moderação e mapa dentro do prazo.

### B5. Confiabilidade (Fase 3) 🟢

22. Confirmam os parâmetros da ADR-0004? Pesos: logado 1,0, anônimo 0,5, semente OSM 0,3. Raio de concordância 15 m. Meia-vida 180 dias. Resposta: Sim, confirmados todos os parâmetros da ADR-0004 (pesos 1,0 / 0,5 / 0,3, raio de concordância de 15 m e meia-vida de 180 dias).

### B6. Semente OSM e categorias (Fase 4) 🟡

23. **Conflito de categorias:** o contrato só tem `rampa`, `piso_tatil`, `elevador` e `banheiro`. A maior parte do corpus OSM é `wheelchair=yes|limited|no` (acesso geral ao local), e o gabarito usa `acesso_geral`. Escolham:
    * \[x\] (a) acrescentar a categoria `acesso_geral` ao contrato e ao schema
    * \[ \] (b) importar só os itens que mapeiam para as 4 categorias e descartar o resto
    * \[ \] (c) outra: \__\_ Resposta: Opção (a) — acrescentar `acesso_geral` (e `barreira_fisica` ou mapeamento de status negativo) ao contrato e ao schema, pois a maior parte dos 433 registros reais coletados em João Pessoa usa tags `wheelchair=yes|limited|no` e seria descartada na opção (b).
24. Tabela de mapeamento tag OSM → categoria. Proposta: `tactile_paving=yes` → `piso_tatil`, `kerb=lowered|flush` e `ramp=yes` → `rampa`, `toilets:wheelchair=yes` → `banheiro`. E `wheelchair=no|limited`: entram como relato de barreira ou são descartados? Resposta: Entram na base como relato de barreira/acesso restrito (`wheelchair=no` como barreira física e `wheelchair=limited` como acesso parcial/pendente de revisão), preservando o dado para que o usuário saiba onde há impedimento.
25. A coleta (Trabalho 2) ainda vai mudar o `corpus.jsonl`? A semente deve ler **qual versão** e **quando**? O gabarito tem 39 itens e o script prevê 40: é intencional? Resposta: O `corpus.jsonl` (433 itens) e o `dados.jsonl` (enriquecido) do Trabalho 2 já estão concluídos e versionados na pasta `coleta/`; a semente deve ler o `coleta/dados.jsonl` (ou o SQL gerado em `coleta/carga/seed_rampa.sql`) já na Fase 4. Sobre o gabarito: o `sortear_gabarito.py` sorteou exatamente 40 itens (conferir se não houve quebra de linha acidental na última linha ao editar manualmente, ajustando para 40 linhas se necessário).

### B7. Mapa e gestor (Fase 5) 🟢

26. **Regiões** para agregação: bairros de João Pessoa. Fonte dos polígonos: OSM (`boundary=administrative`, `admin_level=10`)? IBGE? Prefeitura? Resposta: OSM (`boundary=administrative`, `admin_level=10` em João Pessoa via Overpass/GeoJSON) ou malha oficial de bairros do IBGE/PMJP em GeoJSON estático versionado no repositório para não depender de consulta externa em tempo de execução.
27. Formato de exportação para o gestor: CSV e GeoJSON bastam? Algum gestor/órgão real para validar? Resposta: Sim, CSV e GeoJSON bastam para a v0.1. Não há órgão gestor externo formalmente vinculado para validação nesta entrega.

### B8. Qualidade e medição (Fase 6) 🟢

28. O p95 < 500 ms (cenário 4) será medido **localmente** (`docker compose`) por causa do cold start do Render, como diz a ADR-0005. A disciplina aceita? Resposta: Sim, conforme registrado na ADR-0005, a medição local via `docker compose` isola a latência da aplicação do cold start da instância gratuita do Render.
29. Há exigência de **cobertura mínima** de testes ou de formato de relatório de desempenho? Resposta: A disciplina não exige uma porcentagem mínima fixa de cobertura de testes nem um template rígido; basta comprovar nos logs/relatório em Markdown que os testes passam no CI e que o cenário de carga atende ao p95 < 500 ms.

---

*Gerado em 2026-11-30 ao pausar após o plano 01-02. Próximo passo, depois das respostas 🔴: `/paul:plan` para o 01-03.*