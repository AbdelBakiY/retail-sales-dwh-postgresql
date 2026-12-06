-- 05_optimizations.sql
-- Optimisations simples et conformes au projet RetailChain

-- =========================================================
-- 1) Index sur les tables de faits (FK pour les jointures)
-- =========================================================
CREATE INDEX IF NOT EXISTS ix_fact_sales_date_key
    ON dwh.fact_sales(date_key);

CREATE INDEX IF NOT EXISTS ix_fact_sales_customer_key
    ON dwh.fact_sales(customer_key);

CREATE INDEX IF NOT EXISTS ix_fact_sales_store_key
    ON dwh.fact_sales(store_key);

CREATE INDEX IF NOT EXISTS ix_fact_sales_product_key
    ON dwh.fact_sales(product_key);

-- =========================================================
-- 2) Index sur colonnes souvent filtrées côté dimensions
--    (pays, ville, catégorie...)
-- =========================================================
CREATE INDEX IF NOT EXISTS ix_dim_customer_country
    ON dwh.dim_customer(country);

CREATE INDEX IF NOT EXISTS ix_dim_store_country_city
    ON dwh.dim_store(country, city);

CREATE INDEX IF NOT EXISTS ix_dim_product_category_subcategory
    ON dwh.dim_product(category, subcategory);

-- =========================================================
-- 3) Mise à jour des stats pour aider l’optimiseur PostgreSQL
-- =========================================================
ANALYZE dwh.dim_customer;
ANALYZE dwh.dim_store;
ANALYZE dwh.dim_product;
ANALYZE dwh.fact_sales;
