import mysql.connector
import os
from dotenv import load_dotenv

load_dotenv()


class DatabaseManager:

    def __init__(self):
        self.host=os.getenv("DB_HOST")
        self.user=os.getenv("DB_USER")
        self.password=os.getenv("DB_PASS")
        self.database=os.getenv("DB_NAME")
        self.conexao=self._conectar()

    def _conectar(self):
        try:
            conexao = mysql.connector.connect(
              host=self.host,           
              user=self.user,
              password=self.password,
              database=self.database
            ) 

            if conexao.is_connected():
                print(f"Conectado com sucesso ao servidor: {self.host}")
                return conexao
            
        except Exception as e:
            print(f"Erro ao conectar: {e}")
            return None
    
    def iniciar_banco(self):
        if self.conexao and self.conexao.is_connected():
            cursor = self.conexao.cursor()
            
            tabelas = [
            """
            CREATE TABLE IF NOT EXISTS EMPRESA(
            ID_EMPRESA INT AUTO_INCREMENT, 
            NOME VARCHAR(150),
            CNPJ VARCHAR(18),
            DATA_CADASTRO TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (ID_EMPRESA)         
            );
            """,
            """
            CREATE TABLE IF  NOT EXISTS  GESTORES(
            ID_GESTOR INT AUTO_INCREMENT,
            NOME VARCHAR(150),
            EMAIL VARCHAR(100) UNIQUE,
            SENHA VARCHAR(65),
            ID_EMPRESA INT,
            PRIMARY KEY (ID_GESTOR),

            CONSTRAINT fk_ID_GESTOR_EMPRESA FOREIGN KEY (ID_EMPRESA) REFERENCES EMPRESA (ID_EMPRESA)             
            ON DELETE CASCADE
            ON UPDATE CASCADE    
            );     
            """,                        
            """
            CREATE TABLE IF NOT EXISTS CANDIDATO(
                ID_CANDIDATO INT AUTO_INCREMENT PRIMARY KEY,
                ID_EMPRESA INT,
                NOME VARCHAR(150) NOT NULL,
                EMAIL VARCHAR(100) NOT NULL,
                TELEFONE VARCHAR(30),
                CIDADE_ESTADO VARCHAR(100),
                CEP VARCHAR(10),
                RESUMO_PROFISSIONAL TEXT,
                CARGO_ATUAL VARCHAR(150),
                PORTIFOLIO_LINKS TEXT, 
                LINKEDIN VARCHAR(255),
                INFORMACOES_ADICIONAIS TEXT,
                RESUMO_IA TEXT DEFAULT NULL,
                IS_ATIVO BOOLEAN DEFAULT TRUE, -- LGPD: Soft Delete. Se for FALSE, ele "some" da tela do RH, mas não quebra o banco.
                DATA_CADASTRO TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE KEY (EMAIL, ID_EMPRESA),
                CONSTRAINT fk_ID_CANDIDATO_EMPRESA FOREIGN KEY (ID_EMPRESA) REFERENCES EMPRESA (ID_EMPRESA) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4; 
            """,
            """
            CREATE TABLE IF NOT EXISTS VAGAS( 
            ID_VAGA INT AUTO_INCREMENT, 
            ID_EMPRESA INT, 
            ID_GESTOR INT,
            NOME VARCHAR(255),
            DESCRICAO TEXT,
            CURRICULO_PATH VARCHAR(255),
            PRIMARY KEY (ID_VAGA),
            CONSTRAINT fk_ID_VAGA_EMPRESA FOREIGN KEY (ID_EMPRESA) REFERENCES EMPRESA (ID_EMPRESA)
            ON DELETE CASCADE 
            ON UPDATE CASCADE,
            
            CONSTRAINT fk_VAGA_GESTOR FOREIGN KEY (ID_GESTOR) REFERENCES GESTORES (ID_GESTOR)
            ON DELETE CASCADE
            ON UPDATE CASCADE 
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS CANDIDATO_VAGA (
                ID_APLICACAO INT AUTO_INCREMENT PRIMARY KEY,
                ID_CANDIDATO INT,
                ID_VAGA INT,
                SCORE_TOTAL FLOAT DEFAULT 0.0, -- O Score fica AQUI! É o score DESTE candidato para ESTA vaga.
                STATUS_PROCESSO VARCHAR(50) DEFAULT 'NOVO', -- O Kanban fica AQUI! (Novo, Em Entrevista, Rejeitado, Aprovado)
                DATA_APLICACAO TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT fk_app_candidato FOREIGN KEY (ID_CANDIDATO) REFERENCES CANDIDATO (ID_CANDIDATO) ON DELETE CASCADE,
                CONSTRAINT fk_app_vaga FOREIGN KEY (ID_VAGA) REFERENCES VAGAS (ID_VAGA) ON DELETE CASCADE
            );
            """,
            """               
            CREATE TABLE IF NOT EXISTS HABILIDADES(
            ID_HABILIDADE INT AUTO_INCREMENT,
            NOME VARCHAR(50) UNIQUE, 
            IS_VERIFIED BOOLEAN, 
            PRIMARY KEY (ID_HABILIDADE)        
            );
            """,
            """               
            CREATE TABLE IF NOT EXISTS VAGA_HABILIDADE(
            ID_VAGA INT, 
            ID_HABILIDADE INT, 
            PESO TINYINT, 
            
            PRIMARY KEY (ID_VAGA, ID_HABILIDADE),
            CONSTRAINT fk_ID_VAGA FOREIGN KEY (ID_VAGA) REFERENCES VAGAS (ID_VAGA)
            ON DELETE CASCADE 
            ON UPDATE CASCADE, 
            
            CONSTRAINT fk_ID_HABILIDADE FOREIGN KEY (ID_HABILIDADE) REFERENCES HABILIDADES (ID_HABILIDADE)
            ON DELETE CASCADE 
            ON UPDATE CASCADE 
            );
            """,
            """               
            CREATE TABLE IF NOT EXISTS TERMOS_BLOQUEADOS (
            ID_TERMO INT  AUTO_INCREMENT,
            ID_EMPRESA INT, 
            TERMOBLOQUEADO VARCHAR(50),
            PRIMARY KEY (ID_TERMO),
                        
            CONSTRAINT fk_EMPRESA_TERMOS FOREIGN KEY (ID_EMPRESA) REFERENCES EMPRESA(ID_EMPRESA)
            ON DELETE CASCADE 
            ON UPDATE CASCADE
            );
            """,
            """  
            CREATE TABLE IF NOT EXISTS EXPERIENCIAS_PROFISSIONAIS(
            ID_EXPERIENCIA INT AUTO_INCREMENT,
            ID_CANDIDATO INT,
            NOME_EMPRESA VARCHAR(255),
            CARGO VARCHAR(150),
            DESCRICAO TEXT,
            DATA_INICIO DATE,
            DATA_FIM DATE, 
            
            PRIMARY KEY (ID_EXPERIENCIA),
            CONSTRAINT fk_ID_CANDIDATO_EXPERIENCIA FOREIGN KEY (ID_CANDIDATO) REFERENCES CANDIDATO (ID_CANDIDATO)
            ON DELETE CASCADE
            ON UPDATE CASCADE
            );
            """,
            """ 
            CREATE TABLE IF NOT EXISTS CANDIDATO_HABILIDADE(
            ID_CANDIDATO INT, 
            ID_HABILIDADE INT,  
            
            PRIMARY KEY (ID_CANDIDATO, ID_HABILIDADE),
            CONSTRAINT fk_ID_CANDIDATO FOREIGN KEY (ID_CANDIDATO) REFERENCES CANDIDATO (ID_CANDIDATO)
            ON DELETE CASCADE 
            ON UPDATE CASCADE, 
            
            CONSTRAINT fk_ID_HABILIDADE_CANDIDATO FOREIGN KEY (ID_HABILIDADE) REFERENCES HABILIDADES (ID_HABILIDADE)
            ON DELETE CASCADE 
            ON UPDATE CASCADE 
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS FORMACAO_ACADEMICA(
            ID_FORMACAO INT AUTO_INCREMENT,
            ID_CANDIDATO INT,
            NOME_FORMACAO VARCHAR(100),
            INSTITUICAO VARCHAR(150),
            NIVEL_FORMACAO TINYINT,
            COMECO DATE, 
            FIM DATE,

            PRIMARY KEY (ID_FORMACAO), 
            CONSTRAINT fk_CANDIDATO_FORMACAO FOREIGN KEY (ID_CANDIDATO) REFERENCES CANDIDATO(ID_CANDIDATO)
            ON DELETE CASCADE
            ON UPDATE CASCADE
            );

            """,
            """
            CREATE TABLE IF NOT EXISTS LOGS_SISTEMA(
            ID_LOG INT AUTO_INCREMENT,
            ID_GESTOR INT,
            ACAO TEXT,
            DATA_REGISTRO TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            PRIMARY KEY (ID_LOG), 
            CONSTRAINT fk_ID_GESTOR_SISTEMA FOREIGN KEY (ID_GESTOR) REFERENCES GESTORES(ID_GESTOR)
            );
            
            """,
            """
            CREATE TABLE IF NOT EXISTS LINK_CANDIDATO(
            ID_LINK INT AUTO_INCREMENT,
            ID_CANDIDATO INT,
            TIPO_LINK VARCHAR(60),
            URL VARCHAR(255),
            PRIMARY KEY(ID_LINK),
            CONSTRAINT fk_LINK_CANDIDATO FOREIGN KEY (ID_CANDIDATO) REFERENCES CANDIDATO (ID_CANDIDATO)
            ON DELETE CASCADE
            ON UPDATE CASCADE 
            )
            """ 
            ]
            try:
                for query in tabelas:
                    cursor.execute(query)
                    print("Mais uma tabela criada...")
                
                print("concluído: Todas as tabelas verificadas/criadas no MySQL!")
                
            except Exception as e:
                print(f"Erro ao forjar o banco: {e}")
                
            finally:
                cursor.close()
              

    def salvar_candidato(self,dados):
        if self.conexao and self.conexao.is_connected():
            cursor = self.conexao.cursor()
            sql = "INSERT INTO CANDIDATO (NOME, EMAIL, TELEFONE, RESUMO_IA, ID_EMPRESA) VALUES (%s, %s, %s, %s, %s)"
            try:
                if isinstance(dados, tuple):
                    cursor.execute(sql, dados)
                    print("Candidato único cadastrado com sucesso!")
                
                elif isinstance(dados, list):
                    cursor.executemany(sql, dados)
                    print(f"{cursor.rowcount} currículos injetados com Sucesso!")
                    
                else:
                    raise ValueError("Formato inválido. Mande Lista ou Tupla.")
                self.conexao.commit()
            except Exception as e:  
                print(f"Erro: {e}")
                self.conexao.rollback()
            finally:
                
                cursor.close()
             

    def listar_candidatos(self,ID_EMPRESA):
        resultado = []
        if self.conexao and self.conexao.is_connected():
            cursor = self.conexao.cursor(dictionary=True)
            sql = 'SELECT * FROM CANDIDATO WHERE ID_EMPRESA = %s;'
            try:
                cursor.execute(sql, (ID_EMPRESA,))
                resultado = cursor.fetchall()

            except Exception as e:
                print(f"Erro: {e}")
            
            finally: 
                if self.conexao.is_connected():
                    cursor.close()
        return resultado
    
    def listar_nomes_habilidades(self):
        habilidades = []
        if self.conexao and self.conexao.is_connected():
            cursor = self.conexao.cursor()
            try:
                # Puxa só a coluna NOME da tabela
                cursor.execute("SELECT NOME FROM HABILIDADES;")
                resultados = cursor.fetchall()
                # Transforma a resposta do banco ['Python', 'SQL'] em uma lista limpa
                habilidades = [linha[0].lower() for linha in resultados]
            except Exception as e:
                print(f"[ERRO DB] Falha ao buscar habilidades: {e}")
            finally:
                cursor.close()
        return habilidades

   

if __name__ == "__main__":
    banco = DatabaseManager()
    banco.iniciar_banco()
    