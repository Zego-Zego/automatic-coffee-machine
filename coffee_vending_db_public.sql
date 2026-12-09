CREATE DATABASE IF NOT EXISTS `coffee_vending_db`
  CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
USE `coffee_vending_db`;

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
SET time_zone = "+00:00";

CREATE TABLE `admins` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `username` varchar(80) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `is_active` tinyint(1) NOT NULL DEFAULT 1,
  `created_at` timestamp NULL DEFAULT current_timestamp(),
  `last_login_at` timestamp NULL DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_admins_username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

CREATE TABLE `drinks` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `description` varchar(255) DEFAULT NULL,
  `price` decimal(10,2) NOT NULL,
  `image_url` varchar(255) DEFAULT NULL,
  `is_available` tinyint(1) DEFAULT 1,
  `created_at` timestamp NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

INSERT INTO `drinks` (`id`, `name`, `description`, `price`, `image_url`, `is_available`, `created_at`) VALUES
(1, 'Espresso', 'Rich and concentrated coffee', 2.00, NULL, 1, '2026-12-09 03:42:49'),
(2, 'Americano', 'Espresso with hot water', 2.50, NULL, 1, '2026-12-09 03:42:49'),
(3, 'Cappuccino', 'Espresso with steamed milk foam', 3.00, NULL, 1, '2026-12-09 03:42:49'),
(4, 'Latte', 'Smooth espresso with steamed milk', 3.50, NULL, 1, '2026-12-09 03:42:49'),
(5, 'Mocha', 'Chocolate coffee with milk', 4.00, NULL, 1, '2026-12-09 03:42:49'),
(6, 'Hot Chocolate', 'Creamy chocolate drink', 3.00, NULL, 1, '2026-12-09 03:42:49'),
(7, 'Matcha Latte', 'Smooth matcha with creamy milk.', 4.25, NULL, 1, '2026-12-09 07:19:51'),
(8, 'Strawberry Milk', 'Sweet strawberry milk served cold.', 3.75, NULL, 1, '2026-12-09 07:19:51'),
(9, 'Thai Milk Tea', 'Thai-style tea with creamy milk.', 3.75, NULL, 1, '2026-12-09 07:19:51'),
(10, 'Chocolate Milkshake', 'A rich, chocolatey chilled milkshake.', 4.75, NULL, 1, '2026-12-09 07:19:51'),
(11, 'Caramel Milk', 'Creamy milk with caramel flavor.', 4.00, NULL, 1, '2026-12-09 07:19:51'),
(12, 'Lemon Iced Tea', 'Refreshing iced tea with lemon.', 3.25, NULL, 1, '2026-12-09 07:19:51');

CREATE TABLE `ingredients` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `unit` varchar(20) NOT NULL,
  `stock_quantity` decimal(10,2) NOT NULL DEFAULT 0.00,
  `minimum_stock` decimal(10,2) NOT NULL DEFAULT 0.00,
  `updated_at` timestamp NULL DEFAULT current_timestamp() ON UPDATE current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

INSERT INTO `ingredients` (`id`, `name`, `unit`, `stock_quantity`, `minimum_stock`, `updated_at`) VALUES
(1, 'Coffee Beans', 'g', 2000.00, 200.00, '2026-12-09 03:42:49'),
(2, 'Milk', 'ml', 5000.00, 500.00, '2026-12-09 03:42:49'),
(3, 'Chocolate Syrup', 'ml', 1000.00, 100.00, '2026-12-09 03:42:49'),
(4, 'Water', 'ml', 10000.00, 1000.00, '2026-12-09 03:42:49'),
(5, 'Sugar', 'g', 1000.00, 100.00, '2026-12-09 03:42:49'),
(6, 'Matcha Powder', 'servings', 100.00, 10.00, '2026-12-09 07:19:51'),
(7, 'Strawberry Milk Base', 'servings', 100.00, 10.00, '2026-12-09 07:19:51'),
(8, 'Thai Tea Mix', 'servings', 100.00, 10.00, '2026-12-09 07:19:51'),
(9, 'Chocolate Milkshake Base', 'servings', 100.00, 10.00, '2026-12-09 07:19:51'),
(10, 'Caramel Milk Base', 'servings', 100.00, 10.00, '2026-12-09 07:19:51'),
(11, 'Lemon Tea Base', 'servings', 100.00, 10.00, '2026-12-09 07:19:51');

CREATE TABLE `drink_ingredients` (
  `drink_id` int(11) NOT NULL,
  `ingredient_id` int(11) NOT NULL,
  `quantity_required` decimal(10,2) NOT NULL,
  PRIMARY KEY (`drink_id`,`ingredient_id`),
  KEY `ingredient_id` (`ingredient_id`),
  CONSTRAINT `drink_ingredients_ibfk_1` FOREIGN KEY (`drink_id`) REFERENCES `drinks` (`id`) ON DELETE CASCADE,
  CONSTRAINT `drink_ingredients_ibfk_2` FOREIGN KEY (`ingredient_id`) REFERENCES `ingredients` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

INSERT INTO `drink_ingredients` (`drink_id`, `ingredient_id`, `quantity_required`) VALUES
(1, 1, 18.00),
(2, 1, 18.00),
(2, 4, 150.00),
(3, 1, 18.00),
(3, 2, 120.00),
(4, 1, 18.00),
(4, 2, 200.00),
(5, 1, 18.00),
(5, 2, 150.00),
(5, 3, 25.00),
(6, 2, 200.00),
(6, 3, 30.00),
(7, 6, 1.00),
(8, 7, 1.00),
(9, 8, 1.00),
(10, 9, 1.00),
(11, 10, 1.00),
(12, 11, 1.00);

CREATE TABLE `orders` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `order_number` varchar(50) NOT NULL,
  `total_amount` decimal(10,2) NOT NULL,
  `status` enum('pending','preparing','completed','cancelled') DEFAULT 'pending',
  `created_at` timestamp NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `order_number` (`order_number`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

CREATE TABLE `order_items` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `order_id` int(11) NOT NULL,
  `drink_id` int(11) NOT NULL,
  `quantity` int(11) NOT NULL DEFAULT 1,
  `unit_price` decimal(10,2) NOT NULL,
  `subtotal` decimal(10,2) NOT NULL,
  `size` varchar(20) DEFAULT NULL,
  `temperature` varchar(10) DEFAULT NULL,
  `sugar_level` varchar(10) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `order_id` (`order_id`),
  KEY `drink_id` (`drink_id`),
  CONSTRAINT `order_items_ibfk_1` FOREIGN KEY (`order_id`) REFERENCES `orders` (`id`),
  CONSTRAINT `order_items_ibfk_2` FOREIGN KEY (`drink_id`) REFERENCES `drinks` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

CREATE TABLE `payments` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `order_id` int(11) NOT NULL,
  `payment_method` enum('cash','qr','card') NOT NULL,
  `amount` decimal(10,2) NOT NULL,
  `status` enum('pending','paid','failed','refunded') DEFAULT 'pending',
  `transaction_reference` varchar(100) DEFAULT NULL,
  `paid_at` timestamp NULL DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  KEY `order_id` (`order_id`),
  CONSTRAINT `payments_ibfk_1` FOREIGN KEY (`order_id`) REFERENCES `orders` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

ALTER TABLE `drinks` AUTO_INCREMENT = 13;
ALTER TABLE `ingredients` AUTO_INCREMENT = 12;
