**DINF00071 · DESENVOLVIMENTO DIRIGIDO POR ESPECIFICAÇÃO COM AGENTES**

**FI-01 — Formulário de Ideação**

Insumo do /paul:init e da primeira sessão de /paul:plan

| Nome | Ricardo da Silva Júnior |
| :---- | :---- |
| **Projeto** | Rampa |
| **Data** | 23/09/2026 |
| **Repositório** | ddea-ufpb/rampa |

| *A regra que organiza este formulário inteiro:* *O que você não escrever aqui, o agente vai inventar. Ele não deixa campo vazio — preenche com o que é plausível para projetos parecidos com o seu, e o que ele inventa entra no PROJECT.md com a mesma aparência de decisão que aquilo que você decidiu.* |
| :---- |

**Como preencher**

Escreva nos campos e tabelas em branco. Campos marcados com \[OBR\] são obrigatórios pelo envelope da disciplina. A seção 11 alimenta o /paul:plan — leia-a antes de começar, porque ela muda o que você escreve nas anteriores.

Se você não souber responder algo, escreva que não sabe e por quê. Uma lacuna declarada vale mais que um palpite disfarçado de decisão — e é isso que a rubrica premia (seção 12).

*Entrega: este documento preenchido \+ versão em FI-01.md na raiz do seu repositório.*

# **1\. Identidade**

## **1.1 Nome do projeto**

| Rampa |
| :---- |

## **1.2 Uma frase**

O que o sistema é, sem adjetivo e sem promessa.

| *Teste: se der para trocar o nome do seu projeto pelo de outro e a frase continuar verdadeira, ela está genérica demais.* |
| :---- |

| Mapa colaborativo de acessibilidade urbana. |
| :---- |
|  |

## **1.3 Tipo**

(X) aplicação          (  ) outro: \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_

# **2\. Problema**

## **2.1 O problema, em três frases**

Quem sofre · o que falha hoje · qual é a consequência.

| *Não cite solução. Se a frase começar com "um sistema que", recomece.* *O problema existe hoje, mesmo que o seu projeto nunca seja construído.* |
| :---- |

| Pessoas com deficiência, cuidadores e gestores urbanos sofrem com a falta de informações sobre a acessibilidade |
| :---- |
| de espaços públicos, como rampas, piso tátil, elevadores e banheiros. Hoje, indivíduos que passam por essa realidade |
| tendem a ir a locais sem saber de fato se há recursos acessibilidade, no qual nem sempre está disponível. Como |
| consequência, a mobilidade urbana dessas pessoas é limitada, o que dificulta também o planejamento de gestores e cuidadores. |

## **2.2 Como o problema é resolvido hoje (mesmo que mal)**

| Normalmente por informações de outras pessoas ou, no caso de um estabelecimento, perguntando antecipadamente |
| :---- |
| a um funcionário do local. |

## **2.3 Por que a solução atual não basta**

| Pois tira totalmente a autonomia do indivíduo, que vai depender de informações de terceiros (que nem sempre estão  |
| :---- |
| corretas) e de planejamentos exaustivos. |

## **2.4 O que acontece se ninguém fizer nada**

| As pessoas com deficiência continuarão sendo excluídas do espaço urbano e seus gestores e cuidadores vão |
| :---- |
| permanecer sem as informações que precisam para aplicar melhorias e auxiliar esses indivíduos.  |

# **3\. Usuários e partes afetadas**

## **3.1 Usuários — quem opera o sistema**

| Papel | O que precisa fazer | Contexto de uso (onde, quando, dispositivo) | Autenticação |
| :---- | :---- | :---- | :---- |
| Cidadão (Relator) | Reporta a acessibilidade de um local, por geolocalização e categoria | Na rua, a qualquer momento, pelo smartphone | Sim |
| Consumidor | Consultar o mapa, filtrar por acessibilidade ou buscar rotas | Em casa ou na rua, a qualquer momento, pelo smartphone | Não obrigatório para consulta |
| Moderador  | Analisar coerência dos relatos e garantir a qualidade do sistema | Em casa ou no escritório, em horário de trabalho, no desktop | Sim |

## **3.2 Partes afetadas que não são usuárias**

**\[OBR\] — pelo menos duas**

| *Quem sofre consequência do sistema sem nunca operá-lo: vizinhos, terceiros retratados em dados, quem é excluído por não ter o dispositivo, o servidor cujo desempenho passa a ser medido.* |
| :---- |

| Quem | Que consequência sofre | Consentiu? |
| :---- | :---- | :---- |
| Donos de estabelecimentos comerciais | Podem ser expostos de forma positiva ou negativa dependendo da acessibilidade do local | Não |
| Prefeitura ou Órgãos Públicos | Pressão popular solicitando por obras e manutenções | Não |
|  |  |  |

# **4\. Proposta e features**

## **4.1 Como o sistema intervém**

| Fornece uma plataforma para ingestão de relatos e consultas geoespaciais, permitindo saber o que há de acessível |
| :---- |
| próximo ao usuário. |
|  |

## **4.2 Features — cada uma com o ator que a usa**

| \# | Feature | Ator | No MVP? |
| :---- | :---- | :---- | :---- |
| *1* | Reportar acessibilidade geolocalizada por categoria | Cidadão | Sim |
| *2* | Aprovar ou rejeitar relatos dos cidadãos | Moderador | Sim |
| *3* | Visualizar mapa e filtrar por tipo de acessibilidade | Consumidor | Sim |
| *4* | Enriquecimento de dados via OpenStreetMap | Sistema | Não |
| *5* |  |  |  |

## **4.3 Fatia mínima do MVP — quais features, e por que essas**

| *A fatia mínima é o menor conjunto que já entrega valor a alguém. Não é "a primeira metade".* |
| :---- |

| O cidadão gerar um relato geolocalizado e o dado aparecer no mapa com filtro selecionado. Dessa forma, será  |
| :---- |
| possível validar os dados enviados pelos usuários e a também a funcionalidade de localização. |
|  |

## **4.4 Aposta central**

A frase que, se for verdadeira, faz o resto do projeto fazer sentido.

| *Exemplo real (Sentinela): atrito zero para o cidadão — qualquer fluxo de cadastro derruba a taxa de relato, que é a variável a maximizar. Dessa frase decorrem o anonimato, o modelo de dados e metade das decisões técnicas.* |
| :---- |

| A disposição e colaboração da comunidade em relatar os diversos pontos que disponibilizam ou não de acessibilidade. |
| :---- |
|  |

# **5\. Fora de escopo**

**\[OBR\] — pelo menos quatro itens, cada um com motivo**

| *Item sem motivo volta sorrateiramente no meio do semestre. O motivo é o que segura.* *Prazo é um motivo válido — desde que escrito.* |
| :---- |

| O que o sistema NÃO faz | Por quê |
| :---- | :---- |
| Aplicativo mobile nativo (Android/iOS) | Por conta do curto prazo. Uma aplicação web responsiva já atende os requisitos. |
| Moderação automatizada por IA | A moderação manual garante uma melhor viabilidade para os usuários. Além de que para aplicar este tipo de automatização é necessário um conhecimento prévio e bem consolidado da área de IA, que é o que eu não tenho no meu repertório. |
| Navegação curva-a-curva | Demanda tempo e recurso para ser aplicado |
| Enriquecimento obrigatório de dados com OpenStreetMap | É opcional e aumentaria a complexidade do MVP |
|  |  |

# **6\. Stack proposta**

Proponha a stack que você sabe usar. A disciplina não impõe linguagem nem framework — impõe que a escolha seja sua, justificada, e compatível com o envelope da seção 7\.

| *Declarar domínio baixo NÃO reduz nota. Esconder, sim — porque aparece como incoerência entre a stack e as tarefas, e aparece tarde.* *Justificativa de catálogo não conta: "é rápido", "é popular", "todo mundo usa" descrevem o mercado, não o seu problema.* |
| :---- |

| Camada | Tecnologia escolhida | Por que essa | Domínio (alto / médio / nenhum) |
| :---- | :---- | :---- | :---- |
| *Linguagem principal* | Python | É a linguagem que já tenho um certo nível de conhecimento e a que consigo ler melhor de acordo com o que o agente gerar. | Médio |
| *Framework / runtime* | FastAPI ou Flask | São as que são compatíveis com o Python e talvez sejam mais fáceis de utilizar. | Nenhum |
| *Persistência* | PostgreSQL | Já tive o mínimo de contato em projetos e também acredito que é a melhor opção para o sistema. | Pouco |
| *Interface (se houver)* | HTML/CSS/JS | São básicas e também já tenho um bom conhecimento sobre elas. | Médio |
| *Concorrência / filas* | Redis | Ideal para moderação e ingestão de relatos, além da integração com Python. | Nenhum |
| *Testes* | Pytest | É o framework padrão para testes com Python. | Nenhum |
| *Medição de desempenho* | Locust | Por ser feito em Python, facilita a criação de testes para validar as consultas. | Nenhum |
| *Empacotamento / execução* | Docker | Ideal pois garante que a API e o banco de dados rodem de forma consistente independente da máquina. | Nenhum |

## **6.1 Alternativa considerada e descartada, com o motivo**

| Utilizar TypeScript/JavaScript e Node.js como linguagem principal e runtime. Já utilizei o JS, porém apenas sei o básico |
| :---- |
| e não serviria como linguagem principal para mim. No caso do Node.js, já fiz parte de um projeto que utilizava, mas não cheguei a ter contato diretamente. |

## **6.2 O que nesta stack eu ainda não sei fazer — e onde isso vai aparecer no projeto**

| Existem muitas linguagens da stack que eu não tenho domínio, mas se for para escolher uma, acredito que  |
| :---- |
| framework/runtime é a que eu vá ter mais dificuldade, por ser uma camada fundamental que eu tenho pouquíssimo |

conhecimento sobre. Acredito que logo na fase inicial de desenvolvimento do projeto eu tenha problemas com relação a essa camada, mais especificamente na configuração do servidor web e na conexão com o banco de dados.

# **7\. Envelope não-funcional da disciplina**

**\[OBR\] — todos os cinco itens**

Descreva onde no seu sistema cada um vive. Não repita o enunciado.

| Item | Onde vive no meu sistema |
| :---- | :---- |
| *Persistência* |  |
| *API com contrato* |  |
| *Componente concorrente* |  |
| *Desempenho medido* |  |
| *Testes* |  |

## **7.1 A concorrência, em detalhe**

**\[OBR\]**

| *Ela precisa sair do problema, não ser colada depois. Se a única resposta for "vou usar threads em algum lugar", o projeto ainda não tem componente concorrente.* *Travou? Comece pelo recurso compartilhado: todo sistema tem algo que dois fluxos querem ao mesmo tempo — um contador, uma fila, uma linha de tabela, um arquivo.* |
| :---- |

| Pergunta | Resposta |
| :---- | :---- |
| *Que trabalho acontece ao mesmo tempo?* |  |
| *Que recurso é compartilhado entre esses trabalhos?* |  |
| *O que NUNCA pode acontecer? (segurança)* |  |
| *O que TEM que acabar acontecendo? (vivacidade)* |  |

## **7.2 O desempenho, em detalhe**

**\[OBR\]**

| Pergunta | Resposta |
| :---- | :---- |
| *Que operação vai ser medida?* |  |
| *Sob que carga? (volume, requisições simultâneas)* |  |
| *Como a carga será gerada?* |  |

*Baseline ainda não medido — a meta numérica entra depois de medir, não agora.*

# **8\. Dados, privacidade e impacto**

**\[OBR\]**

Formato da disciplina: dado identificado → mitigações que viram restrição técnica → o que fica em aberto.

## **8.1 Que dados o sistema toca**

| Dado | De quem | Sensível? | Por que é necessário |
| :---- | :---- | :---- | :---- |
|  |  |  |  |
|  |  |  |  |
|  |  |  |  |
|  |  |  |  |

## **8.2 O dado mais sensível do meu sistema — e por quê**

|  |
| :---- |
|  |

## **8.3 Mitigações**

| *"Ter cuidado com privacidade" não é mitigação. "Não expor coordenada exata na camada pública; a API pública devolve o identificador da célula" é — e muda o schema.* *Sinal de excelência: uma mitigação que preserva a função em vez de amputá-la.* |
| :---- |

| Mitigação | O que ela muda na especificação |
| :---- | :---- |
|  |  |
|  |  |
|  |  |

## **8.4 Consequências não pretendidas**

Pelo menos três, e o que fazer com cada uma.

| Consequência não pretendida | Ampliar / mitigar / evitar | Como |
| :---- | :---- | :---- |
|  |  |  |
|  |  |  |
|  |  |  |

## **8.5 O que fica em aberto — decisão de dados que você ainda não tomou, e quando vai tomar**

|  |
| :---- |
|  |

# **9\. Modelo de dados**

Entidades principais. Não precisa estar completo; precisa estar honesto.

| Entidade | Campos-chave | Relações |
| :---- | :---- | :---- |
| Relato | ID, Categoria (rampa, piso tátil, etc), Latitude, Longitude, Status (pendente/aprovado) | Pertence a um usuário |
| Usuário | ID, Email | Cria relatos |
|  |  |  |
|  |  |  |
|  |  |  |

## **9.1 Uma decisão de modelagem que já tomei, e por quê**

| Usar posições geográficas (latitude e longitude) vinculada ao relato, pois facilitar a consulta de “o que há perto de |
| :---- |
| mim”. |

# **10\. Critérios de sucesso, decisões e restrições**

## **10.1 Métricas de sucesso**

| *Número sem origem vira pergunta na defesa. "Por que 30 segundos?" é a pergunta mais fácil de fazer e a mais difícil de responder depois.* |
| :---- |

| Métrica | Alvo | De onde veio esse número |
| :---- | :---- | :---- |
| Latência da consulta no mapa | \< 500ms | Número padrão para garantir a fluidez na renderização do mapa |
|  |  |  |
|  |  |  |
|  |  |  |

## **10.2 Decisões já tomadas**

Vão direto para a tabela Key Decisions do PROJECT.md.

| Decisão | Justificativa |
| :---- | :---- |
| Lógica de moderação no backend | Para garantir a consistência e segurança dos dados gerados, impedindo que burlem o sistema de aprovação |
|  |  |
|  |  |
|  |  |

## **10.3 Restrições de contexto**

Prazo e carga: disciplina de 60h, MVP fechável no semestre. Recursos: conta Claude Pro; execução parcial com modelo local a partir da Semana 8\.

Outras restrições minhas (infraestrutura, acesso a dados, ambiente):

| Meu conhecimento técnico atual. Serei bastante dependente das LLMs por conta disso. |
| :---- |
|  |

## **10.4 Fonte de dados externa (se houver)**

| Fonte | URL / como acessar | Verifiquei? | Se cair, o projeto ainda existe? |
| :---- | :---- | :---- | :---- |
| OpenStreetMap | [https\://www\.openstreetmap.org/](https://www.openstreetmap.org/) | Não | Sim, é apenas complementar |
|  |  |  |  |

# **11\. Primeira fatia — insumo do /paul:plan**

O /paul:init termina no PROJECT.md. A sessão seguinte abre um plano, e o plano precisa destes quatro elementos. Rascunhe-os aqui.

## **11.1 Objetivo da primeira fatia**

O que vai existir ao fim dela que não existe hoje.

| *Fatia pequena: uma que caiba em uma sessão. Escopo grande demais é o erro mais comum aqui.* |
| :---- |

| Desenvolver uma página web básica com um formulário onde o usuário possa preencher a categoria de acessibilidade |
| :---- |
| e a localização, fazer com que o sistema receba essas informações e salve no banco de dados com o status de  |
| “pendente”. |

## **11.2 Critérios de aceitação**

| *Rascunho provisório — BDD é conteúdo da Semana 3\. O que importa agora é que sejam verificáveis: alguém de fora consegue dizer se passou ou não, sem perguntar sua opinião.* |
| :---- |

| AC-1 |  |
| :---- | :---- |
| *Given* | Usuário está autenticado e envia uma requisição |
| *When* | O sistema recebe a requisição |
| *Then* | A requisição é salva no banco de dados |

| AC-2 |  |
| :---- | :---- |
| *Given* | Um novo relato é salvo no banco de dados |
| *When* | O registro gerado é verificado |
| *Then* | O relato deve estar salvo com o status inicial definido como “pendente” |

## **11.3 Tarefas**

Se você não consegue preencher os quatro campos, a tarefa está vaga demais para ser planejada.

| Tarefa | Arquivos previstos | Ação | Como verificar | Pronto quando |
| :---- | :---- | :---- | :---- | :---- |
| Criar a tabela no branco de dados | schema.sql | Desenvolver código em SQL para criar a tabela de dados | Acessar o PostgreSQL e conferir a tabela e as colunas criadas | For possível inserir uma linha de teste manualmente direto pelo banco |
| Criar a tela de formulário web | index.html, main.js | Criar a interface para que seja possível digitar o dados e enviar | Abrir pelo navegador e testar os campos do formulário | As informações forem captadas ao enviar |
| Criar API para salvar os dados | app.py | Desenvolver o backend para receber os dados e gravar no banco de dados | Preencher o formulário, clicar em enviar e conferir se a linha apareceu no banco. | Os dados aparecerem corretamente na tabela de relatos |

## **11.4 Boundaries — o que NÃO pode ser alterado nesta fatia**

| A renderização do mapa visual e nem o sistema de login.  |
| :---- |
|  |

# **12\. Declaração de lacunas**

**\[OBR\]**

| *Esta é a seção mais importante do formulário e a que mais gente deixa em branco por vergonha.* *Cada linha aqui é uma linha que o agente não vai inventar sem você perceber. Quando o /paul:init preencher esses pontos sozinho, você vai saber exatamente onde olhar — e a auditoria do PROJECT.md começa por aqui.* |
| :---- |

| O que ainda não decidi | Por que ainda não | Quando pretendo decidir |
| :---- | :---- | :---- |
| Qual framework usar (FastAPI ou Flask) | Não tenho conhecimento prévio de nenhum dos dois frameworks | Antes de criar a API |
|  |  |  |
|  |  |  |

# **Checklist antes de entregar**

☐   Nenhum campo obrigatório \[OBR\] ficou vazio.

☐   A seção 2 não menciona solução.

☐   Todo item da seção 5 tem motivo.

☐   A seção 6 declara domínio honesto, inclusive onde ele é baixo.

☐   A concorrência da seção 7.1 sai do problema, com propriedade de segurança nomeada.

☐   A seção 7.2 não fixa meta numérica sem baseline.

☐   Toda mitigação da seção 8.3 tem consequência técnica.

☐   Todo número da seção 10.1 tem origem.

☐   As tarefas da seção 11.3 têm os cinco campos preenchidos.

☐   A seção 12 não está vazia.

| *O circuito avaliado: FI-01 (seu) → /paul:init → PROJECT.md → /paul:plan.* *Na correção do PROJECT.md, a pergunta central é comparativa: o que mudou entre o formulário e o artefato gerado — e você percebeu?* |
| :---- |

