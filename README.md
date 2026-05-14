
# CK ATS V2 

Status Atual: Em Desenvolvimento (Fase: Refatoração do Core Backend e Modelagem de Dados)

## Visão Geral
O CK ATS V2 é um sistema SaaS B2B desenvolvido para otimizar o processo de triagem de currículos. A plataforma utiliza uma abordagem híbrida de Processamento de Linguagem Natural (NLP) e heurística (Regex) para automatizar a extração de dados e realizar o cruzamento de competências de forma escalável, reduzindo o custo operacional e o viés humano.

## Evolução da Arquitetura (V1 para V2)
A primeira versão validou a regra de negócio, mas apresentou limitações de performance e custo. A Versão 2 passou por uma refatoração estrutural focada em escalabilidade e isolamento de clientes:

1. Otimização de Custos e Extração Nativa
Na V1, o uso exclusivo de LLMs para leitura de documentos gerava alto consumo de tokens. Na V2, implementou-se um motor de extração nativo. Dados determinísticos (e-mail, telefone, URLs) são extraídos via Python (Regex). A IA é acionada estritamente para inferência semântica de habilidades.

2. Sanitização e Integridade de Dados
Para mitigar alucinações da IA e a inserção de dados inconsistentes, foi criada uma camada de filtragem (TERMOS_BLOQUEADOS). Esse pré-processamento impede a extração de falsas habilidades, garantindo que o banco de dados permaneça limpo e normalizado.

3. Caching Dinâmico de Habilidades
O sistema agora utiliza a tabela de habilidades como um dicionário dinâmico. O texto do currículo é cruzado localmente com as habilidades já mapeadas no sistema. A API da IA só é chamada quando o sistema detecta tecnologias inéditas, reduzindo requisições redundantes.

4. Performance de I/O e Alta Concorrência
O banco de dados SQLite foi descontinuado devido a gargalos de latência. A V2 opera com MySQL hospedado em um Ubuntu Server, suportando concorrência de leitura e escrita. O backend em Flask foi reescrito com foco em POO, utilizando comandos de inserção em lote (executemany) para processamento em massa.

5. Cálculo de Score Relacional
O rankeamento, antes dependente da interpretação variável da IA, agora é baseado em matemática estruturada. O banco utiliza uma tabela ponte (VAGA_HABILIDADE) com atributos de peso. O score de compatibilidade é calculado no backend, cruzando os requisitos exigidos com as competências reais do candidato.

6. Arquitetura Multi-Tenant
Transição de um banco de dados monolítico para um modelo de isolamento lógico absoluto. Toda a estrutura transacional está amarrada à chave estrangeira ID_EMPRESA, garantindo a segregação segura dos dados entre diferentes clientes no modelo SaaS.

## Stack Tecnológica
* Backend: Python 3.x (Flask)
* Banco de Dados: MySQL 8.0
* Infraestrutura: Ubuntu Server 22.04 LTS (Ambiente isolado, acesso via SSH)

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
4. Inicie a aplicação:

```bash
python app.py

```

---

Desenvolvido por Arthur.
Foco em arquitetura de software, Clean Code e engenharia de dados.

##  Licença e Direitos Autorais

**© 2026 Arthur Paulo de Carvalho. Todos os direitos reservados.**

Este código-fonte é de propriedade exclusiva do autor. O repositório encontra-se público estritamente para fins de demonstração técnica e avaliação de portfólio. Não é permitida a cópia, modificação, distribuição ou uso comercial deste software, total ou parcialmente, sem a autorização prévia e expressa do criador.
```

```