CREATE TABLE IF NOT EXISTS games (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    player        VARCHAR(20) NOT NULL DEFAULT 'Player',
    score         INT NOT NULL,
    lines_cleared INT NOT NULL,
    level         INT NOT NULL,
    played_at     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) DEFAULT CHARSET = utf8mb4;

CREATE TABLE IF NOT EXISTS players (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    name          VARCHAR(20) NOT NULL UNIQUE,
    password_hash VARCHAR(100) NOT NULL,
    created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) DEFAULT CHARSET = utf8mb4;
