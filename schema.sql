-- StockSim MySQL schema (run inside your DB)

-- Ensure the target database exists and is selected
-- CREATE DATABASE IF NOT EXISTS stocksim CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
-- USE stocksim;

CREATE TABLE IF NOT EXISTS users (
	id INT AUTO_INCREMENT PRIMARY KEY,
	email VARCHAR(255) NOT NULL UNIQUE,
	username VARCHAR(100) NOT NULL,
	password_hash VARCHAR(255) NOT NULL,
	balance DECIMAL(18,2) NOT NULL DEFAULT 0.00,
	created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS transactions (
	id BIGINT AUTO_INCREMENT PRIMARY KEY,
	user_id INT NOT NULL,
	symbol VARCHAR(16) NOT NULL,
	shares INT NOT NULL,
	price DECIMAL(18,2) NOT NULL,
	trade_type ENUM('BUY','SELL') NOT NULL,
	created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
	CONSTRAINT fk_transactions_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
	INDEX idx_user_symbol (user_id, symbol),
	INDEX idx_user_created_at (user_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
