CREATE DATABASE IF NOT EXISTS vulnapp;
USE vulnapp;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL,
    password VARCHAR(50) NOT NULL,
    email VARCHAR(100) NOT NULL
);

INSERT INTO users (username, password, email) VALUES
('admin', 'admin123', 'admin@vulnapp.local'),
('john', 'password', 'john@example.com'),
('alice', 'qwerty123', 'alice@test.com'),
('bob', 'letmein', 'bob@company.com');

CREATE TABLE IF NOT EXISTS comments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);