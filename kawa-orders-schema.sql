-- ============================================================
-- Upepo Labs — Lab 10: The Disaster Recovery Wake-Up Call
-- Kawa Coffee Online Ordering System — RDS Schema + Seed Data
--
-- WHY THIS IS RELATIONAL DATA (and why RDS, not DynamoDB):
-- In Lab 2, Kawa Coffee's inventory was simple: independent items,
-- no relationships between them. DynamoDB was the right call.
--
-- This is different. An order BELONGS TO a customer. An order
-- CONTAINS MULTIPLE order_items. Each order_item REFERENCES a
-- specific product. Answering a real business question like
-- "what did customer Amina Yusuf order last month, and what did
-- it cost?" requires JOINing three tables together — exactly
-- what relational databases are built for, and exactly what
-- NoSQL databases make awkward.
-- ============================================================

-- Run these statements in order after connecting to your RDS
-- instance (see Block 3 of the lab for the connection method).

CREATE TABLE customers (
    customer_id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL,
    location VARCHAR(50),
    joined_date DATE
);

CREATE TABLE products (
    product_id INT AUTO_INCREMENT PRIMARY KEY,
    product_name VARCHAR(100) NOT NULL,
    category VARCHAR(50),
    price_kes DECIMAL(10,2) NOT NULL
);

CREATE TABLE orders (
    order_id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NOT NULL,
    order_date DATETIME NOT NULL,
    location VARCHAR(50),
    status VARCHAR(20) DEFAULT 'Completed',
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

CREATE TABLE order_items (
    order_item_id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    product_id INT NOT NULL,
    quantity INT NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(order_id),
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

-- ── Seed Data ──────────────────────────────────────────────

INSERT INTO customers (full_name, email, location, joined_date) VALUES
('Amina Yusuf', 'amina.yusuf@example.com', 'Nairobi CBD', '2025-11-02'),
('Brian Kiprop', 'brian.kiprop@example.com', 'Westlands', '2025-12-15'),
('Cynthia Wambui', 'cynthia.wambui@example.com', 'Kilimani', '2026-01-08'),
('Dennis Otieno', 'dennis.otieno@example.com', 'Nairobi CBD', '2026-02-20'),
('Esther Nakato', 'esther.nakato@example.com', 'Karen', '2026-03-11');

INSERT INTO products (product_name, category, price_kes) VALUES
('Arabica Filter Coffee', 'Beans', 850.00),
('Cold Brew Concentrate', 'Ready-to-drink', 650.00),
('Kawa House Blend 250g', 'Beans', 1200.00),
('Oat Milk Latte Kit', 'Kit', 950.00),
('Espresso Capsules (10pk)', 'Capsules', 700.00);

INSERT INTO orders (customer_id, order_date, location, status) VALUES
(1, '2026-06-01 08:15:00', 'Nairobi CBD', 'Completed'),
(2, '2026-06-03 14:22:00', 'Westlands', 'Completed'),
(1, '2026-06-10 09:05:00', 'Nairobi CBD', 'Completed'),
(3, '2026-06-12 16:40:00', 'Kilimani', 'Completed'),
(4, '2026-06-15 07:50:00', 'Nairobi CBD', 'Completed'),
(5, '2026-06-18 11:30:00', 'Karen', 'Completed'),
(2, '2026-06-20 13:10:00', 'Westlands', 'Completed');

INSERT INTO order_items (order_id, product_id, quantity) VALUES
(1, 1, 2),
(1, 4, 1),
(2, 3, 1),
(3, 2, 3),
(4, 1, 1),
(4, 5, 2),
(5, 3, 1),
(5, 4, 1),
(6, 2, 2),
(7, 1, 1),
(7, 3, 2);

-- ── For the Game Day Drill (Block 7 of Lab 10) ─────────────
-- This is the destructive statement you will deliberately run during
-- the bad-data disaster simulation. Do NOT run it now — it's here for
-- reference only. Running it early will just mean you re-run the
-- INSERT statements above to restore your seed data manually.
--
-- DELETE FROM orders WHERE order_id = 3;
--
-- Expect that FIRST attempt to FAIL with:
--   ERROR 1451 (23000): Cannot delete or update a parent row:
--   a foreign key constraint fails (... order_items ...)
-- Order 3 still has a line in order_items, and the foreign key
-- refuses to leave that line pointing at nothing. That is the
-- database protecting you. The careless "fix" a tired person makes
-- at 2am is to delete the child rows too:
--
-- DELETE FROM order_items WHERE order_id = 3;
-- DELETE FROM orders WHERE order_id = 3;
--
-- After running it for real during the drill, you will use RDS
-- point-in-time recovery to restore to a timestamp from just before
-- you ran it — NOT re-run this schema file. The whole point of the
-- drill is testing the recovery mechanism, not re-seeding by hand.

-- ── The Query That Proves Why RDS Was the Right Call ───────
-- This single query answers "what has Amina Yusuf ordered and
-- what has she spent?" — joining all four tables together.
-- Try recreating this in DynamoDB and notice how much harder
-- it is without relational joins.

-- SELECT
--     c.full_name,
--     o.order_date,
--     p.product_name,
--     oi.quantity,
--     p.price_kes,
--     (oi.quantity * p.price_kes) AS line_total
-- FROM customers c
-- JOIN orders o ON c.customer_id = o.customer_id
-- JOIN order_items oi ON o.order_id = oi.order_id
-- JOIN products p ON oi.product_id = p.product_id
-- WHERE c.full_name = 'Amina Yusuf'
-- ORDER BY o.order_date;
