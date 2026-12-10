## R03 Formulário de Categoria
**Superfície ator:** Web Mobile, Cidadão
**Objetivo:** Coletar a tipificação do relato de acessibilidade no ponto geográfico escolhido.
**Chega de / vai para:** Chega de R02 -> Vai para R04 (Confirmação)
**Mostra:** Mini-mapa estático com o pino escolhido em R02; lista de categorias disponíveis (Rampa, Piso Tátil, Elevador, Banheiro).
**Coleta:** `categoria` (enum, obrigatório), `descricao` (texto, opcional, até 500 caracteres) e, se o usuário não estiver logado, `captcha_token` (widget Cloudflare Turnstile).
**Ações:** 
  - Selecionar Categoria -> Habilita botão Enviar
  - Tocar em "Enviar" -> Efetua a requisição de ingestão -> Direciona para R04
  - Tocar em "Voltar" -> Retorna para R02
**Estados:** 
  - `carregando`: botão Enviar em estado de *loading* durante requisição.
  - `sucesso`: transição para R04.
  - `erro`: *toast* vermelho indicando falha na API ou falta de internet.
**Regras:** Envio permitido com login (peso maior na confiabilidade) ou anônimo; no anônimo, o captcha Turnstile é obrigatório e vale o limite de 5 relatos/hora por IP (REQ-06, REQ-07). A categoria é obrigatória.
**Requisitos contrato:** REQ-02, REQ-03, REQ-06, REQ-07 | `POST /api/relatos` → 202
**Acessibilidade:** Labels claros nas categorias para leitores de tela; contraste adequado nos botões de seleção.