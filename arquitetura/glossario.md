# Glossário de Negócio - Rampa

- **Relato:** Um registro geolocalizado gerado por um usuário indicando a presença ou ausência de uma estrutura de acessibilidade.
- **Categoria:** Tipificação fixa da acessibilidade relatada (Ex: Rampa, Piso Tátil, Elevador, Banheiro Adaptado).
- **Consumidor:** Ator que acessa a aplicação unicamente para consultar informações no mapa (planejamento ou navegação).
- **Cidadão (Relator):** Ator logado no sistema que submete de forma ativa os formulários de geolocalização.
- **Moderador:** Usuário administrativo com privilégios para aprovar ou rejeitar relatos pendentes antes que sejam expostos ao público geral.
- **Status:** Estado atual do relato no ciclo de vida de moderação (`pendente`, `aprovado`, `rejeitado`).
- **Bounding Box / Raio:** Região delimitadora quadrada ou circular no mapa utilizada para otimizar as consultas espaciais, trazendo apenas os dados próximos à visão atual do usuário.
- **Confiabilidade:** Valor entre 0 e 1 atribuído exclusivamente pelo módulo de moderação a cada ponto aprovado, combinando a concordância entre relatos e o decaimento no tempo (ADR-0004). Consulta e mapa apenas leem.
- **Meia-vida:** Tempo (180 dias) após o qual, sem nova confirmação, a confiabilidade de um ponto cai pela metade.
- **Duplicata / Concordância:** Relatos aprovados da mesma categoria a até 15 m um do outro; são tratados como o mesmo ponto e reforçam sua confiabilidade.
- **Semente:** Pontos importados do OpenStreetMap (`origem = osm_semente`) para demonstrar o sistema antes de haver massa crítica; exibidos na interface como "dado externo".
- **Relato anônimo:** Relato enviado sem login, protegido por captcha e por limite de envios por tempo; tem peso menor na confiabilidade.
