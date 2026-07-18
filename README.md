
# CK ATS V2 - Applicant Tracking System

Status Atual: Em Desenvolvimento (Fase 1 Concluída: Core Engine de Triagem e Modelagem de Dados)

## Visão Geral
O CK ATS V2 é um sistema SaaS B2B desenvolvido para otimizar o processo de triagem de currículos. A plataforma utiliza uma abordagem híbrida de Processamento de Linguagem Natural (NLP) e heurística (Expressões Regulares) para automatizar a extração de dados e realizar o cruzamento de competências de forma escalável, reduzindo o custo operacional de infraestrutura e o viés humano.

## Evolução da Arquitetura (V1 para V2)
A primeira versão validou a regra de negócio, mas apresentou limitações de performance e custo na nuvem. A Versão 2 passou por uma refatoração estrutural severa focada em escalabilidade, arquitetura limpa e isolamento de clientes:

1. Otimização de Custos (FinOps) e Extração Nativa
Na V1, o uso exclusivo de LLMs para leitura de documentos gerava alto consumo de tokens e tempo de resposta elevado. Na V2, implementou-se um motor de extração nativo. Dados determinísticos (e-mail, telefone, URLs) são extraídos via Python (Regex). A Inteligência Artificial é acionada estritamente para inferência semântica do bloco de experiência.

2. Sanitização e Integridade de Dados
Para mitigar alucinações da IA e a inserção de dados inconsistentes, foi criada uma camada de higienização (Blacklist). Esse pré-processamento impede a extração de falsas habilidades e palavras restritas, garantindo que o banco de dados permaneça normalizado.

3. Caching Dinâmico de Habilidades
O sistema utiliza a tabela de habilidades como um dicionário dinâmico. O texto do currículo é cruzado localmente com as habilidades já mapeadas. A API externa só é processada mediante a aprovação do candidato neste funil inicial de requisitos mínimos.

4. Performance de I/O e Alta Concorrência
O banco de dados SQLite foi substituído para mitigar gargalos de latência. A V2 opera com MySQL hospedado em um Ubuntu Server, suportando concorrência de leitura e escrita.

5. Arquitetura Multi-Tenant
Transição de um banco de dados monolítico para um modelo de isolamento lógico absoluto. Toda a estrutura transacional está amarrada à chave estrangeira ID_EMPRESA, garantindo a segregação segura dos dados entre diferentes clientes no modelo SaaS.

## O Motor de Triagem (Arquitetura em 4 Camadas)
O pipeline de processamento foi desenhado utilizando o Princípio de Responsabilidade Única (SRP), garantindo tolerância a falhas e explicabilidade dos resultados.

###  Camada 0 - Sanitização, I/O e Persistência Volátil
* **Processamento Local (CPU):** Realiza a ingestão nativa de arquivos nos formatos PDF e DOCX, contando com um **Fallback automático de OCR (Optical Character Recognition)** para extração de texto bruto em currículos enviados como imagem ou PDFs escaneados sem camada de texto selecionável.
* **Higienização e Filtro Imunológico:** O motor normaliza a formatação (conversão para caixa baixa e colapso de quebras de linha duplas) e aplica a verificação da tabela de `TERMOS_BLOQUEADOS` gerenciada pelo RH, limpando o lixo semântico antes de qualquer análise.
* **Ciclo de Vida do Arquivo (RAM vs. Disco):** Para garantir alta concorrência e evitar *memory leaks* no servidor Ubuntu, o binário do arquivo é totalmente liberado da memória RAM volátil assim que o processamento é concluído. Contudo, o arquivo físico é persistido de forma segura no diretório do servidor local e mapeado via banco de dados através da coluna `CURRICULO_PATH`. O documento permanece disponível para consulta contínua do recrutador e só será deletado fisicamente do disco caso ocorra a exclusão explícita do candidato ou do processo seletivo.
  
### Camada 1 (Extração Heurística):
* **Utiliza Regex e Teoria dos Conjuntos para localizar dados de contato, portfólios (LinkedIn, GitHub) e isolar exclusivamente o trecho do documento referente à experiência profissional. Atua como o principal filtro do funil de custos.
### Camada 2 (Explainable AI): 
* **Integração com o LLM (Google GenAI SDK). Recebe unicamente o bloco de experiência fatiado pela Camada 1. O prompt aplica um contrato de dados restrito, forçando o retorno de um payload estruturado em JSON. A IA avalia a proficiência e extrai a evidência textual do currículo, garantindo rastreabilidade das notas (IA Explicável).
### Camada 3 (Cálculo de Score Relacional):
* **Algoritmo determinístico que processa o payload JSON da Camada 2. Calcula a aderência percentual (0 a 100%) cruzando os requisitos da vaga com a validação da IA, e define o status automático do candidato no pipeline do sistema. Tempo de resposta médio do pipeline completo: ~11 segundos.

## Stack Tecnológica
* Backend: Python 3.x (Modularização e POO)
* Banco de Dados: MySQL 8.0 (mysql-connector-python)
* IA e NLP: Google Generative AI SDK (Integração via JSON Schema)
* Infraestrutura: Ubuntu Server 22.04 LTS (Ambiente isolado, acesso via SSH)

## Roadmap e Status do Projeto

[x] Modelagem de Banco de Dados Multi-Tenant (Concluído)
[x] Construção do Pipeline de Extração de Dados (Camadas 0 e 1) (Concluído)
[x] Integração de LLM com Tolerância a Falhas e Enforcing de JSON (Camada 2) (Concluído)
[x] Algoritmo de Score e Match de Vagas (Camada 3) (Concluído)
[ ] Integração Transacional (Persistência do dicionário de resultados no MySQL) (Próxima Fase)
[ ] Exposição do Core Engine via API REST (Flask)
[ ] Deploy da aplicação em infraestrutura de produção

## Observação sobre Artefatos em Andamento
Neste repositório, encontram-se arquivos e diretórios em estágio de prototipação e validação de mockups (como `app.py`, a pasta de `templates/` e arquivos estáticos de teste como `Curriculo_Teste_CK_ATS_Completo.pdf`). Estes artefatos não representam entregáveis concluídos do motor principal atual, mas foram mantidos no controle de versão pois servirão de fundação arquitetural para a implementação da camada de Front-end e da API REST nas próximas etapas do desenvolvimento.

## Instruções de Execução (Ambiente Local)

1. Crie e ative o ambiente virtual:
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

```

2. Instale as dependências do projeto:

```bash
pip install -r requirements.txt

```

3. Configure as variáveis de ambiente:
Crie um arquivo `.env` na raiz do projeto contendo as credenciais de banco de dados e chaves de API. (Utilize o modelo fornecido, o `.env` não deve ser versionado).
Snippet de código
DB_HOST=seu_host
DB_USER=seu_usuario
DB_PASS=sua_senha
DB_NAME=nome_do_banco
GEMINI_API_KEY=sua_chave_de_api
4. Inicie a aplicação:

```bash
python motor/motor.py

```

---

Desenvolvido por Arthur.
Foco em arquitetura de software, Clean Code e engenharia de dados.

##  Licença e Direitos Autorais

**© 2026 Arthur Paulo de Carvalho. Todos os direitos reservados.**

Este código-fonte é de propriedade exclusiva do autor. O repositório encontra-se público estritamente para fins de demonstração técnica e avaliação de portfólio. Não é permitida a cópia, modificação, distribuição ou uso comercial deste software, total ou parcialmente, sem a autorização prévia e expressa do criador.
```

```
