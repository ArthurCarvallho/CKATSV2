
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
| **Banco de Dados** | SQLite (monolítico) | Supabase Postgres com modo local fictício sem serviço externo |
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
    Persistência (Supabase Postgres / Seed fictício local)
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
- **Resposta determinística fictícia** sem chave de API; não analisa conteúdo nem chama serviço externo.

### Camada 3 — Score Ponderado Determinístico
- Fórmula: `Score (%) = [ Σ(Proficiência_i × Peso_i) / Σ(5 × Peso_i) ] × 100`
- Classificação automática: `≥85% → APROVADO` | `≥60% → ENTREVISTA` | `≥40% → EM_ANALISE` | `<40% → REJEITADO`
- Complexidade O(1) relativa ao número de habilidades da vaga.

---

## Stack Tecnológica

| Camada | Tecnologia |
|---|---|
| **Backend** | Python 3.x · Flask 3.1 (Application Factory + Blueprints) |
| **Banco de Dados** | Supabase Postgres (`psycopg`) · Seed fictício em memória para desenvolvimento local |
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
│   ├── database.py            # DatabaseManager (Supabase Postgres + MySQL legado + demo local)
│   ├── schema_postgres.sql    # Schema e seed fictício idempotente para Supabase
│   └── demo_maintenance.sql   # Limpeza de dados de visitante (não agendada)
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

## Como executar a demonstração local

Requer Python 3.12. Sem `SUPABASE_DB_URL`, o app usa dados sintéticos em memória e não precisa de `.env`, MySQL, Gemini ou serviço externo.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Abra `http://localhost:5000` e escolha **Entrar na demonstração**. Para alterar a porta, defina `PORT`. Debug fica desligado por padrão; só é ligado com `APP_ENV=local` e `FLASK_DEBUG=1`.

No modo de demonstração, a aplicação é somente para leitura: cadastro de vagas, mudanças no Kanban e salvamento de configurações são recusados pelo servidor. Uploads de currículos não são aceitos. As telas e exportações da demonstração usam somente linhas marcadas como seed; os indicadores do dashboard são contagens dessas linhas, sem estimativas fixas. Os formulários de idioma e a busca global que não aplicavam filtros foram removidos.

O acesso público não registra IP. Na inicialização do modo de demonstração, valores de IP legados são apagados dos registros da empresa fictícia. A tela de configurações e o CSV de auditoria não incluem essa coluna; o histórico compartilhado fica oculto na demonstração.

Sem `GEMINI_API_KEY`, a Camada 2 retorna avaliações fictícias sem analisar texto nem fazer chamadas externas. Uma chave não vazia é reconhecida como configurada; falhas de inicialização ou de chamada são informadas sem expor seu valor.

## Conectar a um projeto Supabase

Configure `SUPABASE_DB_URL` no ambiente da aplicação com a connection string Postgres do projeto e SSL exigido. Ao iniciar, a aplicação cria o schema e insere/atualiza o seed fictício de forma idempotente. Defina também uma `SECRET_KEY` aleatória e mantenha `DEMO_MODE=true` somente enquanto a instância for demonstração pública. Nenhum valor real deve ser salvo no repositório.

O Compose sobe somente o Flask; por padrão permanece no modo local sintético. Para apontar ao Supabase, forneça as variáveis por ambiente ou por um `.env` local ignorado pelo Git.

## Preparar deploy na Vercel

O entrypoint WSGI existente em `app.py` é detectado pela Vercel; `vercel.json` configura essa função e exclui testes, ambientes virtuais, uploads e documentos locais. A aplicação força o modo demonstração na Vercel, exige `SECRET_KEY` e `SUPABASE_DB_URL` e recusa uploads. O schema e o seed fictício idempotente são aplicados pela inicialização existente.

1. Importe o repositório pela opção **Add New → Project** na Vercel e selecione o repositório Git conectado.
2. Defina o **Root Directory** como a pasta do projeto que contém `app.py`. Mantenha o framework Flask detectado; deixe Build Command e Output Directory nos valores automáticos.
3. Antes do primeiro deploy, configure `SECRET_KEY` e `SUPABASE_DB_URL` em **Environment Variables** para Production e Preview. `GEMINI_API_KEY` é opcional; sem ela, as avaliações são simuladas.
4. SMTP é opcional. Para ativar a notificação diária, configure `DEMO_ACCESS_TRACKING_ENABLED`, `DEMO_ACCESS_NOTIFY_EMAIL`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM` e, quando exigido, `SMTP_USERNAME` e `SMTP_PASSWORD`. O tracking permanece desligado por padrão.
5. Salve as variáveis e revise o resumo do projeto. Não selecione **Deploy** até autorizar a publicação: a primeira implantação de um projeto novo na Vercel é Production.

O armazenamento do filesystem da função não é persistente; uploads ficam bloqueados em todos os ambientes Vercel. Arquivos estáticos e templates atuais seguem no pacote Flask. OCR de imagens/PDFs digitalizados depende dos binários `tesseract` e Poppler, que não são instalados por `requirements.txt`; sem eles, o serviço continua subindo, mas esses documentos não podem ser extraídos. A demonstração não aceita uploads. O deploy real ainda precisa validar conexão, TLS e seed no projeto Supabase escolhido.

A instalação limpa atual de `requirements.txt` ocupa aproximadamente 418 MiB; a Vercel documenta limite padrão de 500 MB descompactados para a função Python. Evite dependências extras e confira o tamanho no primeiro build antes de autorizar o deploy.

## Rotinas de manutenção e aviso (preparadas, não ativadas)

`database/demo_maintenance.sql` cria a função que remove vagas, candidatos e aplicações marcados como dados de visitante, com mais de cinco dias. Ela preserva registros marcados como seed. Esse arquivo não é executado pelo app. Após aplicar e revisar a função no SQL Editor do Supabase, o agendamento diário pode ser ativado explicitamente:

```sql
CREATE EXTENSION IF NOT EXISTS pg_cron;
SELECT cron.schedule(
  'ck-ats-demo-cleanup',
  '17 3 * * *',
  $$SELECT public.cleanup_demo_visitor_data();$$
);
```

O horário do `pg_cron` é UTC. Para desativar depois, use `cron.unschedule` com o nome do job.

O contador de acessos é agregado por dia e armazena somente data, contagem e horário de notificação — sem IP, user-agent, caminho ou identidade do visitante. Para prepará-lo, defina `DEMO_ACCESS_TRACKING_ENABLED=true` e configure `DEMO_ACCESS_NOTIFY_EMAIL`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM` e, quando exigido, `SMTP_USERNAME`/`SMTP_PASSWORD` como variáveis de ambiente. O padrão é desligado. A reivindicação de envio é atômica no Postgres para limitar a uma notificação diária. Falta validar conexão SMTP real e executar um ciclo de `pg_cron` no projeto Supabase antes de hospedagem.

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
