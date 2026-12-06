-- 04_etl_functions.sql
-- Fonctions ETL staging -> dwh (chargement incrémental, idempotent).
-- Exécution complète : SELECT * FROM dwh.run_full_etl();

-- Index sur les clés métier (lookup + anti-doublons)
CREATE INDEX IF NOT EXISTS ix_dim_customer_bk ON dwh.dim_customer(customer_business_key);
CREATE UNIQUE INDEX IF NOT EXISTS ux_dim_store_bk    ON dwh.dim_store(store_business_key);
CREATE UNIQUE INDEX IF NOT EXISTS ux_dim_product_bk  ON dwh.dim_product(product_business_key);
CREATE UNIQUE INDEX IF NOT EXISTS ux_fact_sales_tx   ON dwh.fact_sales(transaction_id);

-- =========================================================
-- 1) Load DIMENSIONS
-- =========================================================
-- -----------------------
-- dwh.load_dim_customer()
-- -----------------------
CREATE OR REPLACE FUNCTION dwh.load_dim_customer()
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_inserted INTEGER := 0;
BEGIN
    WITH src AS (
        SELECT DISTINCT
            c.customer_id       AS customer_business_key,
            c.first_name,
            c.last_name,
            c.country
        FROM staging.customers_raw c
        WHERE c.customer_id IS NOT NULL
    ),
    ins AS (
        INSERT INTO dwh.dim_customer (
            customer_business_key, first_name, last_name, country
        )
        SELECT s.customer_business_key, s.first_name, s.last_name, s.country
        FROM src s
        LEFT JOIN dwh.dim_customer d
               ON d.customer_business_key = s.customer_business_key
        WHERE d.customer_key IS NULL
        RETURNING 1
    )
    SELECT COUNT(*) INTO v_inserted FROM ins;

    RAISE NOTICE '[dim_customer] inserted: %', v_inserted;
    RETURN v_inserted;
END;
$$;

-- --------------------
-- dwh.load_dim_store()
-- --------------------
CREATE OR REPLACE FUNCTION dwh.load_dim_store()
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_inserted INTEGER := 0;
BEGIN
    WITH src AS (
        SELECT DISTINCT
            s.store_id   AS store_business_key,
            s.store_name,
            s.city,
            s.country
        FROM staging.stores_raw s
        WHERE s.store_id IS NOT NULL
    ),
    ins AS (
        INSERT INTO dwh.dim_store (
            store_business_key, store_name, city, country
        )
        SELECT s.store_business_key, s.store_name, s.city, s.country
        FROM src s
        LEFT JOIN dwh.dim_store d
               ON d.store_business_key = s.store_business_key
        WHERE d.store_key IS NULL
        RETURNING 1
    )
    SELECT COUNT(*) INTO v_inserted FROM ins;

    RAISE NOTICE '[dim_store] inserted: %', v_inserted;
    RETURN v_inserted;
END;
$$;

-- ----------------------
-- dwh.load_dim_product()
-- ----------------------
CREATE OR REPLACE FUNCTION dwh.load_dim_product()
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_inserted INTEGER := 0;
BEGIN
    WITH src AS (
        SELECT DISTINCT
            p.product_id AS product_business_key,
            p.product_name,
            p.category,
            p.subcategory
        FROM staging.products_raw p
        WHERE p.product_id IS NOT NULL
    ),
    ins AS (
        INSERT INTO dwh.dim_product (
            product_business_key, product_name, category, subcategory
        )
        SELECT s.product_business_key, s.product_name, s.category, s.subcategory
        FROM src s
        LEFT JOIN dwh.dim_product d
               ON d.product_business_key = s.product_business_key
        WHERE d.product_key IS NULL
        RETURNING 1
    )
    SELECT COUNT(*) INTO v_inserted FROM ins;

    RAISE NOTICE '[dim_product] inserted: %', v_inserted;
    RETURN v_inserted;
END;
$$;

-- =========================================================
-- 2) Load FACT
--    - suppose les dimensions et dim_date déjà chargées
--    - évite les doublons via index unique sur transaction_id
-- =========================================================

-- ----------------------
-- dwh.load_fact_sales()
-- ----------------------
CREATE OR REPLACE FUNCTION dwh.load_fact_sales()
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_inserted INTEGER := 0;
BEGIN
    WITH src AS (
        SELECT
            s.transaction_id,
            s.date,
            s.customer_id,
            s.store_id,
            s.product_id,
            s.quantity,
            s.unit_price
        FROM staging.sales_raw s
        WHERE s.transaction_id IS NOT NULL
          AND s.date IS NOT NULL
          AND s.customer_id IS NOT NULL
          AND s.store_id IS NOT NULL
          AND s.product_id IS NOT NULL
    ),
    mapped AS (
        SELECT
            ddate.date_key,
            dc.customer_key,
            ds.store_key,
            dp.product_key,
            x.transaction_id,
            x.quantity,
            x.unit_price,
            (x.quantity * x.unit_price)::DECIMAL(10,2) AS total_amount
        FROM src x
        JOIN dwh.dim_date    ddate ON ddate.date_key = TO_CHAR(x.date, 'YYYYMMDD')::INTEGER
        JOIN dwh.dim_customer dc   ON dc.customer_business_key = x.customer_id
        JOIN dwh.dim_store    ds   ON ds.store_business_key    = x.store_id
        JOIN dwh.dim_product  dp   ON dp.product_business_key  = x.product_id
    ),
    ins AS (
        INSERT INTO dwh.fact_sales (
            date_key, customer_key, store_key, product_key,
            transaction_id, quantity, unit_price, total_amount
        )
        SELECT
            m.date_key, m.customer_key, m.store_key, m.product_key,
            m.transaction_id, m.quantity, m.unit_price, m.total_amount
        FROM mapped m
        LEFT JOIN dwh.fact_sales f ON f.transaction_id = m.transaction_id
        WHERE f.sales_key IS NULL
        RETURNING 1
    )
    SELECT COUNT(*) INTO v_inserted FROM ins;

    RAISE NOTICE '[fact_sales] inserted: %', v_inserted;
    RETURN v_inserted;
END;
$$;

-- =========================================================
-- 3) Orchestrateur : tout charger dans le bon ordre
-- =========================================================
CREATE OR REPLACE FUNCTION dwh.run_full_etl()
RETURNS TABLE(
    inserted_dim_customer INTEGER,
    inserted_dim_store    INTEGER,
    inserted_dim_product  INTEGER,
    inserted_fact_sales   INTEGER
)
LANGUAGE plpgsql
AS $$
DECLARE
    c INT; s INT; p INT; f INT;
BEGIN
    PERFORM pg_advisory_xact_lock(987654321);

    c := dwh.load_dim_customer();
    s := dwh.load_dim_store();
    p := dwh.load_dim_product();
    f := dwh.load_fact_sales();

    inserted_dim_customer := c;
    inserted_dim_store    := s;
    inserted_dim_product  := p;
    inserted_fact_sales   := f;
    RETURN NEXT;
END;
$$;
