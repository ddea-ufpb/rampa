# Requisitos (Sintaxe EARS)

- **REQ-01** (Ubíquo): O SISTEMA DEVE fornecer uma representação visual (mapa) contendo os relatos de acessibilidade.
- **REQ-02** (Evento): QUANDO o Relator enviar um novo formulário de relato, O SISTEMA DEVE gravar o status do relato inicial como "pendente".
- **REQ-03** (Indesejado): SE um payload de ingestão de relato chegar sem os campos obrigatórios de `latitude`, `longitude` ou `categoria`, ENTÃO O SISTEMA DEVE recusar a requisição com código HTTP 422 Unprocessable Entity.
- **REQ-04** (Estado): ENQUANTO o status de um relato for "pendente" ou "rejeitado", O SISTEMA DEVE ocultá-lo da consulta pública no mapa do Consumidor.
- **REQ-05** (Opcional): ONDE um usuário autenticado possuir o perfil (role) de 'Moderador', O SISTEMA DEVE permitir o acesso à rota de alteração de status (aprovar/rejeitar).
- **REQ-06** (Opcional): ONDE o envio de relato não tiver token de autenticação, O SISTEMA DEVE exigir um `captcha_token` válido, recusando a requisição com HTTP 422 caso ausente ou inválido.
- **REQ-07** (Indesejado): SE uma mesma origem anônima exceder 5 relatos em uma hora, ENTÃO O SISTEMA DEVE recusar novos relatos com HTTP 429 e cabeçalho `Retry-After`.
- **REQ-08** (Evento): QUANDO um relato for aprovado a até 15 m de outro relato aprovado da mesma categoria, O SISTEMA DEVE tratá-lo como concordância (duplicata) e recalcular a confiabilidade do ponto.
- **REQ-09** (Ubíquo): O SISTEMA DEVE decair a confiabilidade de cada ponto com meia-vida de 180 dias contados da última confirmação.
- **REQ-10** (Evento): QUANDO a consulta pública receber `bbox` ou `lat`/`lng`/`raio_m` (raio ≤ 5000 m), O SISTEMA DEVE retornar apenas relatos aprovados contidos na área, filtrados pelas categorias informadas.
- **REQ-11** (Ubíquo): O SISTEMA NÃO DEVE expor a identidade do autor de um relato em nenhuma rota pública.
