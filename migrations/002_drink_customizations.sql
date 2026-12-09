ALTER TABLE order_items
  ADD COLUMN size VARCHAR(20) NULL,
  ADD COLUMN temperature VARCHAR(10) NULL,
  ADD COLUMN sugar_level VARCHAR(10) NULL;

-- Add six new menu items only when the name does not already exist.
INSERT INTO drinks (name, description, price, image_url, is_available)
SELECT 'Matcha Latte', 'Smooth matcha with creamy milk.', 4.25, NULL, 1
WHERE NOT EXISTS (SELECT 1 FROM drinks WHERE name='Matcha Latte');

INSERT INTO drinks (name, description, price, image_url, is_available)
SELECT 'Strawberry Milk', 'Sweet strawberry milk served cold.', 3.75, NULL, 1
WHERE NOT EXISTS (SELECT 1 FROM drinks WHERE name='Strawberry Milk');

INSERT INTO drinks (name, description, price, image_url, is_available)
SELECT 'Thai Milk Tea', 'Thai-style tea with creamy milk.', 3.75, NULL, 1
WHERE NOT EXISTS (SELECT 1 FROM drinks WHERE name='Thai Milk Tea');

INSERT INTO drinks (name, description, price, image_url, is_available)
SELECT 'Chocolate Milkshake', 'A rich, chocolatey chilled milkshake.', 4.75, NULL, 1
WHERE NOT EXISTS (SELECT 1 FROM drinks WHERE name='Chocolate Milkshake');

INSERT INTO drinks (name, description, price, image_url, is_available)
SELECT 'Caramel Milk', 'Creamy milk with caramel flavor.', 4.00, NULL, 1
WHERE NOT EXISTS (SELECT 1 FROM drinks WHERE name='Caramel Milk');

INSERT INTO drinks (name, description, price, image_url, is_available)
SELECT 'Lemon Iced Tea', 'Refreshing iced tea with lemon.', 3.25, NULL, 1
WHERE NOT EXISTS (SELECT 1 FROM drinks WHERE name='Lemon Iced Tea');

-- Dedicated serving-stock ingredients for the new drinks.
INSERT INTO ingredients (name, unit, stock_quantity, minimum_stock)
SELECT 'Matcha Powder', 'servings', 100, 10
WHERE NOT EXISTS (SELECT 1 FROM ingredients WHERE name='Matcha Powder');
INSERT INTO ingredients (name, unit, stock_quantity, minimum_stock)
SELECT 'Strawberry Milk Base', 'servings', 100, 10
WHERE NOT EXISTS (SELECT 1 FROM ingredients WHERE name='Strawberry Milk Base');
INSERT INTO ingredients (name, unit, stock_quantity, minimum_stock)
SELECT 'Thai Tea Mix', 'servings', 100, 10
WHERE NOT EXISTS (SELECT 1 FROM ingredients WHERE name='Thai Tea Mix');
INSERT INTO ingredients (name, unit, stock_quantity, minimum_stock)
SELECT 'Chocolate Milkshake Base', 'servings', 100, 10
WHERE NOT EXISTS (SELECT 1 FROM ingredients WHERE name='Chocolate Milkshake Base');
INSERT INTO ingredients (name, unit, stock_quantity, minimum_stock)
SELECT 'Caramel Milk Base', 'servings', 100, 10
WHERE NOT EXISTS (SELECT 1 FROM ingredients WHERE name='Caramel Milk Base');
INSERT INTO ingredients (name, unit, stock_quantity, minimum_stock)
SELECT 'Lemon Tea Base', 'servings', 100, 10
WHERE NOT EXISTS (SELECT 1 FROM ingredients WHERE name='Lemon Tea Base');

-- Attach a one-serving recipe to each new drink; preserve existing recipes.
INSERT INTO drink_ingredients (drink_id, ingredient_id, quantity_required)
SELECT d.id, i.id, 1
FROM drinks d JOIN ingredients i ON i.name='Matcha Powder'
WHERE d.name='Matcha Latte'
AND NOT EXISTS (SELECT 1 FROM drink_ingredients di WHERE di.drink_id=d.id AND di.ingredient_id=i.id);

INSERT INTO drink_ingredients (drink_id, ingredient_id, quantity_required)
SELECT d.id, i.id, 1
FROM drinks d JOIN ingredients i ON i.name='Strawberry Milk Base'
WHERE d.name='Strawberry Milk'
AND NOT EXISTS (SELECT 1 FROM drink_ingredients di WHERE di.drink_id=d.id AND di.ingredient_id=i.id);

INSERT INTO drink_ingredients (drink_id, ingredient_id, quantity_required)
SELECT d.id, i.id, 1
FROM drinks d JOIN ingredients i ON i.name='Thai Tea Mix'
WHERE d.name='Thai Milk Tea'
AND NOT EXISTS (SELECT 1 FROM drink_ingredients di WHERE di.drink_id=d.id AND di.ingredient_id=i.id);

INSERT INTO drink_ingredients (drink_id, ingredient_id, quantity_required)
SELECT d.id, i.id, 1
FROM drinks d JOIN ingredients i ON i.name='Chocolate Milkshake Base'
WHERE d.name='Chocolate Milkshake'
AND NOT EXISTS (SELECT 1 FROM drink_ingredients di WHERE di.drink_id=d.id AND di.ingredient_id=i.id);

INSERT INTO drink_ingredients (drink_id, ingredient_id, quantity_required)
SELECT d.id, i.id, 1
FROM drinks d JOIN ingredients i ON i.name='Caramel Milk Base'
WHERE d.name='Caramel Milk'
AND NOT EXISTS (SELECT 1 FROM drink_ingredients di WHERE di.drink_id=d.id AND di.ingredient_id=i.id);

INSERT INTO drink_ingredients (drink_id, ingredient_id, quantity_required)
SELECT d.id, i.id, 1
FROM drinks d JOIN ingredients i ON i.name='Lemon Tea Base'
WHERE d.name='Lemon Iced Tea'
AND NOT EXISTS (SELECT 1 FROM drink_ingredients di WHERE di.drink_id=d.id AND di.ingredient_id=i.id);
