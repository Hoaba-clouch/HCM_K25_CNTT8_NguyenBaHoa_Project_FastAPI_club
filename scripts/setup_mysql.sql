CREATE DATABASE IF NOT EXISTS club_management
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'club_user'@'localhost'
    IDENTIFIED BY 'club_password';

GRANT ALL PRIVILEGES ON club_management.* TO 'club_user'@'localhost';
FLUSH PRIVILEGES;

