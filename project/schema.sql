-- =============================================================================
-- 1TERA - Tigbauan Emergency Response Application
-- Database Schema
-- =============================================================================
-- Database: 1tera_system
-- Charset: utf8mb4
-- Collation: utf8mb4_unicode_ci
-- =============================================================================

-- Create database if not exists
CREATE DATABASE IF NOT EXISTS `1tera_system` 
CHARACTER SET utf8mb4 
COLLATE utf8mb4_unicode_ci;

USE `1tera_system`;

-- =============================================================================
-- USER TABLES
-- =============================================================================

-- Users table - Regular application users
CREATE TABLE IF NOT EXISTS `users` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `fname` VARCHAR(100) NOT NULL,
    `lname` VARCHAR(100) NOT NULL,
    `email` VARCHAR(255) NOT NULL UNIQUE,
    `password` VARCHAR(255) NOT NULL,
    `phone_num` VARCHAR(20),
    `birthday` DATE,
    `profile_image` VARCHAR(255),
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX `idx_users_email` (`email`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Trusted devices for OTP bypass
CREATE TABLE IF NOT EXISTS `trusted_devices` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT NOT NULL,
    `device_fingerprint` VARCHAR(64) NOT NULL,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (`user_id`) REFERENCES `users`(`id`) ON DELETE CASCADE,
    INDEX `idx_trusted_user_device` (`user_id`, `device_fingerprint`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;



-- =============================================================================
-- ADMIN TABLES
-- =============================================================================

-- Admin roles definition
CREATE TABLE IF NOT EXISTS `admin_roles` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `role_name` VARCHAR(50) NOT NULL UNIQUE,
    `description` TEXT,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Insert default roles
INSERT INTO `admin_roles` (`id`, `role_name`, `description`) VALUES
    (1, 'super_admin', 'Complete system access with full administrative privileges'),
    (2, 'radio_operator', 'Emergency response coordination and dispatch management'),
    (3, 'mdrrmo', 'Municipal Disaster Risk Reduction and Management Office'),
    (4, 'mayor', 'View-only access for monitoring emergency situations'),
    (5, 'engineer', 'Technical support and system maintenance access'),
    (6, 'brgy_admin', 'Barangay-level administration access'),
    (7, 'mswdo', 'Social welfare and development office access')
ON DUPLICATE KEY UPDATE `description` = VALUES(`description`);

-- Admin users table
CREATE TABLE IF NOT EXISTS `admin_users` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `username` VARCHAR(50) NOT NULL UNIQUE,
    `email` VARCHAR(255) NOT NULL UNIQUE,
    `password` VARCHAR(255) NOT NULL,
    `full_name` VARCHAR(200) NOT NULL,
    `phone_number` VARCHAR(20),
    `role_id` INT NOT NULL,
    `is_active` BOOLEAN DEFAULT TRUE,
    `last_login` DATETIME,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (`role_id`) REFERENCES `admin_roles`(`id`),
    INDEX `idx_admin_username` (`username`),
    INDEX `idx_admin_email` (`email`),
    INDEX `idx_admin_active` (`is_active`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =============================================================================
-- EMERGENCY REPORTS
-- =============================================================================

-- Emergency reports table
CREATE TABLE IF NOT EXISTS `emergency_reports` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT,
    `emergency_type` ENUM('fire', 'medical', 'natural', 'accident', 'other') NOT NULL,
    `description` TEXT,
    `location` VARCHAR(500),
    `latitude` DECIMAL(10, 8),
    `longitude` DECIMAL(11, 8),
    `status` ENUM('pending', 'in_progress', 'resolved') DEFAULT 'pending',
    `response_type` VARCHAR(50),
    `estimated_arrival` VARCHAR(100),
    `e_img` VARCHAR(255),
    `admin_notes` TEXT,
    `dispatched_at` DATETIME,
    `resolved_at` DATETIME,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (`user_id`) REFERENCES `users`(`id`) ON DELETE SET NULL,
    INDEX `idx_reports_user` (`user_id`),
    INDEX `idx_reports_status` (`status`),
    INDEX `idx_reports_type` (`emergency_type`),
    INDEX `idx_reports_created` (`created_at`),
    INDEX `idx_reports_location` (`latitude`, `longitude`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =============================================================================
-- NOTIFICATIONS
-- =============================================================================

-- Admin alerts (system-wide broadcasts)
CREATE TABLE IF NOT EXISTS `admin_alerts` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `message` TEXT NOT NULL,
    `alert_type` ENUM('info', 'warning', 'danger') DEFAULT 'info',
    `created_by` INT,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (`created_by`) REFERENCES `admin_users`(`id`) ON DELETE SET NULL,
    INDEX `idx_alerts_created` (`created_at`),
    INDEX `idx_alerts_type` (`alert_type`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- User alert views (tracks which users have seen alerts)
CREATE TABLE IF NOT EXISTS `user_alert_views` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT NOT NULL,
    `alert_id` INT NOT NULL,
    `viewed_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (`user_id`) REFERENCES `users`(`id`) ON DELETE CASCADE,
    FOREIGN KEY (`alert_id`) REFERENCES `admin_alerts`(`id`) ON DELETE CASCADE,
    UNIQUE KEY `unique_user_alert` (`user_id`, `alert_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- User notifications (individual notifications)
CREATE TABLE IF NOT EXISTS `user_notifications` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT NOT NULL,
    `report_id` INT,
    `notification_type` ENUM('status_update', 'dispatch', 'resolution', 'general') DEFAULT 'general',
    `title` VARCHAR(255) NOT NULL,
    `message` TEXT NOT NULL,
    `is_read` BOOLEAN DEFAULT FALSE,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (`user_id`) REFERENCES `users`(`id`) ON DELETE CASCADE,
    FOREIGN KEY (`report_id`) REFERENCES `emergency_reports`(`id`) ON DELETE SET NULL,
    INDEX `idx_notif_user` (`user_id`),
    INDEX `idx_notif_read` (`is_read`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Admin notifications
CREATE TABLE IF NOT EXISTS `admin_notifications` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `admin_id` INT,
    `title` VARCHAR(255) NOT NULL,
    `message` TEXT NOT NULL,
    `type` ENUM('info', 'warning', 'danger', 'success') DEFAULT 'info',
    `is_read` BOOLEAN DEFAULT FALSE,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (`admin_id`) REFERENCES `admin_users`(`id`) ON DELETE CASCADE,
    INDEX `idx_admin_notif` (`admin_id`),
    INDEX `idx_admin_notif_read` (`is_read`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Push notifications queue
CREATE TABLE IF NOT EXISTS `push_notifications` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT NOT NULL,
    `report_id` INT,
    `title` VARCHAR(255) NOT NULL,
    `body` TEXT NOT NULL,
    `notification_type` VARCHAR(50),
    `is_sent` BOOLEAN DEFAULT FALSE,
    `sent_at` DATETIME,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (`user_id`) REFERENCES `users`(`id`) ON DELETE CASCADE,
    FOREIGN KEY (`report_id`) REFERENCES `emergency_reports`(`id`) ON DELETE SET NULL,
    INDEX `idx_push_user` (`user_id`),
    INDEX `idx_push_sent` (`is_sent`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =============================================================================
-- HOTLINES
-- =============================================================================

-- Emergency hotlines directory
CREATE TABLE IF NOT EXISTS `hotlines` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `name` VARCHAR(200) NOT NULL,
    `phone_number` VARCHAR(50) NOT NULL,
    `category` ENUM('police', 'fire', 'medical', 'rescue', 'coast_guard', 'disaster') NOT NULL,
    `description` TEXT,
    `is_active` BOOLEAN DEFAULT TRUE,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX `idx_hotlines_category` (`category`),
    INDEX `idx_hotlines_active` (`is_active`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Insert default emergency hotlines
INSERT INTO `hotlines` (`name`, `phone_number`, `category`, `description`) VALUES
    ('PNP Emergency Hotline', '117', 'police', 'Philippine National Police Emergency Hotline'),
    ('Bureau of Fire Protection', '(033) 336-8301', 'fire', 'BFP Tigbauan Fire Station'),
    ('Red Cross Emergency', '143', 'medical', 'Philippine Red Cross Emergency Hotline'),
    ('NDRRMC Hotline', '911', 'disaster', 'National Disaster Risk Reduction and Management Council'),
    ('Coast Guard Hotline', '(02) 8527-3877', 'coast_guard', 'Philippine Coast Guard Hotline'),
    ('Rescue 911', '911', 'rescue', 'National Emergency Hotline')
ON DUPLICATE KEY UPDATE `description` = VALUES(`description`);

-- =============================================================================
-- FEEDBACK
-- =============================================================================

-- User feedback table
CREATE TABLE IF NOT EXISTS `feedback` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT NOT NULL,
    `rating` INT NOT NULL CHECK (`rating` >= 1 AND `rating` <= 5),
    `feedback_type` ENUM('bug', 'suggestion', 'complaint', 'compliment', 'other') NOT NULL,
    `message` TEXT NOT NULL,
    `is_reviewed` BOOLEAN DEFAULT FALSE,
    `admin_response` TEXT,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (`user_id`) REFERENCES `users`(`id`) ON DELETE CASCADE,
    INDEX `idx_feedback_user` (`user_id`),
    INDEX `idx_feedback_rating` (`rating`),
    INDEX `idx_feedback_type` (`feedback_type`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =============================================================================
-- PASSWORD RESET
-- =============================================================================

-- Password reset tokens
CREATE TABLE IF NOT EXISTS `password_reset_tokens` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT NOT NULL,
    `token` VARCHAR(255) NOT NULL,
    `otp` VARCHAR(6),
    `expiry` DATETIME NOT NULL,
    `is_used` BOOLEAN DEFAULT FALSE,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (`user_id`) REFERENCES `users`(`id`) ON DELETE CASCADE,
    INDEX `idx_reset_token` (`token`),
    INDEX `idx_reset_user` (`user_id`),
    INDEX `idx_reset_expiry` (`expiry`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- =============================================================================
-- VIEWS (Optional - for easier data access)
-- =============================================================================

-- View for emergency reports with user info
CREATE OR REPLACE VIEW `v_emergency_reports_full` AS
SELECT 
    er.*,
    u.fname,
    u.lname,
    u.email AS user_email,
    u.phone_num AS user_phone,
    CONCAT(u.fname, ' ', u.lname) AS reporter_name
FROM emergency_reports er
LEFT JOIN users u ON er.user_id = u.id;

-- View for admin users with role info
CREATE OR REPLACE VIEW `v_admin_users_full` AS
SELECT 
    au.*,
    ar.role_name,
    ar.description AS role_description
FROM admin_users au
JOIN admin_roles ar ON au.role_id = ar.id;