# Perguntas para o grupo — recorte de escopo e componentes (Fases 2–6)

**Para:** Ricardo e José · **Data:** 2026-12-15 · **Entrega final:** 2026-12-17

**Onde estamos:** a Fase 1 (Fundação) está fechada e publicada. CI com 4 checks obrigatórios, PR vermelho
bloqueado ([#4](https://github.com/ddea-ufpb/rampa/pull/4)), deploy só com CI verde.

- Web: https://rampa-web-tau.vercel.app
- API: https://rampa-k7zy.onrender.com/api/saude (`db ok`, `redis ok`)

No repositório, os quatro módulos (`modulos/relato`, `moderacao`, `consulta`, `mapa`) só têm o router
vazio, e `web/` só tem a página inicial. As metas das Fases 2 e 4 (13/12) já passaram. **Restam 2 dias.**
Sem recorte, não cabe.

**Como responder:** direto neste arquivo, na linha `Resposta:`, numa branch nova (ex.: `respostas-ricardo`, `respostas-jose`) com PR para a `main`; dá para editar pelo próprio GitHub (lápis → "Create a new branch").
Quase toda pergunta já traz uma **proposta**; se concordar, basta responder `OK`.

Legenda: 🔴 bloqueia o planejamento de hoje · 🟡 bloqueia a fase do módulo · 🟢 pode esperar

---

## Parte G — Geral (os dois)

### G1. Trabalho local não enviado 🔴

1. Vocês têm código de relato, moderação, consulta, mapa ou telas que ainda não está no GitHub? Se sim,
   façam push numa branch (pode estar quebrado) e digam o nome da branch.
   - Ricardo — Resposta: Não, não há código de relato/moderação fora do GitHub.
   - José — Resposta:

### G2. A entrega de 17/12 🔴

2. O que exatamente é entregue e avaliado em 17/12: repositório, demonstração ao vivo, apresentação,
   relatório? **Até que horas?** Resposta: Conforme alinhado com o professor, o prazo foi reajustado e não precisamos mais nos preocupar com o deadline de 17/12.
3. A disciplina exige as **10 telas** implementadas, ou as telas do Trabalho 1 eram só especificação e
   basta o fluxo funcionando? Resposta: Serão entregues as **10 telas** implementadas conforme o escopo completo.
4. Cada um tem quantas horas disponíveis em 15, 16 e 17/12?
   - Ricardo — Resposta: Todo o período da tarde para os três dias
   - José — Resposta:

### G3. Recorte de escopo 🔴

Marquem cada linha: **mantém**, **corta** ou **simplifica (como?)**. A proposta tenta preservar o
envelope que a disciplina exige **por módulo**: persistência, API com contrato, componente concorrente,
desempenho medido e testes.

| # | Item | Módulo | Proposta | Resposta |
|---|---|---|---|---|
| 1 | Registro/login com JWT (R01) | relato | Mantém | Mantém |
| 2 | `POST /relatos` → 202 + stream Redis + consumidor que grava `pendente` | relato | Mantém (é o componente concorrente) | Mantém |
| 3 | Relato anônimo com Turnstile + 5/h por IP (429) | relato | Mantém (REQ-06/07) | Mantém |
| 4 | R02 seleção no mapa + R03 formulário + R04 confirmação | relato | Mantém | Mantém |
| 5 | R05 Meus relatos (`GET /relatos/meus`) | relato | **Corta** (endpoint fica, tela sai) | **Mantém** (com o reajuste de prazo e entrega das 10 telas) |
| 6 | Fila FIFO + aprovar/rejeitar (M01) | moderacao | Mantém | Mantém |
| 7 | M02 auditoria com mini-mapa e atalhos A/R/Esc | moderacao | **Simplifica**: detalhe na própria M01, sem atalhos | **Mantém** (como tela M02 dedicada para fechar as 10 telas) |
| 8 | Duplicata 15 m + confiabilidade (ADR-0004) | moderacao | Mantém (REQ-08/09) | Mantém |
| 9 | `GET /relatos` por bbox/raio + categorias; `GET /relatos/{id}` | consulta | Mantém | Mantém |
| 10 | Semente OSM (433 pontos) + migration 0002 (categorias novas) | consulta | Mantém | Mantém |
| 11 | C01 mapa + C02 detalhe + C03 filtros | consulta | Mantém; **corta** modo offline/cache do C01 | Mantém (corta apenas modo offline/cache) |
| 12 | Locust p95 < 500 ms em `GET /relatos` | consulta | Mantém (local, como na ADR-0005) | Mantém |
| 13 | Agregação por bairro (`GET /mapa/regioes`) | mapa | Mantém | Mantém |
| 14 | Exportação CSV + GeoJSON | mapa | Mantém | Mantém |
| 15 | Visão do gestor | mapa | **Simplifica**: tabela por bairro + 1 gráfico de barras, sem mapa coroplético | **Mantém** (como tela dedicada para fechar as 10 telas) |
| 16 | Carga 500 req/s sem perda (Fase 6) | relato | Mantém, medido localmente | Mantém |
| 17 | PWA / service worker | web | **Corta** | Corta |

### G4. Quem roda o ciclo PAUL de cada módulo 🔴

5. O README diz que cada módulo roda Plan → Audit → Apply → Unify. Cada um roda os planos dos próprios
   módulos (com o Claude na sua máquina), ou os planos saem daqui e vocês executam/revisam?
   Resposta: Os planos podem sair daqui (ou serem gerados por cada um na própria máquina) e cada um executa e revisa os próprios módulos.

### G5. Merge e revisão 🟡

6. A `main` exige 1 aprovação, e **só os merges do Ricardo publicam na Vercel** (os merges de outra
   pessoa deixam o job `deploy` vermelho e não publicam o frontend). Proposta: José abre PR → Ricardo
   aprova e faz merge; PR do Ricardo → José aprova, Ricardo faz merge. Ricardo consegue fazer merge
   várias vezes por dia em 15–17/12? Resposta: OK. Consigo aprovar e fazer os merges na `main` várias vezes ao dia.

### G6. Frontend compartilhado (`web/`) 🔴

Os dois módulos de cada um têm telas no mesmo app React. Sem uma base comum, vai haver conflito.

7. Proposta: **José** monta primeiro a base (React Router, componente de mapa react-leaflet com
   atribuição OSM, cliente HTTP com `VITE_API_URL`, layout), porque C01 é a tela inicial. Ricardo
   reutiliza o componente de mapa em R02 e, até lá, desenvolve contra o mock do contrato
   (`prism mock arquitetura/contratos/openapi.yaml`, duplo C4). OK? Resposta: OK (por mim, Ricardo, fechado; aguardando confirmação do José).
8. A API precisa liberar CORS para `https://rampa-web-tau.vercel.app` (e `http://localhost:5173`) e a
   Vercel precisa de `VITE_API_URL=https://rampa-k7zy.onrender.com/api`. Quem configura no painel da
   Vercel (Ricardo é o único com acesso)? Resposta: Ricardo já configurou `VITE_API_URL=https://rampa-k7zy.onrender.com/api` no painel da Vercel e liberará o CORS na API para `https://rampa-web-tau.vercel.app` e `http://localhost:5173`.

### G7. Cold start na demonstração 🟢

9. A primeira chamada à API levou **53 s** (o plano free do Render hiberna após 15 min sem uso).
   Proposta: abrir `/api/saude` uns 2 minutos antes de demonstrar; sem ping automático. OK?
   Resposta: OK.

### G8. FI-01 🟡

10. As seções 7 e 8 do `FI-01_Ricardo.md` estão vazias e o FI-01 do José não existe. As respostas das
    Partes R e J abaixo (concorrência, desempenho, dados) são o conteúdo dessas seções. Podemos montar a
    partir delas um rascunho para cada um revisar? Até quando precisa estar pronto? Resposta: OK, pode gerar o rascunho a partir das respostas para revisarmos e fecharmos antes da entrega final.

---

## Parte R — Ricardo: relato (Fase 2) e moderação (Fase 3)

### R-a. Relato 🟡

11. **Onde roda o consumidor da fila.** O Render free só tem um serviço web (worker separado é pago).
    Proposta: o consumidor roda **dentro do processo da API** como tarefa de fundo (lifespan do FastAPI),
    lendo o stream `relatos:ingestao` com *consumer group* (`XREADGROUP`), gravando com
    `INSERT … ON CONFLICT (id) DO NOTHING` (idempotente) e só depois `XACK`. Se o processo cair, a
    mensagem não confirmada é reprocessada (`XAUTOCLAIM`). OK? Resposta: OK.
12. **Turnstile:** a conta Cloudflare já existe? Proposta: site key em `VITE_TURNSTILE_SITE_KEY`
    (Vercel), secret em `TURNSTILE_SECRET` (Render); em teste e desenvolvimento, as chaves de teste
    oficiais da Cloudflare (sempre passam / sempre falham). Já estão cadastradas? Resposta: OK. Conta Cloudflare criada, widget configurado para `rampa-web-tau.vercel.app` e `localhost`, e chaves `VITE_TURNSTILE_SITE_KEY` (Vercel) e `TURNSTILE_SECRET` (Render) já cadastradas.
13. **IP para o limite anônimo:** usar o **último** valor de `X-Forwarded-For` (o que o proxy do Render
    acrescenta), não o primeiro (o cliente forja). OK? Resposta: OK.
14. **Peso do relato:** o relato de um usuário logado tem peso 1,0 e o anônimo 0,5. O peso é gravado no
    relato na hora da ingestão (coluna `anonimo` já existe), e a moderação o lê. OK? Resposta: OK.
15. **Desempenho medido do relato:** Locust contra `POST /relatos` local, subindo até 500 req/s por
    1 min, e depois conferir que `XLEN`/linhas no banco = requisições 202 (0 perdas). OK? Resposta: OK.

### R-b. Moderação 🟡

16. **Dois moderadores decidem o mesmo relato ao mesmo tempo:** o schema já impede duas decisões; o
    segundo `PATCH` recebe **409** (já está no contrato). Esse é o componente concorrente da moderação.
    OK? Resposta: OK.
17. **Fila "em tempo real" (M01):** proposta: recarregar a cada 15 s (polling), sem WebSocket/SSE. OK?
    Resposta: OK.
18. **Duplicatas no mapa:** quando dois relatos aprovados da mesma categoria estão a ≤ 15 m, o mapa mostra
    **um pino** (o mais recente, com a confiabilidade do grupo) ou **todos**? Hoje a view
    `relatos_publicos` devolve todos, e o José precisa saber. Proposta: um pino por grupo. Resposta: OK (um pino por grupo).
19. **Quando recalcular:** a confiabilidade (concordância) é recalculada só na aprovação, para todos os
    relatos do grupo, e `ultima_confirmacao` do grupo vira a data da aprovação; o decaimento é aplicado na
    leitura pela view. OK? Resposta: OK.
20. **Autor na moderação:** M01/M02 mostram o e-mail de quem relatou (ou "Anônimo"). Só o moderador vê.
    OK, ou mostrar só "Logado"/"Anônimo"? Resposta: OK (mostrar o e-mail para o moderador, ou "Anônimo").

---

## Parte J — José: consulta (Fase 4) e mapa (Fase 5)

### J-a. Ambiente 🔴

21. SO e Docker que você usa? Já rodou `make up && make migrate && make test`? Resposta:

### J-b. Semente OSM e categorias 🟡

22. **Quem escreve a confiabilidade da semente.** O contrato diz que só a moderação escreve
    confiabilidade, mas a carga da semente é da consulta. Proposta: a carga grava a semente como
    `aprovado`, `origem = osm_semente`, e a confiabilidade vem de uma **função da moderação**
    (`calcular_confiabilidade(pesos, ultima_confirmacao)`) chamada pela carga, nunca recalculada na
    consulta. Ricardo e José, OK? Resposta: OK (Ricardo). [Aguardando José]
23. **`wheelchair=limited`:** na resposta anterior ficou "acesso parcial/pendente de revisão". Na prática:
    (a) entra como `aprovado` na categoria `acesso_geral` com descrição "acesso parcial"; (b) entra como
    `pendente` e vai para a fila do moderador (enche a fila com dezenas de itens OSM); (c) fica de fora.
    Proposta: (a). Resposta:
24. **Categorias novas no relato:** depois da migration 0002, o formulário R03 também oferece
    `acesso_geral` e `barreira_fisica`, ou só a semente usa essas categorias? (Afeta o Ricardo e o
    `maxItems: 4` do filtro de categorias no contrato, que vira 6.) Proposta: R03 também oferece.
    Resposta: OK (Ricardo — R03 também oferece as duas categorias). [Aguardando José]

### J-c. Consulta 🟡

25. **Componente concorrente da consulta** (cada módulo precisa do seu). A consulta só lê; proposta:
    cache em Redis das respostas por área (célula do bbox arredondado + categorias) com proteção contra
    *stampede*: só uma requisição recalcula a célula expirada, as outras esperam (lock `SET NX`). Outra
    ideia sua? Resposta:
26. **Limite de pinos:** `GET /relatos` devolve no máximo quantos itens? Proposta: 500, ordenados por
    confiabilidade; o C01 já limita a área a 5 km. Resposta:
27. **Desempenho medido:** Locust local em `GET /relatos` com a semente + 10 000 relatos sintéticos,
    50 usuários simultâneos, 2 min, meta p95 < 500 ms. OK? Resposta:
28. **C02 mostra "autor (anonimizado ou primeiro nome)"**, mas o REQ-11 proíbe autor em rota pública e a
    view não tem autor. Proposta: tirar o autor do C02 e mostrar a origem ("Relato de usuário" ou
    "Dado externo — OpenStreetMap"). OK? Resposta:

### J-d. Mapa e gestor 🟢

29. **Bairros:** escolher agora uma fonte só. Proposta: OSM `boundary=administrative` +
    `admin_level=10` em João Pessoa, exportado uma vez para `modulos/mapa/dados/bairros.geojson`
    (ODbL, com atribuição). Resposta:
30. **Visão do gestor é pública?** Não existe papel "gestor" (só `cidadao` e `moderador`), e o README diz
    que a contagem por região é pública. Proposta: pública, sem login. Resposta:
31. **O que agregar por bairro:** proposta: total de pontos e de barreiras (`barreira_fisica` +
    `wheelchair=no`) por categoria e confiabilidade média. Resposta:
32. **Componente concorrente do mapa:** proposta: agregação em *materialized view* atualizada com
    `REFRESH MATERIALIZED VIEW CONCURRENTLY` em tarefa de fundo, sem bloquear quem está lendo. Outra
    ideia sua? Resposta:

---

## Parte E — Entrega (Fase 6) 🟢

33. Quem tira o print do PR #4 (CI vermelho + merge bloqueado) para a entrega? Resposta: Ricardo tira o print do PR #4.
34. README final: precisa de seção de desempenho (p95 medido, carga 500 req/s) e de instruções de uso,
    ou isso vai num relatório separado? Resposta: Colocar diretamente no `README.md` final (seção de desempenho com p95/500 req/s e instruções de uso) para centralizar e evitar trabalho duplicado.

---

*Gerado em 2026-12-15 após o fechamento da Fase 1. Depois das respostas 🔴: `/paul:plan` da Fase 2
(Ricardo) e da Fase 4 (José), em paralelo.*
