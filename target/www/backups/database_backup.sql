-- Database backup - 2024-01-15
-- WARNING: Contains sensitive data!

USE vulnapp;

INSERT INTO users VALUES
(1, 'admin', 'SuperSecretPassword2024!', 'admin@company.internal'),
(2, 'dbadmin', 'D@tabase_Admin_2024', 'dba@company.internal');

-- Production credentials:
-- Host: prod-db-01.internal
-- User: app_user
-- Pass: Pr0d_P@ssw0rd_2024!