"""
============================================================================
CK ATS V2 - GERENCIADOR DE BANCO DE DADOS (MySQL 8.0 Multi-Tenant)
Gerenciamento de Pool de Conexões, Isolamento Lógico e Trilha de Auditoria
Autor: Arthur Carvalho / CakaLabs
============================================================================
"""

import os
from datetime import datetime, timezone
from flask import current_app, has_app_context
import mysql.connector
from mysql.connector import pooling
from dotenv import load_dotenv

load_dotenv()


class _CompatRow(dict):
    def __getitem__(self, key):
        if isinstance(key, int):
            return tuple(self.values())[key]
        try:
            return super().__getitem__(key)
        except KeyError:
            key_lower = str(key).lower()
            for existing_key, value in self.items():
                if existing_key.lower() == key_lower:
                    return value
            raise

    def get(self, key, default=None):
        try:
            return self[key]
        except (KeyError, IndexError):
            return default


def _compat_dict_row(cursor):
    columns = [column.name for column in cursor.description]

    def make_row(values):
        return _CompatRow(zip(columns, values, strict=True))

    return make_row


class DatabaseManager:
    """
    Gerenciador de dados compatível com Supabase Postgres e MySQL legado.
    Garante o isolamento lógico obrigatório de dados via Tenant ID (ID_EMPRESA).
    """

    _pool = None

    def __init__(self):
        self.supabase_db_url = os.getenv("SUPABASE_DB_URL", "").strip()
        self.demo_mode = os.getenv(
            "DEMO_MODE", "true" if not self.supabase_db_url else "false"
        ).lower() in {"1", "true", "yes"}
        self.backend = (
            "postgres"
            if self.supabase_db_url
            else os.getenv("DB_BACKEND", "memory").strip().lower()
        )
        self.host = os.getenv("DB_HOST", "localhost")
        self.user = os.getenv("DB_USER", "root")
        self.password = os.getenv("DB_PASS", "")
        self.database = os.getenv("DB_NAME", "ck_ats_v2")
        self.port = int(os.getenv("DB_PORT", 3306))
        if self.backend not in {"postgres", "mysql", "memory"}:
            raise ValueError("DB_BACKEND deve ser postgres, mysql ou memory.")
        if self.backend == "mysql":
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
        """Obtém conexão configurada; sem backend remoto usa o seed em memória."""
        if self.backend == "memory":
            return None

        if self.backend == "postgres":
            try:
                import psycopg

                return psycopg.connect(self.supabase_db_url, connect_timeout=5)
            except Exception as exc:
                raise RuntimeError(
                    "Não foi possível conectar ao Supabase Postgres."
                ) from exc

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

    def _cursor(self, conn, dictionary: bool = False):
        if self.backend == "postgres":
            if dictionary:
                return conn.cursor(row_factory=_compat_dict_row)
            return conn.cursor()
        if dictionary:
            return conn.cursor(dictionary=True)
        return conn.cursor()

    def _is_connected(self, conn) -> bool:
        if not conn:
            return False
        if self.backend == "postgres":
            return conn.closed == 0
        return conn.is_connected()

    def iniciar_banco(self):
        """Inicializa schema/seed remoto, ou seed fictício no modo local."""
        if self.backend == "memory":
            self._carregar_seed_memoria()
            return True

        conn = self.obter_conexao()
        if not conn:
            print("[DB] Ignorando inicialização: Servidor MySQL indisponível.")
            return False

        if self.backend == "postgres":
            schema_path = os.path.join(
                os.path.dirname(__file__), "schema_postgres.sql"
            )
            try:
                with open(schema_path, "r", encoding="utf-8") as schema_file:
                    statements = schema_file.read().split(";")
                with conn.cursor() as cursor:
                    for statement in statements:
                        if statement.strip():
                            cursor.execute(statement)
                conn.commit()
                return True
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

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
            if self._is_connected(conn):
                conn.close()

    def _carregar_seed_memoria(self):
        if self._mock_vagas_storage:
            return
        self._mock_vagas_storage.extend([
            {
                "ID_VAGA": 1, "ID_EMPRESA": 1, "TITULO": "Engenheiro(a) de APIs",
                "DEPARTAMENTO": "Produto demonstrativo", "LOCALIZACAO": "Remoto",
                "DESCRICAO": "Vaga fictícia para demonstrar triagem técnica.",
                "STATUS": "ATIVA", "TOTAL_CANDIDATOS": 2,
                "DATA_CRIACAO": "2026-01-01", "is_demo_seed": True,
            },
            {
                "ID_VAGA": 2, "ID_EMPRESA": 1, "TITULO": "Analista de Produto",
                "DEPARTAMENTO": "Produto demonstrativo", "LOCALIZACAO": "Remoto",
                "DESCRICAO": "Vaga fictícia para demonstrar o pipeline.",
                "STATUS": "ATIVA", "TOTAL_CANDIDATOS": 1,
                "DATA_CRIACAO": "2026-01-01", "is_demo_seed": True,
            },
        ])
        self._mock_vagas_skills.update({
            1: [
                {"nome": "python", "peso": 5},
                {"nome": "postgresql", "peso": 4},
                {"nome": "docker", "peso": 3},
            ],
            2: [
                {"nome": "product discovery", "peso": 5},
                {"nome": "sql", "peso": 3},
            ],
        })
        self._mock_candidatos_storage.extend([
            {
                "ID_CANDIDATO": 101, "ID_EMPRESA": 1, "NOME": "Alex Exemplo",
                "EMAIL": "alex@example.invalid", "TELEFONE": "-",
                "CIDADE_ESTADO": "Localidade fictícia",
                "CARGO_ATUAL": "Pessoa Desenvolvedora de APIs",
                "RESUMO_PROFISSIONAL": "Perfil inteiramente sintético para demonstração.",
                "RESUMO_IA": "Demonstra experiência fictícia com APIs e Python.",
                "DATA_CADASTRO": "2026-01-01", "SCORE_MEDIO": 92.0,
                "is_demo_seed": True, "created_by_demo": False,
            },
            {
                "ID_CANDIDATO": 102, "ID_EMPRESA": 1, "NOME": "Bia Demonstração",
                "EMAIL": "bia@example.invalid", "TELEFONE": "-",
                "CIDADE_ESTADO": "Localidade fictícia",
                "CARGO_ATUAL": "Analista de Dados",
                "RESUMO_PROFISSIONAL": "Perfil inteiramente sintético para demonstração.",
                "RESUMO_IA": "Demonstra experiência fictícia com SQL e análise.",
                "DATA_CADASTRO": "2026-01-01", "SCORE_MEDIO": 84.0,
                "is_demo_seed": True, "created_by_demo": False,
            },
            {
                "ID_CANDIDATO": 103, "ID_EMPRESA": 1, "NOME": "Caio Amostra",
                "EMAIL": "caio@example.invalid", "TELEFONE": "-",
                "CIDADE_ESTADO": "Localidade fictícia",
                "CARGO_ATUAL": "Pessoa Engenheira de Software",
                "RESUMO_PROFISSIONAL": "Perfil inteiramente sintético para demonstração.",
                "RESUMO_IA": "Demonstra experiência fictícia em tecnologia.",
                "DATA_CADASTRO": "2026-01-01", "SCORE_MEDIO": 76.0,
                "is_demo_seed": True, "created_by_demo": False,
            },
        ])
        self._mock_aplicacoes_storage.extend([
            {
                "ID_APLICACAO": 1, "ID_CANDIDATO": 101, "ID_VAGA": 1,
                "SCORE_TOTAL": 92.0, "STATUS_PROCESSO": "ENTREVISTA",
                "DATA_APLICACAO": "2026-01-01", "is_demo_seed": True,
            },
            {
                "ID_APLICACAO": 2, "ID_CANDIDATO": 102, "ID_VAGA": 1,
                "SCORE_TOTAL": 84.0, "STATUS_PROCESSO": "EM_ANALISE",
                "DATA_APLICACAO": "2026-01-01", "is_demo_seed": True,
            },
            {
                "ID_APLICACAO": 3, "ID_CANDIDATO": 103, "ID_VAGA": 2,
                "SCORE_TOTAL": 76.0, "STATUS_PROCESSO": "NOVO",
                "DATA_APLICACAO": "2026-01-01", "is_demo_seed": True,
            },
        ])

    # ------------------------------------------------------------------------
    # MÉTODOS DE AUTENTICAÇÃO E GESTÃO DE ACESSO
    # ------------------------------------------------------------------------

    # ------------------------------------------------------------------------
    # MÉTODOS MULTI-TENANT: VAGAS & PIPELINE
    # ------------------------------------------------------------------------
    _mock_vagas_storage = []
    _mock_vagas_skills = {}
    _mock_candidatos_storage = []
    _mock_aplicacoes_storage = []

    def listar_vagas(self, id_empresa: int, somente_seed: bool = False):
        """Retorna todas as vagas ativas de um tenant específico com contagem de candidatos."""
        if somente_seed and self.backend not in {"memory", "postgres"}:
            raise RuntimeError(
                "A base de demonstração não identifica registros fictícios."
            )

        conn = self.obter_conexao()
        if not conn:
            candidatos_por_id = {
                candidato["ID_CANDIDATO"]: candidato
                for candidato in self._mock_candidatos_storage
                if candidato["ID_EMPRESA"] == id_empresa
                and (not somente_seed or candidato.get("is_demo_seed", False))
            }
            vagas = [
                vaga for vaga in self._mock_vagas_storage
                if vaga["ID_EMPRESA"] == id_empresa
                and (not somente_seed or vaga.get("is_demo_seed", False))
            ]
            resultados = []
            for vaga in vagas:
                total_candidatos = sum(
                    aplicacao["ID_VAGA"] == vaga["ID_VAGA"]
                    and aplicacao["ID_CANDIDATO"] in candidatos_por_id
                    and (
                        not somente_seed
                        or aplicacao.get("is_demo_seed", False)
                    )
                    for aplicacao in self._mock_aplicacoes_storage
                )
                resultados.append({
                    **vaga,
                    "TOTAL_CANDIDATOS": total_candidatos,
                })
            return resultados

        try:
            cursor = self._cursor(conn, dictionary=True)
            candidate_seed = " AND c.IS_DEMO_SEED = TRUE" if somente_seed else ""
            application_seed = (
                " AND cv.IS_DEMO_SEED = TRUE" if somente_seed else ""
            )
            vacancy_seed = " AND v.IS_DEMO_SEED = TRUE" if somente_seed else ""
            sql = """
                SELECT v.*, COUNT(c.ID_CANDIDATO) AS TOTAL_CANDIDATOS
                FROM VAGAS v
                LEFT JOIN CANDIDATO_VAGA cv ON v.ID_VAGA = cv.ID_VAGA
                LEFT JOIN CANDIDATO c ON cv.ID_CANDIDATO = c.ID_CANDIDATO
                    AND c.ID_EMPRESA = v.ID_EMPRESA
                    AND c.IS_ATIVO = TRUE
            """ + candidate_seed + application_seed + """
                WHERE v.ID_EMPRESA = %s
            """ + vacancy_seed + """
                GROUP BY v.ID_VAGA
                ORDER BY v.DATA_CRIACAO DESC;
            """
            cursor.execute(sql, (id_empresa,))
            return cursor.fetchall()
        except Exception as exc:
            raise RuntimeError("Não foi possível carregar as vagas.") from exc
        finally:
            if self._is_connected(conn):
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
                "DATA_CRIACAO": datetime.now(timezone.utc).isoformat(),
                "is_demo_seed": False,
                "created_by_demo": True,
            }
            self._mock_vagas_storage.insert(0, nova_vaga)
            self._mock_vagas_skills[novo_id] = habilidades_pesos or [{"nome": "Geral", "peso": 3}]
            return novo_id

        try:
            cursor = conn.cursor()
            if self.backend == "postgres":
                cursor.execute(
                    """
                    INSERT INTO VAGAS
                        (ID_EMPRESA, ID_GESTOR, TITULO, DEPARTAMENTO, LOCALIZACAO,
                         DESCRICAO, CREATED_BY_DEMO)
                    VALUES (%s, %s, %s, %s, %s, %s, TRUE)
                    RETURNING ID_VAGA;
                    """,
                    (id_empresa, id_gestor, titulo, departamento, localizacao, descricao),
                )
                id_vaga = cursor.fetchone()[0]
            else:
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

                if self.backend == "postgres":
                    cursor.execute(
                        """
                        INSERT INTO HABILIDADES (NOME, CREATED_BY_DEMO)
                        VALUES (%s, TRUE)
                        ON CONFLICT (NOME) DO NOTHING;
                        """,
                        (nome_hab,),
                    )
                else:
                    cursor.execute("INSERT IGNORE INTO HABILIDADES (NOME) VALUES (%s);", (nome_hab,))
                cursor.execute("SELECT ID_HABILIDADE FROM HABILIDADES WHERE NOME = %s;", (nome_hab,))
                row = cursor.fetchone()
                if row:
                    id_hab = row[0]
                    if self.backend == "postgres":
                        cursor.execute(
                            """
                            INSERT INTO VAGA_HABILIDADE (ID_VAGA, ID_HABILIDADE, PESO)
                            VALUES (%s, %s, %s)
                            ON CONFLICT (ID_VAGA, ID_HABILIDADE)
                            DO UPDATE SET PESO = EXCLUDED.PESO;
                            """,
                            (id_vaga, id_hab, peso),
                        )
                    else:
                        cursor.execute("""
                            INSERT INTO VAGA_HABILIDADE (ID_VAGA, ID_HABILIDADE, PESO)
                            VALUES (%s, %s, %s)
                            ON DUPLICATE KEY UPDATE PESO = %s;
                        """, (id_vaga, id_hab, peso, peso))

            conn.commit()
            cursor.close()
            return id_vaga
        except Exception as e:
            if conn:
                conn.rollback()
            print(f"[DB ERRO] cadastrar_vaga: {e}")
            return None
        finally:
            if self._is_connected(conn):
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
            cursor = self._cursor(conn, dictionary=True)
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
            if self._is_connected(conn):
                conn.close()

    def listar_candidatos_vaga(
        self, id_vaga: int, id_empresa: int, somente_seed: bool = False
    ):
        """Retorna candidatos aplicados a uma vaga com seus scores de aderência."""
        if somente_seed and self.backend not in {"memory", "postgres"}:
            raise RuntimeError(
                "A base de demonstração não identifica registros fictícios."
            )

        conn = self.obter_conexao()
        if not conn:
            # Monta visão mock a partir do storage em memória
            mapa_cand = {
                c["ID_CANDIDATO"]: c
                for c in self._mock_candidatos_storage
                if c["ID_EMPRESA"] == id_empresa
                and (not somente_seed or c.get("is_demo_seed", False))
            }
            aplicacoes_vaga = [
                a for a in self._mock_aplicacoes_storage
                if a["ID_VAGA"] == id_vaga
                and (
                    not somente_seed
                    or a.get("is_demo_seed", False)
                )
            ]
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
            cursor = self._cursor(conn, dictionary=True)
            seed_filter = (
                " AND c.IS_DEMO_SEED = TRUE AND cv.IS_DEMO_SEED = TRUE"
                if somente_seed
                else ""
            )
            sql = """
                SELECT c.ID_CANDIDATO, c.NOME, c.EMAIL, c.TELEFONE, c.CIDADE_ESTADO, 
                       c.CARGO_ATUAL, c.RESUMO_IA, cv.ID_APLICACAO, cv.SCORE_TOTAL, 
                       cv.STATUS_PROCESSO, cv.DATA_APLICACAO
                FROM CANDIDATO_VAGA cv
                INNER JOIN CANDIDATO c ON cv.ID_CANDIDATO = c.ID_CANDIDATO
                WHERE cv.ID_VAGA = %s AND c.ID_EMPRESA = %s AND c.IS_ATIVO = TRUE
            """ + seed_filter + """
                ORDER BY cv.SCORE_TOTAL DESC;
            """
            cursor.execute(sql, (id_vaga, id_empresa))
            return cursor.fetchall()
        except Exception as e:
            print(f"[DB ERRO] listar_candidatos_vaga: {e}")
            return []
        finally:
            if self._is_connected(conn):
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
            if self.backend == "postgres":
                sql = """
                    UPDATE CANDIDATO_VAGA AS cv
                    SET STATUS_PROCESSO = %s
                    FROM CANDIDATO AS c
                    WHERE cv.ID_CANDIDATO = c.ID_CANDIDATO
                      AND cv.ID_APLICACAO = %s AND c.ID_EMPRESA = %s;
                """
            else:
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
            if self._is_connected(conn):
                conn.close()

    def salvar_candidato_pipeline(self, id_empresa: int, id_vaga: int, dados_pipeline: dict):
        """
        Persiste no banco de dados (ou mock storage) os dados extraídos pelo PipelineOrquestrador.
        """
        cand_info = dados_pipeline.get("candidato", {})
        score_info = dados_pipeline.get("score", {})
        ia_info = dados_pipeline.get("analise_ia", {})

        nome = cand_info.get("nome", "Candidato Sem Nome").strip()
        email = cand_info.get("email") or (
            f"demo-{int(dados_pipeline.get('score', {}).get('score_final', 0))}@example.invalid"
        )
        email = email.strip()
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
                "SCORE_MEDIO": score_total,
                "is_demo_seed": False,
                "created_by_demo": True,
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            self._mock_candidatos_storage.insert(0, novo_candidato)

            novo_id_app = max([a["ID_APLICACAO"] for a in self._mock_aplicacoes_storage], default=0) + 1  # type: ignore[operator]
            nova_app = {
                "ID_APLICACAO": novo_id_app,
                "ID_CANDIDATO": novo_id_cand,
                "ID_VAGA": id_vaga,
                "SCORE_TOTAL": score_total,
                "STATUS_PROCESSO": status_ats,
                "DATA_APLICACAO": datetime.now(timezone.utc).isoformat(),
                "is_demo_seed": False,
                "created_by_demo": True,
                "created_at": datetime.now(timezone.utc).isoformat(),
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
            if self.backend == "postgres":
                cursor.execute(
                    """
                    INSERT INTO CANDIDATO
                        (ID_EMPRESA, NOME, EMAIL, TELEFONE, CIDADE_ESTADO, CARGO_ATUAL,
                         RESUMO_PROFISSIONAL, RESUMO_IA, LINKEDIN, CREATED_BY_DEMO)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, TRUE)
                    ON CONFLICT (EMAIL, ID_EMPRESA) DO UPDATE SET
                        NOME = EXCLUDED.NOME,
                        TELEFONE = EXCLUDED.TELEFONE,
                        CARGO_ATUAL = EXCLUDED.CARGO_ATUAL,
                        RESUMO_IA = EXCLUDED.RESUMO_IA;
                    """,
                    (id_empresa, nome, email, telefone, cidade_estado, cargo_atual,
                     resumo_prof, resumo_ia, linkedin),
                )
            else:
                # 1. Inserir ou atualizar Candidato
                sql_cand = """
                    INSERT INTO CANDIDATO (ID_EMPRESA, NOME, EMAIL, TELEFONE, CIDADE_ESTADO, CARGO_ATUAL, RESUMO_PROFISSIONAL, RESUMO_IA, LINKEDIN)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        NOME = %s, TELEFONE = %s, CARGO_ATUAL = %s, RESUMO_IA = %s;
                """
                cursor.execute(
                    sql_cand,
                    (id_empresa, nome, email, telefone, cidade_estado, cargo_atual,
                     resumo_prof, resumo_ia, linkedin, nome, telefone, cargo_atual, resumo_ia),
                )
            
            cursor.execute("SELECT ID_CANDIDATO FROM CANDIDATO WHERE ID_EMPRESA = %s AND EMAIL = %s LIMIT 1;", (id_empresa, email))
            row = cursor.fetchone()
            id_candidato = row[0] if row else cursor.lastrowid

            # 2. Inserir ou atualizar Aplicação na Vaga
            if self.backend == "postgres":
                cursor.execute(
                    """
                    INSERT INTO CANDIDATO_VAGA
                        (ID_CANDIDATO, ID_VAGA, SCORE_TOTAL, STATUS_PROCESSO, CREATED_BY_DEMO)
                    VALUES (%s, %s, %s, %s, TRUE)
                    ON CONFLICT (ID_CANDIDATO, ID_VAGA) DO UPDATE SET
                        SCORE_TOTAL = EXCLUDED.SCORE_TOTAL,
                        STATUS_PROCESSO = EXCLUDED.STATUS_PROCESSO
                    RETURNING ID_APLICACAO;
                    """,
                    (id_candidato, id_vaga, score_total, status_ats),
                )
                id_aplicacao = cursor.fetchone()[0]
            else:
                sql_app = """
                    INSERT INTO CANDIDATO_VAGA (ID_CANDIDATO, ID_VAGA, SCORE_TOTAL, STATUS_PROCESSO)
                    VALUES (%s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        SCORE_TOTAL = %s, STATUS_PROCESSO = %s;
                """
                cursor.execute(sql_app, (id_candidato, id_vaga, score_total, status_ats, score_total, status_ats))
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
            if self._is_connected(conn):
                conn.close()

    # ------------------------------------------------------------------------
    # MÉTODOS MULTI-TENANT: BANCO DE TALENTOS GLOBAL
    # ------------------------------------------------------------------------
    def listar_banco_talentos(
        self,
        id_empresa: int,
        termo_busca: str = "",
        habilidade: str = "",
        somente_seed: bool = False,
    ):
        """Busca global de candidatos cadastrados na empresa (LGPD: IS_ATIVO = TRUE)."""
        if somente_seed and self.backend not in {"memory", "postgres"}:
            raise RuntimeError(
                "A base de demonstração não identifica registros fictícios."
            )

        conn = self.obter_conexao()
        if not conn:
            lista = [
                candidato for candidato in self._mock_candidatos_storage
                if candidato["ID_EMPRESA"] == id_empresa
                and (not somente_seed or candidato.get("is_demo_seed", False))
            ]
            if termo_busca:
                t = termo_busca.lower()
                lista = [c for c in lista if t in str(c["NOME"]).lower() or t in str(c["EMAIL"]).lower() or t in str(c.get("CARGO_ATUAL", "")).lower()]
            resultados = []
            for candidato in lista:
                scores = [
                    aplicacao["SCORE_TOTAL"]
                    for aplicacao in self._mock_aplicacoes_storage
                    if aplicacao["ID_CANDIDATO"] == candidato["ID_CANDIDATO"]
                    and (
                        not somente_seed
                        or aplicacao.get("is_demo_seed", False)
                    )
                ]
                resultados.append({
                    **candidato,
                    "SCORE_MEDIO": sum(scores) / len(scores) if scores else 0,
                })
            return resultados

        try:
            cursor = self._cursor(conn, dictionary=True)
            score_seed_filter = (
                " AND cv.IS_DEMO_SEED = TRUE" if somente_seed else ""
            )
            sql = f"""
                SELECT c.ID_CANDIDATO, c.NOME, c.EMAIL, c.TELEFONE, c.CIDADE_ESTADO, 
                       c.CARGO_ATUAL, c.RESUMO_PROFISSIONAL, c.DATA_CADASTRO,
                       COALESCE((SELECT AVG(cv.SCORE_TOTAL) FROM CANDIDATO_VAGA cv
                                 WHERE cv.ID_CANDIDATO = c.ID_CANDIDATO{score_seed_filter}), 0) AS SCORE_MEDIO
                FROM CANDIDATO c
                WHERE c.ID_EMPRESA = %s AND c.IS_ATIVO = TRUE
            """
            if somente_seed:
                sql += " AND c.IS_DEMO_SEED = TRUE"
            params: list = [id_empresa]

            if termo_busca:
                sql += " AND (c.NOME LIKE %s OR c.EMAIL LIKE %s OR c.CARGO_ATUAL LIKE %s)"
                termo = f"%{termo_busca}%"
                params.extend([termo, termo, termo])

            sql += " ORDER BY c.DATA_CADASTRO DESC LIMIT 50;"
            cursor.execute(sql, tuple(params))
            return cursor.fetchall()
        except Exception as exc:
            raise RuntimeError(
                "Não foi possível carregar o banco de talentos."
            ) from exc
        finally:
            if self._is_connected(conn):
                conn.close()

    # ------------------------------------------------------------------------
    # MÉTODOS DE AUDITORIA & TELEMETRIA
    # ------------------------------------------------------------------------
    def obter_metricas_dashboard(self, id_empresa: int, somente_seed: bool = False):
        """Retorna contagens calculadas a partir de vagas, perfis e candidaturas."""
        if somente_seed and self.backend not in {"memory", "postgres"}:
            raise RuntimeError(
                "A base de demonstração não identifica registros fictícios."
            )

        conn = self.obter_conexao()
        if not conn:
            candidatos = [
                candidato for candidato in self._mock_candidatos_storage
                if candidato["ID_EMPRESA"] == id_empresa
                and (not somente_seed or candidato.get("is_demo_seed", False))
            ]
            candidato_ids = {candidato["ID_CANDIDATO"] for candidato in candidatos}
            aplicacoes = [
                aplicacao for aplicacao in self._mock_aplicacoes_storage
                if aplicacao["ID_CANDIDATO"] in candidato_ids
                and (not somente_seed or aplicacao.get("is_demo_seed", False))
            ]
            vagas = [
                vaga for vaga in self._mock_vagas_storage
                if vaga["ID_EMPRESA"] == id_empresa
                and (not somente_seed or vaga.get("is_demo_seed", False))
            ]
            return {
                "candidaturas": len(aplicacoes),
                "perfis": len(candidatos),
                "vagas": len(vagas),
                "em_entrevista_ou_aprovados": sum(
                    aplicacao["STATUS_PROCESSO"] in ("ENTREVISTA", "APROVADO")
                    for aplicacao in aplicacoes
                ),
            }

        try:
            cursor = self._cursor(conn, dictionary=True)
            candidate_seed_filter = (
                " AND IS_DEMO_SEED = TRUE" if somente_seed else ""
            )
            aliased_candidate_seed_filter = (
                " AND c.IS_DEMO_SEED = TRUE" if somente_seed else ""
            )
            application_seed_filter = (
                " AND cv.IS_DEMO_SEED = TRUE" if somente_seed else ""
            )
            advanced_seed_filter = (
                aliased_candidate_seed_filter + application_seed_filter
            )
            vacancy_seed_filter = (
                " AND IS_DEMO_SEED = TRUE" if somente_seed else ""
            )
            cursor.execute(
                f"SELECT COUNT(*) AS cnt FROM CANDIDATO "
                f"WHERE ID_EMPRESA = %s AND IS_ATIVO = TRUE"
                f"{candidate_seed_filter};",
                (id_empresa,),
            )
            total_perfis = cursor.fetchone()["cnt"]
            cursor.execute(
                """
                SELECT COUNT(*) AS cnt
                FROM CANDIDATO_VAGA cv
                JOIN CANDIDATO c ON cv.ID_CANDIDATO = c.ID_CANDIDATO
                WHERE c.ID_EMPRESA = %s
                  AND c.IS_ATIVO = TRUE
                """ + aliased_candidate_seed_filter + application_seed_filter + ";",
                (id_empresa,),
            )
            total_candidaturas = cursor.fetchone()["cnt"]
            cursor.execute(
                """
                SELECT COUNT(*) AS cnt
                FROM CANDIDATO_VAGA cv
                JOIN CANDIDATO c ON cv.ID_CANDIDATO = c.ID_CANDIDATO
                WHERE c.ID_EMPRESA = %s
                  AND c.IS_ATIVO = TRUE
                  AND cv.STATUS_PROCESSO IN ('ENTREVISTA', 'APROVADO')
                """ + advanced_seed_filter + ";",
                (id_empresa,),
            )
            total_avancados = cursor.fetchone()["cnt"]
            cursor.execute(
                f"SELECT COUNT(*) AS cnt FROM VAGAS "
                f"WHERE ID_EMPRESA = %s{vacancy_seed_filter};",
                (id_empresa,),
            )
            total_vagas = cursor.fetchone()["cnt"]
            return {
                "candidaturas": total_candidaturas,
                "perfis": total_perfis,
                "vagas": total_vagas,
                "em_entrevista_ou_aprovados": total_avancados,
            }
        except Exception as exc:
            raise RuntimeError(
                "Não foi possível carregar as métricas do dashboard."
            ) from exc
        finally:
            if self._is_connected(conn):
                conn.close()

    _mock_audit_logs = []

    def limpar_ips_auditoria_demo(self, id_empresa: int):
        """Remove IPs antigos dos registros da empresa fictícia da demonstração."""
        conn = self.obter_conexao()
        if not conn:
            if self.backend == "memory":
                for log in self._mock_audit_logs:
                    if log.get("ID_EMPRESA") == id_empresa:
                        log.pop("IP_ORIGEM", None)
                return
            raise RuntimeError(
                "Não foi possível limpar os IPs antigos da demonstração."
            )

        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE AUDIT_LOGS
                SET IP_ORIGEM = NULL
                WHERE ID_EMPRESA = %s AND IP_ORIGEM IS NOT NULL;
                """,
                (id_empresa,),
            )
            conn.commit()
            cursor.close()
        except Exception as exc:
            conn.rollback()
            raise RuntimeError(
                "Não foi possível limpar os IPs antigos da demonstração."
            ) from exc
        finally:
            if self._is_connected(conn):
                conn.close()

    def registrar_acesso_demo(self):
        """Armazena somente contagem diária agregada, sem IP nem identidade."""
        if self.backend != "postgres":
            return None
        conn = self.obter_conexao()
        try:
            cursor = self._cursor(conn, dictionary=True)
            cursor.execute(
                """
                INSERT INTO DEMO_ACCESS_DAILY (ACCESS_DATE, HIT_COUNT)
                VALUES (CURRENT_DATE, 1)
                ON CONFLICT (ACCESS_DATE)
                DO UPDATE SET HIT_COUNT = DEMO_ACCESS_DAILY.HIT_COUNT + 1
                RETURNING HIT_COUNT;
                """
            )
            hit_count = cursor.fetchone()["hit_count"]
            conn.commit()
            return int(hit_count)
        except Exception:
            conn.rollback()
            raise
        finally:
            if self._is_connected(conn):
                conn.close()

    def reivindicar_notificacao_acesso_demo(self):
        """Marca atomicamente uma única notificação diária como enviada."""
        if self.backend != "postgres":
            return None
        conn = self.obter_conexao()
        try:
            cursor = self._cursor(conn, dictionary=True)
            cursor.execute(
                """
                UPDATE DEMO_ACCESS_DAILY
                SET NOTIFICATION_SENT_AT = CURRENT_TIMESTAMP
                WHERE ACCESS_DATE = CURRENT_DATE
                  AND NOTIFICATION_SENT_AT IS NULL
                RETURNING HIT_COUNT;
                """
            )
            row = cursor.fetchone()
            conn.commit()
            return int(row["hit_count"]) if row else None
        except Exception:
            conn.rollback()
            raise
        finally:
            if self._is_connected(conn):
                conn.close()

    def registrar_log_auditoria(self, id_empresa: int, id_gestor: int, acao: str, detalhes: str | None = None):
        """Registra ação crítica para compliance corporativo e rastreabilidade."""
        demo_mode = (
            current_app.config["DEMO_MODE"]
            if has_app_context()
            else self.demo_mode
        )
        if demo_mode:
            return

        conn = self.obter_conexao()
        if not conn:
            from datetime import datetime
            novo_id = max([l["ID_LOG"] for l in self._mock_audit_logs], default=0) + 1
            self._mock_audit_logs.insert(0, {
                "ID_LOG": novo_id,
                "ID_EMPRESA": id_empresa,
                "ID_GESTOR": id_gestor,
                "NOME_GESTOR": "Sistema",
                "ACAO": acao,
                "DETALHES": detalhes or "",
                "DATA_REGISTRO": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
            return

        try:
            cursor = conn.cursor()
            if self.backend == "postgres":
                cursor.execute(
                    """
                    INSERT INTO AUDIT_LOGS
                        (ID_EMPRESA, ID_GESTOR, ACAO, DETALHES, CREATED_BY_DEMO)
                    VALUES (%s, %s, %s, %s, FALSE);
                    """,
                    (id_empresa, id_gestor, acao, detalhes),
                )
            else:
                sql = "INSERT INTO AUDIT_LOGS (ID_EMPRESA, ID_GESTOR, ACAO, DETALHES) VALUES (%s, %s, %s, %s)"
                cursor.execute(sql, (id_empresa, id_gestor, acao, detalhes))
            conn.commit()
            cursor.close()
        except Exception as e:
            print(f"[DB ERRO] registrar_log_auditoria: {e}")
        finally:
            if self._is_connected(conn):
                conn.close()

    def listar_logs_auditoria(self, id_empresa: int, limite: int = 20):
        """Retorna os logs recentes de auditoria do tenant."""
        conn = self.obter_conexao()
        if not conn:
            return self._mock_audit_logs[:limite]

        try:
            cursor = self._cursor(conn, dictionary=True)
            sql = """
                SELECT a.ID_LOG, a.ID_EMPRESA, a.ID_GESTOR, a.ACAO,
                       a.DETALHES, a.DATA_REGISTRO, g.NOME AS NOME_GESTOR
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
            if self._is_connected(conn):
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
            cursor = self._cursor(conn, dictionary=True)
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
            if self._is_connected(conn):
                conn.close()

    def listar_nomes_habilidades(self):
        """Retorna lista de nomes de habilidades cadastradas (usado pelas Camadas 1/2)."""
        conn = self.obter_conexao()
        if not conn:
            return ["python", "postgresql", "docker", "product discovery", "sql"]

        try:
            cursor = conn.cursor()
            cursor.execute("SELECT NOME FROM HABILIDADES WHERE IS_VERIFIED = TRUE;")
            return [row[0] for row in cursor.fetchall()]
        except Exception as e:
            print(f"[DB ERRO] listar_nomes_habilidades: {e}")
            return ["python", "fastapi", "django", "mysql", "docker", "react"]
        finally:
            if self._is_connected(conn):
                conn.close()

    def _mock_gestor(self, email: str):
        """Usuário de serviço fictício para ambientes locais sem banco."""
        mock_users = {
            "demo@example.invalid": {
                "ID_GESTOR": 1,
                "ID_EMPRESA": 1,
                "NOME": "Recrutador Demo",
                "EMAIL": "demo@example.invalid",
                "SENHA": "disabled-demo-login",
                "CARGO": "Demonstração"
            }
        }
        return mock_users.get(email)


# Instância global compartilhada
db_manager = DatabaseManager()