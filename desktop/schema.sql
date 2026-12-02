CREATE DATABASE IF NOT EXISTS locadora_discos
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE locadora_discos;

CREATE TABLE IF NOT EXISTS usuarios (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    usuario VARCHAR(80) NOT NULL UNIQUE,
    senha_hash VARCHAR(255) NOT NULL,
    criado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS clientes (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    nome VARCHAR(150) NOT NULL,
    email VARCHAR(190) NOT NULL UNIQUE,
    senha_hash VARCHAR(255) NULL,
    data_cadastro DATE NOT NULL,
    bloqueado_ate DATE NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS discos (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    titulo VARCHAR(180) NOT NULL,
    artista VARCHAR(150) NOT NULL,
    genero VARCHAR(80) NOT NULL,
    ano_lancamento SMALLINT UNSIGNED NOT NULL,
    codigo_catalogo VARCHAR(60) NOT NULL UNIQUE,
    valor_diaria DECIMAL(10, 2) NOT NULL,
    capa_url VARCHAR(255) NULL,
    CONSTRAINT chk_disco_diaria CHECK (valor_diaria > 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS locacoes (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    disco_id BIGINT NOT NULL,
    cliente_id BIGINT NOT NULL,
    data_locacao DATE NOT NULL,
    data_devolucao_prevista DATE NOT NULL,
    data_devolucao_efetiva DATE NULL,
    valor_locacao DECIMAL(10, 2) NOT NULL,
    valor_multa DECIMAL(10, 2) NOT NULL DEFAULT 0,
    status ENUM('EM_ANDAMENTO', 'ATRASADO', 'DEVOLVIDO') NOT NULL,
    CONSTRAINT fk_locacao_disco FOREIGN KEY (disco_id)
        REFERENCES discos(id) ON DELETE RESTRICT,
    CONSTRAINT fk_locacao_cliente FOREIGN KEY (cliente_id)
        REFERENCES clientes(id) ON DELETE RESTRICT,
    INDEX idx_locacao_periodo (data_locacao),
    INDEX idx_locacao_status_disco (disco_id, status),
    INDEX idx_locacao_cliente_status (cliente_id, status)
) ENGINE=InnoDB;
