-- ============================================================================
-- CK ATS V2 - SCRIPT DE CRIAÇÃO DO BANCO DE DADOS (MySQL 8.0)
-- Arquitetura Multi-Tenant com Isolamento Lógico por ID_EMPRESA
-- Autor: Arthur Carvalho / CakaLabs
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. TABELA DE TENANTS (EMPRESAS CLIENTES)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS EMPRESA (
    ID_EMPRESA INT AUTO_INCREMENT PRIMARY KEY,
    NOME VARCHAR(150) NOT NULL,
    CNPJ VARCHAR(18) UNIQUE,
    DATA_CADASTRO TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ----------------------------------------------------------------------------
-- 2. TABELA DE GESTORES / USUÁRIOS DE RH
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS GESTORES (
    ID_GESTOR INT AUTO_INCREMENT PRIMARY KEY,
    ID_EMPRESA INT NOT NULL,
    NOME VARCHAR(150) NOT NULL,
    EMAIL VARCHAR(100) NOT NULL UNIQUE,
    SENHA VARCHAR(255) NOT NULL, -- Armazenar hash (ex: bcrypt / pbkdf2)
    CARGO VARCHAR(100) DEFAULT 'Recrutador(a)',
    DATA_CADASTRO TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_gestor_empresa FOREIGN KEY (ID_EMPRESA) 
        REFERENCES EMPRESA (ID_EMPRESA) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ----------------------------------------------------------------------------
-- 3. TABELA DE VAGAS
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS VAGAS (
    ID_VAGA INT AUTO_INCREMENT PRIMARY KEY,
    ID_EMPRESA INT NOT NULL,
    ID_GESTOR INT,
    TITULO VARCHAR(255) NOT NULL,
    DEPARTAMENTO VARCHAR(150) DEFAULT 'Geral',
    LOCALIZACAO VARCHAR(150) DEFAULT 'Remoto',
    DESCRICAO TEXT,
    STATUS VARCHAR(30) DEFAULT 'ATIVA', -- ATIVA, PAUSADA, CONCLUIDA, CANCELADA
    DATA_CRIACAO TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_vaga_empresa FOREIGN KEY (ID_EMPRESA) 
        REFERENCES EMPRESA (ID_EMPRESA) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_vaga_gestor FOREIGN KEY (ID_GESTOR) 
        REFERENCES GESTORES (ID_GESTOR) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ----------------------------------------------------------------------------
-- 4. TABELA DE HABILIDADES (CATÁLOGO GLOBAL)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS HABILIDADES (
    ID_HABILIDADE INT AUTO_INCREMENT PRIMARY KEY,
    NOME VARCHAR(100) NOT NULL UNIQUE,
    IS_VERIFIED BOOLEAN DEFAULT TRUE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ----------------------------------------------------------------------------
-- 5. TABELA DE VAGA_HABILIDADE (PESOS ESTRATÉGICOS 1 A 5)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS VAGA_HABILIDADE (
    ID_VAGA INT NOT NULL,
    ID_HABILIDADE INT NOT NULL,
    PESO TINYINT NOT NULL DEFAULT 1 CHECK (PESO BETWEEN 1 AND 5),
    PRIMARY KEY (ID_VAGA, ID_HABILIDADE),
    CONSTRAINT fk_vh_vaga FOREIGN KEY (ID_VAGA) 
        REFERENCES VAGAS (ID_VAGA) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_vh_habilidade FOREIGN KEY (ID_HABILIDADE) 
        REFERENCES HABILIDADES (ID_HABILIDADE) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ----------------------------------------------------------------------------
-- 6. TABELA DE CANDIDATOS (BANCO DE TALENTOS)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS CANDIDATO (
    ID_CANDIDATO INT AUTO_INCREMENT PRIMARY KEY,
    ID_EMPRESA INT NOT NULL,
    NOME VARCHAR(150) NOT NULL,
    EMAIL VARCHAR(100) NOT NULL,
    TELEFONE VARCHAR(30),
    CIDADE_ESTADO VARCHAR(100),
    CARGO_ATUAL VARCHAR(150),
    RESUMO_PROFISSIONAL TEXT,
    RESUMO_IA TEXT DEFAULT NULL, -- Lazy Loading gerado por gatilho do usuário
    PORTFOLIO_LINKS TEXT,
    LINKEDIN VARCHAR(255),
    IS_ATIVO BOOLEAN DEFAULT TRUE, -- LGPD: Soft Delete
    DATA_CADASTRO TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_candidato_empresa_email (EMAIL, ID_EMPRESA),
    CONSTRAINT fk_candidato_empresa FOREIGN KEY (ID_EMPRESA) 
        REFERENCES EMPRESA (ID_EMPRESA) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ----------------------------------------------------------------------------
-- 7. TABELA DE CANDIDATO_VAGA (PIPELINE / KANBAN / SCORE MATEMÁTICO)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS CANDIDATO_VAGA (
    ID_APLICACAO INT AUTO_INCREMENT PRIMARY KEY,
    ID_CANDIDATO INT NOT NULL,
    ID_VAGA INT NOT NULL,
    SCORE_TOTAL FLOAT DEFAULT 0.0, -- Calculado pelo Motor Matemático (Camada 3)
    STATUS_PROCESSO VARCHAR(50) DEFAULT 'NOVO', -- NOVO, EM_ANALISE, ENTREVISTA, APROVADO, REJEITADO
    DATA_APLICACAO TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_app_candidato_vaga (ID_CANDIDATO, ID_VAGA),
    CONSTRAINT fk_app_candidato FOREIGN KEY (ID_CANDIDATO) 
        REFERENCES CANDIDATO (ID_CANDIDATO) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_app_vaga FOREIGN KEY (ID_VAGA) 
        REFERENCES VAGAS (ID_VAGA) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ----------------------------------------------------------------------------
-- 8. TABELA DE TERMOS BLOQUEADOS (CAMADA 0 - SANITIZAÇÃO DE LIXO/SPAM)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS TERMOS_BLOQUEADOS (
    ID_TERMO INT AUTO_INCREMENT PRIMARY KEY,
    ID_EMPRESA INT NOT NULL,
    TERMO_BLOQUEADO VARCHAR(100) NOT NULL,
    CONSTRAINT fk_termos_empresa FOREIGN KEY (ID_EMPRESA) 
        REFERENCES EMPRESA (ID_EMPRESA) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ----------------------------------------------------------------------------
-- 9. TABELA DE AUDIT_LOGS (TRILHA DE AUDITORIA & SEGURANÇA B2B)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS AUDIT_LOGS (
    ID_LOG INT AUTO_INCREMENT PRIMARY KEY,
    ID_EMPRESA INT NOT NULL,
    ID_GESTOR INT,
    ACAO VARCHAR(255) NOT NULL,
    DETALHES TEXT,
    IP_ORIGEM VARCHAR(45),
    DATA_REGISTRO TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_log_empresa FOREIGN KEY (ID_EMPRESA) 
        REFERENCES EMPRESA (ID_EMPRESA) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_log_gestor FOREIGN KEY (ID_GESTOR) 
        REFERENCES GESTORES (ID_GESTOR) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ----------------------------------------------------------------------------
-- 10. DADOS INICIAIS DE DEMONSTRAÇÃO (SEED)
-- ----------------------------------------------------------------------------
INSERT INTO EMPRESA (ID_EMPRESA, NOME, CNPJ) 
VALUES (1, 'CakaLabs Enterprise', '12.345.678/0001-90')
ON DUPLICATE KEY UPDATE NOME = VALUES(NOME);

INSERT INTO GESTORES (ID_GESTOR, ID_EMPRESA, NOME, EMAIL, SENHA, CARGO)
VALUES (1, 1, 'Renata Silva', 'renata@cakalabs.com', 'scrypt:32768:8:1$x1jQ49i0XvgUPDxj$8d99db20e075e414dd948128d11015c07a5ada587fb264fcedb880170a26cdf80028bf3f1619042495ccdf56ab7bbdd83d54552da645b7d709c988ec8bb5bec3', 'Sr. Talent Acquisition')
ON DUPLICATE KEY UPDATE NOME = VALUES(NOME);

INSERT INTO HABILIDADES (NOME) VALUES 
('python'), ('fastapi'), ('django'), ('mysql'), ('postgresql'), 
('docker'), ('react'), ('typescript'), ('aws'), ('node.js')
ON DUPLICATE KEY UPDATE NOME = VALUES(NOME);

INSERT INTO VAGAS (ID_VAGA, ID_EMPRESA, ID_GESTOR, TITULO, DEPARTAMENTO, LOCALIZACAO, STATUS)
VALUES 
(1, 1, 1, 'Sr. Full Stack Developer', 'Engenharia de Software', 'Remoto', 'ATIVA'),
(2, 1, 1, 'Sr. Product Manager', 'Produto & Estratégia', 'Híbrido', 'ATIVA'),
(3, 1, 1, 'Marketing Director', 'Growth & Vendas', 'Presencial', 'ATIVA')
ON DUPLICATE KEY UPDATE TITULO = VALUES(TITULO);

INSERT INTO VAGA_HABILIDADE (ID_VAGA, ID_HABILIDADE, PESO) VALUES
(1, 1, 5), (1, 2, 4), (1, 6, 4), (1, 7, 3), (1, 4, 3)
ON DUPLICATE KEY UPDATE PESO = VALUES(PESO);
