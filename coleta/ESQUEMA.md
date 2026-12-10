# Esquema de Dados Enriquecidos — Projeto Rampa (`dados.jsonl`)

Este documento especifica os campos do arquivo `dados.jsonl` produzido pela Etapa 2 e consumido pelo script `carregar.py`, mantendo compatibilidade com o `CONTRATOS.md` e `openapi-rampa.md` do grupo.

| Campo | Tipo | Obrigatório | Significado e Valores Aceitos |
| :--- | :--- | :--- | :--- |
| `id` | `string` | Sim | Identificador único no formato `rampa-2026-000001`. |
| `texto` | `string` | Sim | Representação textual normalizada enviada ao agente LLM. |
| `campos.osm_ref` | `string` | Sim | Referência original no OpenStreetMap (`node/<id>` ou `way/<id>`). |
| `campos.nome` | `string` | Sim | Nome do estabelecimento/via ou `"Sem nome registrado"`. |
| `campos.tipo_local` | `string` | Sim | Categoria OSM do local (`bus_stop`, `supermarket`, `crossing`, etc.). |
| `campos.latitude` | `float` | Sim | Latitude em graus decimais (6 casas). |
| `campos.longitude` | `float` | Sim | Longitude em graus decimais (6 casas). |
| `campos.tags_acessibilidade` | `object` | Sim | Dicionário chave-valor com as tags brutas normalizadas (`wheelchair`, `tactile_paving`, `kerb`, `ramp`). |
| `campos.observacao` | `string \| null` | Não | Observação adicional extraída da tag `description` ou `wheelchair:description`. |
| `fonte` | `string` | Sim | Arquivo bruto datado e referência OSM de origem. |
| `coletado_em` | `string` | Sim | Data da coleta no formato `AAAA-MM-DD`. |
| `chave` | `string` | Sim | Hash SHA-256 truncado (16 caracteres) para deduplicação idempotente. |
| `enriquecimento.tipo_recurso_ou_barreira` | `string` | Sim | Classificação inferida: `rampa`, `piso_tatil`, `acesso_geral`, `barreira_fisica`, `nao_identificado` ou `""` (se não resolvido). |
| `enriquecimento.confiabilidade` | `string` | Sim | Nível de confiança do registro: `alta`, `media`, `baixa` ou `""` (se não resolvido). |
| `enriquecimento.justificativa` | `string` | Sim | Justificativa textual produzida pelo modelo para auditoria. |
| `enriquecimento.resolvido` | `boolean` | Sim | `true` se o agente encerrou via `registrar`; `false` se estourou o teto de passos. |
| `enriquecimento.motivo_nao_resolvido` | `string \| null` | Não | Motivo técnico caso `resolvido` seja `false`. |
| `enriquecimento.modelo` | `string` | Sim | Tag explícita do modelo local utilizado (`qwen3:1.7b`). |