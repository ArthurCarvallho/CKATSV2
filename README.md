
# CK ATS V2 — Applicant Tracking System

**Status Atual:** Em Desenvolvimento (Fase 2 — Aplicação Web Full-Stack Operacional com Pipeline de IA integrado)

---

## Visão Geral

O **CK ATS V2** é um sistema SaaS B2B de triagem e ranqueamento inteligente de currículos.  
A plataforma combina um motor de processamento em 4 camadas (Extração Nativa + NLP + IA Generativa + Score Matemático Ponderado) com uma interface web corporativa completa — Dashboard executivo, Kanban de pipeline, Banco de Talentos e Gestão de Vagas — construída sobre Flask (Application Factory) com arquitetura Multi-Tenant.

O objetivo é reduzir o custo operacional de triagem, eliminar viés humano e fornecer rastreabilidade completa de cada decisão automatizada (Explainable AI).

---

## Evolução da Arquitetura (V1 → V2)

A V1 validou a regra de negócio, mas apresentou limitações de performance e custo na nuvem. A V2 passou por uma refatoração estrutural completa:

| Pilar | V1 | V2 |
|---|---|---|
| **Extração de Dados** | 100% via LLM (alto custo de tokens) | Heurística Regex nativa (Camada 1) + LLM só para inferência semântica (Camada 2) |
| **Sanitização** | Nenhuma | Blacklist de termos + higienização de formatação (Camada 0) |
| **Banco de Dados** | SQLite (monolítico) | MySQL 8.0 Multi-Tenant com isolamento lógico por `ID_EMPRESA` |
| **Front-End** | Inexistente | Dashboard executivo, Kanban, CRUD de Vagas, Banco de Talentos (Jinja2 + JS) |
| **API** | Script CLI | Flask REST API com Blueprints modulares |
| **Testes** | Nenhum | Suíte E2E (unittest) + testes de endpoints HTTP |
| **IA** | Prompt genérico | Contrato JSON Schema restrito com fallback heurístico offline |

---

## Arquitetura do Motor de Triagem (Pipeline de 4 Camadas)

O pipeline foi projetado com o Princípio de Responsabilidade Única (SRP), garantindo tolerância a falhas e explicabilidade dos resultados.

```
Arquivo (PDF/DOCX/Imagem)
         │
    ┌────▼────┐
    │ Camada 0 │  Sanitização, I/O e OCR Fallback
    └────┬────┘
         │ texto_limpo
    ┌────▼────┐
    │ Camada 1 │  Extração Heurística (Regex + Teoria dos Conjuntos)
    └────┬────┘
         │ dados_frios + bloco_experiencia
    ┌────▼────┐
    │ Camada 2 │  Avaliação de Proficiência (Gemini API / Heurística Offline)
    └────┬────┘
         │ payload_json (notas 1-5 + evidências textuais)
    ┌────▼────┐
    │ Camada 3 │  Score Ponderado O(1) + Classificação Automática
    └────┬────┘
         │ score_final (%) + status_ats (APROVADO / ENTREVISTA / EM_ANALISE / REJEITADO)
         ▼
    Persistência (MySQL / Mock em Memória)
```

### Camada 0 — Sanitização, I/O e Persistência Volátil
- **Ingestão nativa** de PDF (PyMuPDF), DOCX (python-docx) e imagens (OCR via Tesseract como fallback).
- **Higienização:** normalização de formatação, remoção de termos bloqueados (`TERMOS_BLOQUEADOS`), colapso de espaços e quebras duplicadas.
- Limite de 16 MB por arquivo. Liberação de RAM após processamento; arquivo persistido no disco com referência via `CURRICULO_PATH`.

### Camada 1 — Extração Heurística Fria
- Regex para dados de contato (e-mail, telefone), portfólios (LinkedIn, GitHub) e localização.
- Isolamento do bloco de experiência profissional para envio à IA — atua como **filtro de custo** no funil.

### Camada 2 — Avaliação de Proficiência (Explainable AI)
- Integração com Google Gemini SDK (`google-genai`). Recebe exclusivamente o bloco de experiência fatiado pela Camada 1.
- Prompt com contrato JSON restrito: proficiência (1–5), evidência textual e justificativa.
- **Fallback heurístico offline** para desenvolvimento sem chave de API.

### Camada 3 — Score Ponderado Determinístico
- Fórmula: `Score (%) = [ Σ(Proficiência_i × Peso_i) / Σ(5 × Peso_i) ] × 100`
- Classificação automática: `≥85% → APROVADO` | `≥60% → ENTREVISTA` | `≥40% → EM_ANALISE` | `<40% → REJEITADO`
- Complexidade O(1) relativa ao número de habilidades da vaga.

---

## Stack Tecnológica

| Camada | Tecnologia |
|---|---|
| **Backend** | Python 3.x · Flask 3.1 (Application Factory + Blueprints) |
| **Banco de Dados** | MySQL 8.0 (`mysql-connector-python`) · Mock em memória para dev offline |
| **IA / NLP** | Google Generative AI SDK (`google-genai`) · Gemini 2.0 Flash |
| **Extração de Docs** | PyMuPDF (fitz) · python-docx · pytesseract + pdf2image (OCR) |
| **Front-End** | Jinja2 Templates · CSS customizado · JavaScript vanilla |
| **Segurança** | Werkzeug (password hashing) · Sessões HTTPOnly · LGPD (Soft Delete) |
| **Testes** | unittest (E2E pipeline) · Testes de endpoints HTTP |
| **Infraestrutura** | Ubuntu Server 22.04 LTS · Python venv · dotenv |

---

## Estrutura do Projeto

```
CK ATS V2/
├── app.py                     # Application Factory (Flask)
├── config.py                  # Configurações centralizadas (.env)
├── requirements.txt           # Dependências do projeto
│
├── engine/                    # Motor de Triagem (4 Camadas)
│   ├── pipeline.py            # Orquestrador do pipeline completo
│   ├── camadazero.py          # Camada 0: Sanitização, I/O, OCR
│   ├── camadaum.py            # Camada 1: Extração Heurística (Regex)
│   ├── camadadois.py          # Camada 2: Avaliação IA (Gemini / Fallback)
│   └── camadatres.py          # Camada 3: Score Ponderado Matemático
│
├── database/                  # Persistência Multi-Tenant
│   ├── database.py            # DatabaseManager (MySQL + Mock in-memory)
│   └── schema.sql             # DDL completo (9 tabelas + seed de demonstração)
│
├── routes/                    # Blueprints Flask (Controladores)
│   ├── auth_routes.py         # Autenticação, Login/Logout, Sessões
│   ├── dashboard_routes.py    # Dashboard Executivo (métricas, pódio)
│   ├── vagas_routes.py        # CRUD de Vagas + Habilidades Ponderadas
│   ├── talentos_routes.py     # Banco de Talentos Global (LGPD)
│   ├── relatorios_routes.py   # Relatórios Exportáveis (Excel/CSV)
│   ├── config_routes.py       # Configurações do Tenant
│   └── api_routes.py          # API REST: Upload + Pipeline de Triagem
│
├── templates/                 # Views (Jinja2)
│   ├── base.html              # Layout master com sidebar e tema
│   ├── login.html             # Tela de autenticação
│   ├── dashboard.html         # Cockpit executivo com telemetria
│   ├── vagas/                 # Listagem, Cadastro e Pipeline Kanban
│   ├── talentos/              # Banco de Talentos
│   ├── relatorios/            # Central de Relatórios
│   └── configuracoes/         # Painel de configurações
│
├── static/                    # Assets estáticos
│   ├── css/                   # theme.css + dashboard.css
│   └── js/                    # theme.js + dashboard.js + pipeline.js
│
├── tests/                     # Suíte de Testes
│   ├── test_pipeline_e2e.py   # Testes E2E do pipeline de 4 camadas
│   └── test_http_endpoints.py # Testes dos endpoints da API
│
├── motor/                     # Motor CLI legado (V1)
│   └── motor.py               # Script de execução standalone
│
└── uploads/                   # Diretório de armazenamento de currículos
```

---

## Modelo de Dados (Multi-Tenant)

O banco é isolado logicamente por `ID_EMPRESA` (chave estrangeira em todas as tabelas transacionais):

```
EMPRESA (1) ──┬──▶ GESTORES (N)
              ├──▶ VAGAS (N) ──▶ VAGA_HABILIDADE (N:N) ◀── HABILIDADES
              ├──▶ CANDIDATO (N) ──▶ CANDIDATO_VAGA (N:N, Score + Status)
              ├──▶ TERMOS_BLOQUEADOS (N)
              └──▶ AUDIT_LOGS (N)
```

**9 tabelas:** `EMPRESA`, `GESTORES`, `VAGAS`, `HABILIDADES`, `VAGA_HABILIDADE`, `CANDIDATO`, `CANDIDATO_VAGA`, `TERMOS_BLOQUEADOS`, `AUDIT_LOGS`.

---

## 🚀 Como Rodar o Projeto

O projeto foi configurado para ser testado da forma mais fácil possível por avaliadores e recrutadores técnicos, sem necessidade de setups complexos na máquina.

Existem duas formas de rodar o projeto: **A recomendada (Docker)** e a **Manual**. Em ambos os casos, não se esqueça de criar o arquivo de variáveis de ambiente.

### 0. Configuração Inicial Obrigatória (Variáveis de Ambiente)
Antes de rodar por qualquer método, crie seu arquivo `.env`:
```bash
cp .env.example .env
```
Preencha a variável `GEMINI_API_KEY` com sua chave (gratuita no [Google AI Studio](https://aistudio.google.com/app/apikey)). As credenciais de banco e `SECRET_KEY` já vêm preenchidas para uso local.

---

### Opção 1: Via Docker (Recomendado ⭐)
Apenas com o Docker instalado na sua máquina, você sobe o Banco de Dados (MySQL 8.0) e a Aplicação (Flask + Gunicorn + Tesseract OCR) com um único comando.

```bash
# Sobe os containers em background
docker-compose up -d
```
Acesse o sistema em: `http://localhost:5000`

---

### Opção 2: Execução Manual (Python Puro)
Se você não possui Docker, pode rodar o projeto manualmente. O sistema possui uma arquitetura resiliente inteligente: **se o MySQL não estiver disponível, ele entra automaticamente em Modo Mock**, usando bancos de dados em memória, garantindo que a aplicação não quebre (ótimo para testes rápidos).

1. **Crie o ambiente virtual e ative:**
```bash
python -m venv venv
source venv/bin/activate      # Linux/Mac
venv\Scripts\activate         # Windows
```

2. **Instale as dependências:**
```bash
pip install -r requirements.txt
```

3. **Inicie a aplicação:**
```bash
python app.py
```
Acesse o sistema em: `http://localhost:5000`

*(Nota: Para processamento de arquivos de imagem locais sem Docker, certifique-se de ter o Tesseract OCR instalado no sistema operacional).*

---

## Roadmap

- [x] Modelagem de Banco de Dados Multi-Tenant (9 tabelas + seed)
- [x] Pipeline de Extração de Dados — Camadas 0 e 1
- [x] Integração de LLM com Tolerância a Falhas e JSON Schema (Camada 2)
- [x] Algoritmo de Score Ponderado e Classificação Automática (Camada 3)
- [x] Integração Transacional — Persistência no MySQL / Mock
- [x] API REST (Flask Blueprints) — Upload e processamento de currículos
- [x] Front-End: Dashboard Executivo, Kanban, CRUD de Vagas, Banco de Talentos
- [x] Autenticação e Sessões Seguras (Werkzeug + HTTPOnly)
- [x] Trilha de Auditoria (Audit Logs) e Compliance
- [x] Suíte de Testes E2E + Testes de Endpoints HTTP
- [x] Relatórios exportáveis (Excel/CSV) — Ranking por Vaga, Banco de Talentos, Auditoria
- [ ] Deploy em infraestrutura de produção
- [ ] Integração com LinkedIn e plataformas de vagas externas
- [ ] Analytics avançados com dashboards interativos

---

Desenvolvido por **Arthur Carvalho** — CakaLabs.  
Foco em arquitetura de software, Clean Code e engenharia de dados.

---

## Licença e Direitos Autorais

**© 2026 Arthur Paulo de Carvalho. Todos os direitos reservados.**

Este código-fonte é de propriedade exclusiva do autor. O repositório encontra-se público estritamente para fins de demonstração técnica e avaliação de portfólio. Não é permitida a cópia, modificação, distribuição ou uso comercial deste software, total ou parcialmente, sem a autorização prévia e expressa do criador.
