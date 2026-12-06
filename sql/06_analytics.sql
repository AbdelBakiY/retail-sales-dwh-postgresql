-- 06_analytics.sql
-- Création des tables d'analytics dans le schéma marts
-- avec utilisation de ROLLUP et GROUPING SETS

-- On nettoie les anciennes vues/tables si besoin
DROP TABLE IF EXISTS marts.sales_kpi_global CASCADE;
DROP TABLE IF EXISTS marts.sales_by_period_rollup CASCADE;
DROP TABLE IF EXISTS marts.sales_geo_category_grouping CASCADE;
DROP TABLE IF EXISTS marts.store_ranking_yearly CASCADE;
DROP TABLE IF EXISTS marts.top_products CASCADE;

-- =========================================================
-- 1) KPIs globaux (chiffre d'affaires, volume, clients...)
-- =========================================================
CREATE TABLE marts.sales_kpi_global AS
SELECT
    SUM(f.total_amount)                        AS total_revenue,
    SUM(f.quantity)                            AS total_quantity,
    COUNT(DISTINCT f.transaction_id)           AS nb_transactions,
    COUNT(DISTINCT f.customer_key)             AS nb_customers,
    COUNT(DISTINCT f.store_key)                AS nb_stores
FROM dwh.fact_sales f;

-- =========================================================
-- 2) Ventes par période avec ROLLUP
--    - Détail mois
--    - Total par année
--    - Total global
-- =========================================================
CREATE TABLE marts.sales_by_period_rollup AS
SELECT
    d.year_number,
    d.month_number,
    d.month_name,
    SUM(f.total_amount) AS revenue,
    SUM(f.quantity)     AS quantity,
    GROUPING(d.year_number)   AS g_year,
    GROUPING(d.month_number)  AS g_month
FROM dwh.fact_sales f
JOIN dwh.dim_date d
  ON f.date_key = d.date_key
GROUP BY ROLLUP (d.year_number, d.month_number, d.month_name)
ORDER BY d.year_number NULLS LAST,
         d.month_number NULLS LAST;

-- Lecture :
-- g_year = 0, g_month = 0 -> ligne mois
-- g_year = 0, g_month = 1 -> total année
-- g_year = 1, g_month = 1 -> total global

-- =========================================================
-- 3) Ventes par pays & catégorie avec GROUPING SETS
--    - par (pays, catégorie)
--    - par pays seul
--    - par catégorie seule
-- =========================================================
CREATE TABLE marts.sales_geo_category_grouping AS
SELECT
    s.country,
    p.category,
    SUM(f.total_amount) AS revenue,
    SUM(f.quantity)     AS quantity,
    GROUPING(s.country) AS g_country,
    GROUPING(p.category) AS g_category
FROM dwh.fact_sales f
JOIN dwh.dim_store s   ON f.store_key   = s.store_key
JOIN dwh.dim_product p ON f.product_key = p.product_key
GROUP BY GROUPING SETS (
    (s.country, p.category),
    (s.country),
    (p.category)
)
ORDER BY
    g_country, g_category,
    s.country NULLS LAST,
    p.category NULLS LAST;

-- Lecture :
-- g_country=0, g_category=0 -> (country, category)
-- g_country=0, g_category=1 -> total par country
-- g_country=1, g_category=0 -> total par category

-- =========================================================
-- 4) Classement annuel des magasins (comparaison performance)
-- =========================================================
CREATE TABLE marts.store_ranking_yearly AS
SELECT
    d.year_number,
    s.store_key,
    s.store_name,
    s.city,
    s.country,
    SUM(f.total_amount) AS revenue,
    RANK() OVER (
        PARTITION BY d.year_number
        ORDER BY SUM(f.total_amount) DESC
    ) AS rank_in_year
FROM dwh.fact_sales f
JOIN dwh.dim_date  d ON f.date_key = d.date_key
JOIN dwh.dim_store s ON f.store_key = s.store_key
GROUP BY
    d.year_number,
    s.store_key,
    s.store_name,
    s.city,
    s.country
ORDER BY
    d.year_number,
    rank_in_year;

-- =========================================================
-- 5) Top produits (vue simple pour l'équipe métier)
-- =========================================================
CREATE TABLE marts.top_products AS
SELECT
    p.product_key,
    p.product_name,
    p.category,
    p.subcategory,
    SUM(f.total_amount) AS revenue,
    SUM(f.quantity)     AS quantity
FROM dwh.fact_sales f
JOIN dwh.dim_product p ON f.product_key = p.product_key
GROUP BY
    p.product_key,
    p.product_name,
    p.category,
    p.subcategory
HAVING SUM(f.total_amount) > 0
ORDER BY revenue DESC
LIMIT 50;
