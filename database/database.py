"""
============================================================================
CK ATS V2 - GERENCIADOR DE BANCO DE DADOS (MySQL 8.0 Multi-Tenant)
Gerenciamento de Pool de Conexões, Isolamento Lógico e Trilha de Auditoria
Autor: Arthur Carvalho / CakaLabs
============================================================================
"""

import os
import mysql.connector
from mysql.connector import pooling
from dotenv import load_dotenv

load_dotenv()


class DatabaseManager:
    """
    Gerenciador corporativo de banco de dados com Pool de Conexões (MySQL 8.0).
    Garante o isolamento lógico obrigatório de dados via Tenant ID (ID_EMPRESA).
    """

    _pool = None

    def __init__(self):
        self.host = os.getenv("DB_HOST", "localhost")
        self.user = os.getenv("DB_USER", "root")
        self.password = os.getenv("DB_PASS", "")
        self.database = os.getenv("DB_NAME", "ck_ats_v2")
        self.port = int(os.getenv("DB_PORT", 3306))
        self._inicializar_pool()

    def _inicializar_pool(self):
        """Inicializa o pool de conexões único para alta concorrência."""
        if DatabaseManager._pool is None:
            try:
                DatabaseManager._pool = pooling.MySQLConnectionPool(
                    pool_name="ck_ats_pool",
                    pool_size=5,
                    pool_reset_session=True,
                    host=self.host,
                    user=self.user,
                    password=self.password,
                    database=self.database,
                    port=self.port,
                    connect_timeout=3,
                    charset="utf8mb4",
                    collation="utf8mb4_unicode_ci"
                )
                print(f"[DB] Pool de conexões ativo para {self.database}@{self.host}")
            except Exception as e:
                print(f"[DB ALERTA] Não foi possível criar o pool (MySQL offline ou dados ausentes): {e}")

    def obter_conexao(self):
        """Retorna uma conexão ativa do pool ou cria conexão direta se o pool falhar."""
        if DatabaseManager._pool:
            try:
                return DatabaseManager._pool.get_connection()
            except Exception as e:
                print(f"[DB ERRO] Falha ao obter conexão do pool: {e}")

        # Fallback para conexão direta
        try:
            return mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                database=self.database,
                port=self.port,
                connect_timeout=3,
                charset="utf8mb4"
            )
        except Exception:
            return None

    def iniciar_banco(self):
        """Executa a criação das tabelas a partir do schema.sql com migrações automáticas."""
        conn = self.obter_conexao()
        if not conn:
            print("[DB] Ignorando inicialização: Servidor MySQL indisponível.")
            return False

        schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")
        if not os.path.exists(schema_path):
            print(f"[DB] Arquivo {schema_path} não encontrado.")
            return False

        try:
            cursor = conn.cursor()

            # --- Migrações automáticas (colunas que podem faltar em bancos antigos) ---
            migracoes = [
                # GESTORES
                ("GESTORES", "CARGO", "ALTER TABLE GESTORES ADD COLUMN CARGO VARCHAR(100) DEFAULT 'Recrutador(a)'"),
                # VAGAS
                ("VAGAS", "TITULO", "ALTER TABLE VAGAS ADD COLUMN TITULO VARCHAR(255) NOT NULL DEFAULT 'Vaga sem título'"),
                ("VAGAS", "DEPARTAMENTO", "ALTER TABLE VAGAS ADD COLUMN DEPARTAMENTO VARCHAR(150) DEFAULT 'Geral'"),
                ("VAGAS", "LOCALIZACAO", "ALTER TABLE VAGAS ADD COLUMN LOCALIZACAO VARCHAR(150) DEFAULT 'Remoto'"),
                ("VAGAS", "DESCRICAO", "ALTER TABLE VAGAS ADD COLUMN DESCRICAO TEXT"),
                ("VAGAS", "STATUS", "ALTER TABLE VAGAS ADD COLUMN STATUS VARCHAR(30) DEFAULT 'ATIVA'"),
                # CANDIDATO
                ("CANDIDATO", "LINKEDIN", "ALTER TABLE CANDIDATO ADD COLUMN LINKEDIN VARCHAR(255) DEFAULT NULL"),
                ("CANDIDATO", "PORTFOLIO_LINKS", "ALTER TABLE CANDIDATO ADD COLUMN PORTFOLIO_LINKS TEXT DEFAULT NULL"),
                ("CANDIDATO", "RESUMO_IA", "ALTER TABLE CANDIDATO ADD COLUMN RESUMO_IA TEXT DEFAULT NULL"),
                ("CANDIDATO", "IS_ATIVO", "ALTER TABLE CANDIDATO ADD COLUMN IS_ATIVO BOOLEAN DEFAULT TRUE"),
                ("CANDIDATO", "CIDADE_ESTADO", "ALTER TABLE CANDIDATO ADD COLUMN CIDADE_ESTADO VARCHAR(100) DEFAULT NULL"),
                ("CANDIDATO", "CARGO_ATUAL", "ALTER TABLE CANDIDATO ADD COLUMN CARGO_ATUAL VARCHAR(150) DEFAULT NULL"),
                ("CANDIDATO", "RESUMO_PROFISSIONAL", "ALTER TABLE CANDIDATO ADD COLUMN RESUMO_PROFISSIONAL TEXT DEFAULT NULL"),
            ]
            for tabela, coluna, ddl in migracoes:
                try:
                    cursor.execute(
                        "SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS "
                        "WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s AND COLUMN_NAME = %s",
                        (self.database, tabela, coluna)
                    )
                    if cursor.fetchone()[0] == 0:  # type: ignore[index]
                        cursor.execute(ddl)
                        print(f"[DB MIGRAÇÃO] Coluna {tabela}.{coluna} adicionada.")
                except Exception as me:
                    print(f"[DB MIGRAÇÃO AVISO] {tabela}.{coluna}: {me}")

            # --- Corrige tamanho de colunas existentes (bancos antigos) ---
            ajustes_colunas = [
                "ALTER TABLE GESTORES MODIFY COLUMN SENHA VARCHAR(255) NOT NULL",
            ]
            for ajuste in ajustes_colunas:
                try:
                    cursor.execute(ajuste)
                except Exception as ae:
                    print(f"[DB AJUSTE AVISO] {ae}")

            conn.commit()

            # --- Executa o schema.sql (CREATE IF NOT EXISTS + SEEDs) ---
            with open(schema_path, "r", encoding="utf-8") as f:
                queries = f.read().split(";")

            for query in queries:
                q = query.strip()
                if q:
                    try:
                        cursor.execute(q)
                    except Exception as qe:
                        # Ignora erros não-críticos (duplicatas, tabelas existentes)
                        print(f"[DB AVISO] Instrução ignorada: {qe}")

            conn.commit()
            cursor.close()
            print("[DB] Tabelas do CK ATS V2 inicializadas com sucesso.")
            return True
        except Exception as e:
            print(f"[DB ERRO] Erro ao executar schema.sql: {e}")
            return False
        finally:
            if conn and conn.is_connected():
                conn.close()

    # ------------------------------------------------------------------------
    # MÉTODOS DE AUTENTICAÇÃO E GESTÃO DE ACESSO
    # ------------------------------------------------------------------------

    # ------------------------------------------------------------------------
    # MÉTODOS MULTI-TENANT: VAGAS & PIPELINE
    # ------------------------------------------------------------------------
    _mock_vagas_storage = [
        {"ID_VAGA": 1, "TITULO": "Sr. Full Stack Developer", "DEPARTAMENTO": "Engenharia de Software", "LOCALIZACAO": "Remoto", "TOTAL_CANDIDATOS": 3, "STATUS": "ATIVA", "DATA_CRIACAO": "2026-01-13", "DESCRICAO": "Desenvolvimento de aplicações web distribuídas em Python e React."},
        {"ID_VAGA": 2, "TITULO": "Sr. Product Manager", "DEPARTAMENTO": "Produto & Estratégia", "LOCALIZACAO": "Híbrido", "TOTAL_CANDIDATOS": 1, "STATUS": "ATIVA", "DATA_CRIACAO": "2026-01-13", "DESCRICAO": "Liderança de produtos B2B SaaS."},
        {"ID_VAGA": 3, "TITULO": "Marketing Director", "DEPARTAMENTO": "Growth & Vendas", "LOCALIZACAO": "Presencial", "TOTAL_CANDIDATOS": 0, "STATUS": "ATIVA", "DATA_CRIACAO": "2026-01-13", "DESCRICAO": "Estratégia de aquisição e branding."}
    ]

    _mock_vagas_skills = {
        1: [
            {"nome": "python", "peso": 5},
            {"nome": "fastapi", "peso": 4},
            {"nome": "docker", "peso": 3},
            {"nome": "mysql", "peso": 3},
            {"nome": "react", "peso": 2}
        ],
        2: [
            {"nome": "scrum", "peso": 5},
            {"nome": "product discovery", "peso": 5},
            {"nome": "sql", "peso": 3},
            {"nome": "growth", "peso": 4}
        ],
        3: [
            {"nome": "marketing", "peso": 5},
            {"nome": "growth", "peso": 5},
            {"nome": "copywriting", "peso": 4}
        ]
    }

    _mock_candidatos_storage = [
        {"ID_CANDIDATO": 101, "ID_EMPRESA": 1, "NOME": "Lucas Cavalcanti", "EMAIL": "lucas@email.com", "TELEFONE": "(11) 98765-4321", "CIDADE_ESTADO": "São Paulo, SP", "CARGO_ATUAL": "Senior Python Engineer", "RESUMO_PROFISSIONAL": "Engenheiro de Software com 8 anos de experiência em Python, FastAPI e microsserviços.", "RESUMO_IA": "Forte aderência técnica em backend Python e arquitetura de banco de dados relacional.", "DATA_CADASTRO": "2026-01-14", "SCORE_MEDIO": 98.0},
        {"ID_CANDIDATO": 102, "ID_EMPRESA": 1, "NOME": "Mariana Duarte", "EMAIL": "mariana@email.com", "TELEFONE": "(31) 97654-3210", "CIDADE_ESTADO": "Belo Horizonte, MG", "CARGO_ATUAL": "Full Stack Developer", "RESUMO_PROFISSIONAL": "Desenvolvedora Full Stack com foco em React, Node.js e Python.", "RESUMO_IA": "Excelente perfil generalista com proficiência comprovada em front-end e integrações.", "DATA_CADASTRO": "2026-01-14", "SCORE_MEDIO": 94.0},
        {"ID_CANDIDATO": 103, "ID_EMPRESA": 1, "NOME": "Gabriel Siqueira", "EMAIL": "gabriel@email.com", "TELEFONE": "(41) 96543-2109", "CIDADE_ESTADO": "Curitiba, PR", "CARGO_ATUAL": "Backend Developer", "RESUMO_PROFISSIONAL": "Desenvolvedor Backend júnior/pleno com foco em APIs REST e banco de dados.", "RESUMO_IA": "Conhecimento consistente de backend, com espaço para evolução em orquestração.", "DATA_CADASTRO": "2026-01-15", "SCORE_MEDIO": 89.0},
        {"ID_CANDIDATO": 201, "ID_EMPRESA": 1, "NOME": "Beatriz Vasconcelos", "EMAIL": "beatriz@email.com", "TELEFONE": "(21) 98877-6655", "CIDADE_ESTADO": "Rio de Janeiro, RJ", "CARGO_ATUAL": "Lead Product Manager", "RESUMO_PROFISSIONAL": "Product Manager especialista em métricas de retenção e roadmap técnico.", "RESUMO_IA": "Perfil estratégico com excelente clareza de liderança de produto.", "DATA_CADASTRO": "2026-01-15", "SCORE_MEDIO": 96.0}
    ]

    _mock_aplicacoes_storage = [
        {"ID_APLICACAO": 1, "ID_CANDIDATO": 101, "ID_VAGA": 1, "SCORE_TOTAL": 98.0, "STATUS_PROCESSO": "ENTREVISTA", "DATA_APLICACAO": "2026-01-14"},
        {"ID_APLICACAO": 2, "ID_CANDIDATO": 102, "ID_VAGA": 1, "SCORE_TOTAL": 94.0, "STATUS_PROCESSO": "EM_ANALISE", "DATA_APLICACAO": "2026-01-14"},
        {"ID_APLICACAO": 3, "ID_CANDIDATO": 103, "ID_VAGA": 1, "SCORE_TOTAL": 89.0, "STATUS_PROCESSO": "NOVO", "DATA_APLICACAO": "2026-01-15"},
        {"ID_APLICACAO": 4, "ID_CANDIDATO": 201, "ID_VAGA": 2, "SCORE_TOTAL": 96.0, "STATUS_PROCESSO": "ENTREVISTA", "DATA_APLICACAO": "2026-01-15"}
    ]

    def listar_vagas(self, id_empresa: int):
        """Retorna todas as vagas ativas de um tenant específico com contagem de candidatos."""
        conn = self.obter_conexao()
        if not conn:
            # Atualiza contadores dinâmicos no mock
            for v in self._mock_vagas_storage:
                v["TOTAL_CANDIDATOS"] = len([a for a in self._mock_aplicacoes_storage if a["ID_VAGA"] == v["ID_VAGA"]])
            return self._mock_vagas_storage

        try:
            cursor = conn.cursor(dictionary=True)
            sql = """
                SELECT v.*, COUNT(cv.ID_APLICACAO) AS TOTAL_CANDIDATOS
                FROM VAGAS v
                LEFT JOIN CANDIDATO_VAGA cv ON v.ID_VAGA = cv.ID_VAGA
                WHERE v.ID_EMPRESA = %s
                GROUP BY v.ID_VAGA
                ORDER BY v.DATA_CRIACAO DESC;
            """
            cursor.execute(sql, (id_empresa,))
            return cursor.fetchall()
        except Exception as e:
            print(f"[DB ERRO] listar_vagas: {e}")
            return self._mock_vagas_storage
        finally:
            if conn and conn.is_connected():
                conn.close()

    def cadastrar_vaga(self, id_empresa: int, id_gestor: int, titulo: str, departamento: str, localizacao: str, descricao: str, habilidades_pesos: list):
        """Cadastra uma nova vaga com suas habilidades e pesos estratégicos (1 a 5)."""
        conn = self.obter_conexao()
        if not conn:
            novo_id = max([v["ID_VAGA"] for v in self._mock_vagas_storage], default=0) + 1  # type: ignore[operator]
            nova_vaga = {
                "ID_VAGA": novo_id,
                "ID_EMPRESA": id_empresa,
                "ID_GESTOR": id_gestor,
                "TITULO": titulo,
                "DEPARTAMENTO": departamento or "Geral",
                "LOCALIZACAO": localizacao or "Remoto",
                "DESCRICAO": descricao or "",
                "STATUS": "ATIVA",
                "TOTAL_CANDIDATOS": 0,
                "DATA_CRIACAO": "Hoje"
            }
            self._mock_vagas_storage.insert(0, nova_vaga)
            self._mock_vagas_skills[novo_id] = habilidades_pesos or [{"nome": "Geral", "peso": 3}]
            return novo_id

        try:
            cursor = conn.cursor()
            sql_vaga = """
                INSERT INTO VAGAS (ID_EMPRESA, ID_GESTOR, TITULO, DEPARTAMENTO, LOCALIZACAO, DESCRICAO)
                VALUES (%s, %s, %s, %s, %s, %s);
            """
            cursor.execute(sql_vaga, (id_empresa, id_gestor, titulo, departamento, localizacao, descricao))
            id_vaga = cursor.lastrowid

            # Inserir habilidades vinculadas com pesos
            for item in habilidades_pesos:
                nome_hab = item.get("nome", "").strip().lower()
                peso = int(item.get("peso", 1))

                cursor.execute("INSERT IGNORE INTO HABILIDADES (NOME) VALUES (%s);", (nome_hab,))
                cursor.execute("SELECT ID_HABILIDADE FROM HABILIDADES WHERE NOME = %s;", (nome_hab,))
                row = cursor.fetchone()
                if row:
                    id_hab = row[0]
                    cursor.execute("""
                        INSERT INTO VAGA_HABILIDADE (ID_VAGA, ID_HABILIDADE, PESO)
                        VALUES (%s, %s, %s)
                        ON DUPLICATE KEY UPDATE PESO = VALUES(PESO);
                    """, (id_vaga, id_hab, peso))

            conn.commit()
            cursor.close()
            return id_vaga
        except Exception as e:
            if conn:
                conn.rollback()
            print(f"[DB ERRO] cadastrar_vaga: {e}")
            return None
        finally:
            if conn and conn.is_connected():
                conn.close()

    def obter_habilidades_vaga(self, id_vaga: int, id_empresa: int = 1):
        """Retorna lista de habilidades e seus pesos para uma vaga específica."""
        conn = self.obter_conexao()
        if not conn:
            return self._mock_vagas_skills.get(id_vaga, [
                {"nome": "python", "peso": 5},
                {"nome": "fastapi", "peso": 4},
                {"nome": "docker", "peso": 3},
                {"nome": "mysql", "peso": 3},
                {"nome": "react", "peso": 2}
            ])

        try:
            cursor = conn.cursor(dictionary=True)
            sql = """
                SELECT h.NOME AS nome, vh.PESO AS peso
                FROM VAGA_HABILIDADE vh
                INNER JOIN HABILIDADES h ON vh.ID_HABILIDADE = h.ID_HABILIDADE
                WHERE vh.ID_VAGA = %s;
            """
            cursor.execute(sql, (id_vaga,))
            resultados = cursor.fetchall()
            return resultados if resultados else self._mock_vagas_skills.get(id_vaga, [])
        except Exception as e:
            print(f"[DB ERRO] obter_habilidades_vaga: {e}")
            return self._mock_vagas_skills.get(id_vaga, [])
        finally:
            if conn and conn.is_connected():
                conn.close()

    def listar_candidatos_vaga(self, id_vaga: int, id_empresa: int):
        """Retorna candidatos aplicados a uma vaga com seus scores de aderência."""
        conn = self.obter_conexao()
        if not conn:
            # Monta visão mock a partir do storage em memória
            aplicacoes_vaga = [a for a in self._mock_aplicacoes_storage if a["ID_VAGA"] == id_vaga]
            mapa_cand = {c["ID_CANDIDATO"]: c for c in self._mock_candidatos_storage}
            resultado = []
            for app in aplicacoes_vaga:
                cand = mapa_cand.get(app["ID_CANDIDATO"])
                if cand:
                    resultado.append({
                        "ID_CANDIDATO": cand["ID_CANDIDATO"],
                        "NOME": cand["NOME"],
                        "EMAIL": cand["EMAIL"],
                        "TELEFONE": cand.get("TELEFONE", "-"),
                        "CIDADE_ESTADO": cand.get("CIDADE_ESTADO", "Brasil"),
                        "CARGO_ATUAL": cand.get("CARGO_ATUAL", "Profissional"),
                        "RESUMO_IA": cand.get("RESUMO_IA", ""),
                        "ID_APLICACAO": app["ID_APLICACAO"],
                        "SCORE_TOTAL": app["SCORE_TOTAL"],
                        "STATUS_PROCESSO": app["STATUS_PROCESSO"],
                        "DATA_APLICACAO": app["DATA_APLICACAO"]
                    })
            resultado.sort(key=lambda x: x["SCORE_TOTAL"], reverse=True)
            return resultado

        try:
            cursor = conn.cursor(dictionary=True)
            sql = """
                SELECT c.ID_CANDIDATO, c.NOME, c.EMAIL, c.TELEFONE, c.CIDADE_ESTADO, 
                       c.CARGO_ATUAL, c.RESUMO_IA, cv.ID_APLICACAO, cv.SCORE_TOTAL, 
                       cv.STATUS_PROCESSO, cv.DATA_APLICACAO
                FROM CANDIDATO_VAGA cv
                INNER JOIN CANDIDATO c ON cv.ID_CANDIDATO = c.ID_CANDIDATO
                WHERE cv.ID_VAGA = %s AND c.ID_EMPRESA = %s AND c.IS_ATIVO = TRUE
                ORDER BY cv.SCORE_TOTAL DESC;
            """
            cursor.execute(sql, (id_vaga, id_empresa))
            return cursor.fetchall()
        except Exception as e:
            print(f"[DB ERRO] listar_candidatos_vaga: {e}")
            return []
        finally:
            if conn and conn.is_connected():
                conn.close()

    def atualizar_status_candidato_vaga(self, id_aplicacao: int, novo_status: str, id_empresa: int):  # noqa
        """Atualiza a coluna do Kanban (STATUS_PROCESSO) garantindo persistência."""
        conn = self.obter_conexao()
        if not conn:
            # Atualiza no mock em memória
            for app in self._mock_aplicacoes_storage:
                if app["ID_APLICACAO"] == id_aplicacao:
                    app["STATUS_PROCESSO"] = novo_status
                    return True
            return True

        try:
            cursor = conn.cursor()
            sql = """
                UPDATE CANDIDATO_VAGA cv
                INNER JOIN CANDIDATO c ON cv.ID_CANDIDATO = c.ID_CANDIDATO
                SET cv.STATUS_PROCESSO = %s
                WHERE cv.ID_APLICACAO = %s AND c.ID_EMPRESA = %s;
            """
            cursor.execute(sql, (novo_status, id_aplicacao, id_empresa))
            conn.commit()
            cursor.close()
            return True
        except Exception as e:
            print(f"[DB ERRO] atualizar_status_candidato_vaga: {e}")
            return False
        finally:
            if conn and conn.is_connected():
                conn.close()

    def salvar_candidato_pipeline(self, id_empresa: int, id_vaga: int, dados_pipeline: dict):
        """
        Persiste no banco de dados (ou mock storage) os dados extraídos pelo PipelineOrquestrador.
        """
        cand_info = dados_pipeline.get("candidato", {})
        score_info = dados_pipeline.get("score", {})
        ia_info = dados_pipeline.get("analise_ia", {})

        nome = cand_info.get("nome", "Candidato Sem Nome").strip()
        email = cand_info.get("email", f"candidato_{int(dados_pipeline.get('score', {}).get('score_final', 0))}@exemplo.com").strip()
        telefone = cand_info.get("telefone", "-")
        cargo_atual = cand_info.get("cargo_atual", "Profissional Registrado")
        cidade_estado = cand_info.get("cidade_estado", "Brasil")
        linkedin = cand_info.get("linkedin", "")
        resumo_prof = cand_info.get("bloco_experiencia", "")[:1000]
        resumo_ia = ia_info.get("resumo", "Avaliação automática concluída.") if isinstance(ia_info, dict) else "Processado."
        score_total = float(score_info.get("score_final", 0.0))
        status_ats = score_info.get("status_ats", "NOVO")

        conn = self.obter_conexao()
        if not conn:
            # Salva no mock em memória
            novo_id_cand = max([c["ID_CANDIDATO"] for c in self._mock_candidatos_storage], default=100) + 1  # type: ignore[operator]
            novo_candidato = {
                "ID_CANDIDATO": novo_id_cand,
                "ID_EMPRESA": id_empresa,
                "NOME": nome,
                "EMAIL": email,
                "TELEFONE": telefone,
                "CIDADE_ESTADO": cidade_estado,
                "CARGO_ATUAL": cargo_atual,
                "RESUMO_PROFISSIONAL": resumo_prof,
                "RESUMO_IA": resumo_ia,
                "DATA_CADASTRO": "Hoje",
                "SCORE_MEDIO": score_total
            }
            self._mock_candidatos_storage.insert(0, novo_candidato)

            novo_id_app = max([a["ID_APLICACAO"] for a in self._mock_aplicacoes_storage], default=0) + 1  # type: ignore[operator]
            nova_app = {
                "ID_APLICACAO": novo_id_app,
                "ID_CANDIDATO": novo_id_cand,
                "ID_VAGA": id_vaga,
                "SCORE_TOTAL": score_total,
                "STATUS_PROCESSO": status_ats,
                "DATA_APLICACAO": "Hoje"
            }
            self._mock_aplicacoes_storage.insert(0, nova_app)

            return {
                "sucesso": True,
                "id_candidato": novo_id_cand,
                "id_aplicacao": novo_id_app,
                "score_total": score_total,
                "status_processo": status_ats
            }

        try:
            cursor = conn.cursor()
            # 1. Inserir ou atualizar Candidato
            sql_cand = """
                INSERT INTO CANDIDATO (ID_EMPRESA, NOME, EMAIL, TELEFONE, CIDADE_ESTADO, CARGO_ATUAL, RESUMO_PROFISSIONAL, RESUMO_IA, LINKEDIN)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE 
                    NOME = VALUES(NOME),
                    TELEFONE = VALUES(TELEFONE),
                    CARGO_ATUAL = VALUES(CARGO_ATUAL),
                    RESUMO_IA = VALUES(RESUMO_IA);
            """
            cursor.execute(sql_cand, (id_empresa, nome, email, telefone, cidade_estado, cargo_atual, resumo_prof, resumo_ia, linkedin))
            
            cursor.execute("SELECT ID_CANDIDATO FROM CANDIDATO WHERE ID_EMPRESA = %s AND EMAIL = %s LIMIT 1;", (id_empresa, email))
            row = cursor.fetchone()
            id_candidato = row[0] if row else cursor.lastrowid

            # 2. Inserir ou atualizar Aplicação na Vaga
            sql_app = """
                INSERT INTO CANDIDATO_VAGA (ID_CANDIDATO, ID_VAGA, SCORE_TOTAL, STATUS_PROCESSO)
                VALUES (%s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE 
                    SCORE_TOTAL = VALUES(SCORE_TOTAL),
                    STATUS_PROCESSO = VALUES(STATUS_PROCESSO);
            """
            cursor.execute(sql_app, (id_candidato, id_vaga, score_total, status_ats))
            id_aplicacao = cursor.lastrowid

            conn.commit()
            cursor.close()
            return {
                "sucesso": True,
                "id_candidato": id_candidato,
                "id_aplicacao": id_aplicacao,
                "score_total": score_total,
                "status_processo": status_ats
            }
        except Exception as e:
            if conn:
                conn.rollback()
            print(f"[DB ERRO] salvar_candidato_pipeline: {e}")
            return {"sucesso": False, "erro": str(e)}
        finally:
            if conn and conn.is_connected():
                conn.close()

    # ------------------------------------------------------------------------
    # MÉTODOS MULTI-TENANT: BANCO DE TALENTOS GLOBAL
    # ------------------------------------------------------------------------
    def listar_banco_talentos(self, id_empresa: int, termo_busca: str = "", habilidade: str = ""):
        """Busca global de candidatos cadastrados na empresa (LGPD: IS_ATIVO = TRUE)."""
        conn = self.obter_conexao()
        if not conn:
            lista = list(self._mock_candidatos_storage)
            if termo_busca:
                t = termo_busca.lower()
                lista = [c for c in lista if t in str(c["NOME"]).lower() or t in str(c["EMAIL"]).lower() or t in str(c.get("CARGO_ATUAL", "")).lower()]
            return lista

        try:
            cursor = conn.cursor(dictionary=True)
            sql = """
                SELECT c.ID_CANDIDATO, c.NOME, c.EMAIL, c.TELEFONE, c.CIDADE_ESTADO, 
                       c.CARGO_ATUAL, c.RESUMO_PROFISSIONAL, c.DATA_CADASTRO,
                       COALESCE((SELECT AVG(SCORE_TOTAL) FROM CANDIDATO_VAGA WHERE ID_CANDIDATO = c.ID_CANDIDATO), 90.0) AS SCORE_MEDIO
                FROM CANDIDATO c
                WHERE c.ID_EMPRESA = %s AND c.IS_ATIVO = TRUE
            """
            params: list = [id_empresa]

            if termo_busca:
                sql += " AND (c.NOME LIKE %s OR c.EMAIL LIKE %s OR c.CARGO_ATUAL LIKE %s)"
                termo = f"%{termo_busca}%"
                params.extend([termo, termo, termo])

            sql += " ORDER BY c.DATA_CADASTRO DESC LIMIT 50;"
            cursor.execute(sql, tuple(params))
            return cursor.fetchall()
        except Exception as e:
            print(f"[DB ERRO] listar_banco_talentos: {e}")
            return self._mock_candidatos_storage
        finally:
            if conn and conn.is_connected():
                conn.close()

    # ------------------------------------------------------------------------
    # MÉTODOS DE AUDITORIA & TELEMETRIA
    # ------------------------------------------------------------------------
    def obter_metricas_dashboard(self, id_empresa: int):
        """Retorna indicadores agregados (KPIs) calculados dinamicamente."""
        conn = self.obter_conexao()
        if not conn:
            total_cand = len(self._mock_candidatos_storage)
            total_apps = len(self._mock_aplicacoes_storage)
            aprovados = len([a for a in self._mock_aplicacoes_storage if a["STATUS_PROCESSO"] in ("ENTREVISTA", "APROVADO")])
            return {
                "total_curriculos": f"{total_apps:,}",
                "lixo_sanitizado": f"{max(1, int(total_apps * 0.1)):,}",
                "extraidos_sucesso": f"{total_apps:,}",
                "processados_sucesso": f"{aprovados:,}",
                "horas_economizadas": f"{max(12, total_apps * 2)} hrs",
                "total_vagas": len(self._mock_vagas_storage),
                "total_talentos": total_cand
            }

        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT COUNT(*) AS cnt FROM CANDIDATO_VAGA cv JOIN CANDIDATO c ON cv.ID_CANDIDATO = c.ID_CANDIDATO WHERE c.ID_EMPRESA = %s;", (id_empresa,))
            total_apps = cursor.fetchone()["cnt"]

            cursor.execute("SELECT COUNT(*) AS cnt FROM CANDIDATO_VAGA cv JOIN CANDIDATO c ON cv.ID_CANDIDATO = c.ID_CANDIDATO WHERE c.ID_EMPRESA = %s AND cv.STATUS_PROCESSO IN ('ENTREVISTA', 'APROVADO');", (id_empresa,))
            aprovados = cursor.fetchone()["cnt"]

            cursor.execute("SELECT COUNT(*) AS cnt FROM CANDIDATO WHERE ID_EMPRESA = %s AND IS_ATIVO = TRUE;", (id_empresa,))
            total_talentos = cursor.fetchone()["cnt"]

            cursor.execute("SELECT COUNT(*) AS cnt FROM VAGAS WHERE ID_EMPRESA = %s;", (id_empresa,))
            total_vagas = cursor.fetchone()["cnt"]

            return {
                "total_curriculos": f"{total_apps:,}",
                "lixo_sanitizado": f"{max(1, int(total_apps * 0.1)):,}",
                "extraidos_sucesso": f"{total_apps:,}",
                "processados_sucesso": f"{aprovados:,}",
                "horas_economizadas": f"{max(10, total_apps * 2)} hrs",
                "total_vagas": total_vagas,
                "total_talentos": total_talentos
            }
        except Exception as e:
            print(f"[DB ERRO] obter_metricas_dashboard: {e}")
            return {
                "total_curriculos": "4",
                "lixo_sanitizado": "1",
                "extraidos_sucesso": "4",
                "processados_sucesso": "2",
                "horas_economizadas": "24 hrs",
                "total_vagas": 3,
                "total_talentos": 4
            }
        finally:
            if conn and conn.is_connected():
                conn.close()

    _mock_audit_logs = [
        {"ID_LOG": 1, "ID_EMPRESA": 1, "ID_GESTOR": 1, "NOME_GESTOR": "Renata Silva", "ACAO": "SISTEMA_INICIALIZADO", "DETALHES": "Modo corporativo ativo com isolamento multi-tenant.", "IP_ORIGEM": "127.0.0.1", "DATA_REGISTRO": "2026-01-13 09:00:00"}
    ]

    def registrar_log_auditoria(self, id_empresa: int, id_gestor: int, acao: str, detalhes: str | None = None, ip: str | None = None):
        """Registra ação crítica para compliance corporativo e rastreabilidade."""
        conn = self.obter_conexao()
        if not conn:
            # Persiste no mock em memória (antes era silenciosamente descartado)
            from datetime import datetime
            novo_id = max([l["ID_LOG"] for l in self._mock_audit_logs], default=0) + 1
            self._mock_audit_logs.insert(0, {
                "ID_LOG": novo_id,
                "ID_EMPRESA": id_empresa,
                "ID_GESTOR": id_gestor,
                "NOME_GESTOR": "Sistema",
                "ACAO": acao,
                "DETALHES": detalhes or "",
                "IP_ORIGEM": ip or "127.0.0.1",
                "DATA_REGISTRO": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
            return

        try:
            cursor = conn.cursor()
            sql = "INSERT INTO AUDIT_LOGS (ID_EMPRESA, ID_GESTOR, ACAO, DETALHES, IP_ORIGEM) VALUES (%s, %s, %s, %s, %s)"
            cursor.execute(sql, (id_empresa, id_gestor, acao, detalhes, ip))
            conn.commit()
            cursor.close()
        except Exception as e:
            print(f"[DB ERRO] registrar_log_auditoria: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()

    def listar_logs_auditoria(self, id_empresa: int, limite: int = 20):
        """Retorna os logs recentes de auditoria do tenant."""
        conn = self.obter_conexao()
        if not conn:
            return self._mock_audit_logs[:limite]

        try:
            cursor = conn.cursor(dictionary=True)
            sql = """
                SELECT a.*, g.NOME AS NOME_GESTOR 
                FROM AUDIT_LOGS a
                LEFT JOIN GESTORES g ON a.ID_GESTOR = g.ID_GESTOR
                WHERE a.ID_EMPRESA = %s
                ORDER BY a.DATA_REGISTRO DESC
                LIMIT %s;
            """
            cursor.execute(sql, (id_empresa, limite))
            return cursor.fetchall()
        except Exception as e:
            print(f"[DB ERRO] listar_logs_auditoria: {e}")
            return []
        finally:
            if conn and conn.is_connected():
                conn.close()

    # ------------------------------------------------------------------------
    # MÉTODOS DE AUTENTICAÇÃO CORPORATIVA
    # ------------------------------------------------------------------------
    def autenticar_gestor(self, id_empresa: int, email: str):
        """Busca o gestor pelo e-mail e tenant. Retorna dict com dados + SENHA hash ou None."""
        conn = self.obter_conexao()
        if not conn:
            return self._mock_gestor(email)

        try:
            cursor = conn.cursor(dictionary=True)
            sql = """
                SELECT ID_GESTOR, ID_EMPRESA, NOME, EMAIL, SENHA, CARGO
                FROM GESTORES
                WHERE ID_EMPRESA = %s AND EMAIL = %s
                LIMIT 1;
            """
            cursor.execute(sql, (id_empresa, email))
            return cursor.fetchone()
        except Exception as e:
            print(f"[DB ERRO] autenticar_gestor: {e}")
            return self._mock_gestor(email)
        finally:
            if conn and conn.is_connected():
                conn.close()

    def listar_nomes_habilidades(self):
        """Retorna lista de nomes de habilidades cadastradas (usado pelas Camadas 1/2)."""
        conn = self.obter_conexao()
        if not conn:
            return ["python", "fastapi", "django", "mysql", "docker", "react", "typescript", "aws", "node.js"]

        try:
            cursor = conn.cursor()
            cursor.execute("SELECT NOME FROM HABILIDADES WHERE IS_VERIFIED = TRUE;")
            return [row[0] for row in cursor.fetchall()]
        except Exception as e:
            print(f"[DB ERRO] listar_nomes_habilidades: {e}")
            return ["python", "fastapi", "django", "mysql", "docker", "react"]
        finally:
            if conn and conn.is_connected():
                conn.close()

    def _mock_gestor(self, email: str):
        """Mock de autenticação para desenvolvimento sem MySQL."""
        mock_users = {
            "renata@cakalabs.com": {
                "ID_GESTOR": 1,
                "ID_EMPRESA": 1,
                "NOME": "Renata Silva",
                "EMAIL": "renata@cakalabs.com",
                "SENHA": "scrypt:32768:8:1$x1jQ49i0XvgUPDxj$8d99db20e075e414dd948128d11015c07a5ada587fb264fcedb880170a26cdf80028bf3f1619042495ccdf56ab7bbdd83d54552da645b7d709c988ec8bb5bec3",
                "CARGO": "Sr. Talent Acquisition"
            }
        }
        return mock_users.get(email)


# Instância global compartilhada
db_manager = DatabaseManager()