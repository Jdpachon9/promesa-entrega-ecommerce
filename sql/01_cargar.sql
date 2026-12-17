-- Carga los CSV de Olist. Los códigos postales llegan unas veces como número y otras
-- como texto con ceros a la izquierda; todos quedan como texto de cinco dígitos.

CREATE OR REPLACE TABLE pedidos_crudos AS
SELECT * FROM read_csv('{crudos}/olist_orders_dataset.csv', header = true);

CREATE OR REPLACE TABLE items_crudos AS
SELECT * FROM read_csv('{crudos}/olist_order_items_dataset.csv', header = true);

CREATE OR REPLACE TABLE clientes AS
SELECT customer_id AS cliente,
       lpad(CAST(customer_zip_code_prefix AS VARCHAR), 5, '0') AS cep,
       customer_city AS ciudad,
       customer_state AS estado
FROM read_csv('{crudos}/olist_customers_dataset.csv', header = true);

CREATE OR REPLACE TABLE vendedores AS
SELECT seller_id AS vendedor,
       lpad(CAST(seller_zip_code_prefix AS VARCHAR), 5, '0') AS cep,
       seller_city AS ciudad,
       seller_state AS estado
FROM read_csv('{crudos}/olist_sellers_dataset.csv', header = true);

CREATE OR REPLACE TABLE productos AS
SELECT product_id AS producto,
       product_category_name AS categoria,
       product_weight_g AS peso_g,
       product_length_cm * product_height_cm * product_width_cm AS volumen_cm3
FROM read_csv('{crudos}/olist_products_dataset.csv', header = true);

CREATE OR REPLACE TABLE geo_crudo AS
SELECT lpad(CAST(geolocation_zip_code_prefix AS VARCHAR), 5, '0') AS cep,
       geolocation_lat AS lat,
       geolocation_lng AS lng
FROM read_csv('{crudos}/olist_geolocation_dataset.csv', header = true);

CREATE OR REPLACE TABLE resenas AS
SELECT order_id AS pedido, review_score AS calificacion
FROM read_csv('{crudos}/olist_order_reviews_dataset.csv', header = true);
