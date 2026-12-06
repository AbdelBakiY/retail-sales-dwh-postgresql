# Modèle de données

## Schéma en étoile (`dwh`)

```mermaid
erDiagram
    dim_date ||--o{ fact_sales : date_key
    dim_customer ||--o{ fact_sales : customer_key
    dim_store ||--o{ fact_sales : store_key
    dim_product ||--o{ fact_sales : product_key

    fact_sales {
        int sales_key PK
        int date_key FK
        int customer_key FK
        int store_key FK
        int product_key FK
        int transaction_id UK
        int quantity
        decimal unit_price
        decimal total_amount
    }
    dim_date {
        int date_key PK
        date full_date
        int year_number
        int month_number
        varchar month_name
        int quarter_number
        int day_of_week
        boolean is_weekend
    }
    dim_customer {
        int customer_key PK
        int customer_business_key
        varchar first_name
        varchar last_name
        varchar country
    }
    dim_store {
        int store_key PK
        int store_business_key UK
        varchar store_name
        varchar city
        varchar country
    }
    dim_product {
        int product_key PK
        int product_business_key UK
        varchar product_name
        varchar category
        varchar subcategory
    }
```

**Grain de la table de faits** : une ligne par transaction de vente (`transaction_id`).

### `dwh.fact_sales`

| Colonne | Type | Description |
|---|---|---|
| `sales_key` | `INTEGER` identity, PK | Clé de substitution |
| `date_key` | `INTEGER` FK → `dim_date` | Date de la vente (`YYYYMMDD`) |
| `customer_key` | `INTEGER` FK → `dim_customer` | Client |
| `store_key` | `INTEGER` FK → `dim_store` | Magasin |
| `product_key` | `INTEGER` FK → `dim_product` | Produit |
| `transaction_id` | `INTEGER`, unique | Identifiant métier de la transaction |
| `quantity` | `INTEGER` | Quantité vendue |
| `unit_price` | `DECIMAL(10,2)` | Prix unitaire au moment de la vente |
| `total_amount` | `DECIMAL(10,2)` | `quantity × unit_price`, calculé par l'ETL |

### `dwh.dim_date`

| Colonne | Type | Description |
|---|---|---|
| `date_key` | `INTEGER` PK | Date au format `YYYYMMDD` (ex. `20230115`) |
| `full_date` | `DATE` | Date complète |
| `year_number` | `INTEGER` | Année |
| `month_number` | `INTEGER` | Mois (1-12) |
| `month_name` | `VARCHAR(20)` | Nom du mois (selon la locale du serveur) |
| `quarter_number` | `INTEGER` | Trimestre (1-4) |
| `day_of_week` | `INTEGER` | Jour de la semaine, 0 = dimanche … 6 = samedi |
| `is_weekend` | `BOOLEAN` | Vrai le samedi et le dimanche |

Générée par `dwh.populate_test_date(start_date, end_date)` (période 2022-01-01 → 2023-12-31).

### `dwh.dim_customer`

| Colonne | Type | Description |
|---|---|---|
| `customer_key` | `INTEGER` identity, PK | Clé de substitution |
| `customer_business_key` | `INTEGER` | `customer_id` du système source |
| `first_name` | `VARCHAR(100)` | Prénom |
| `last_name` | `VARCHAR(100)` | Nom |
| `country` | `VARCHAR(50)` | Pays du client |

### `dwh.dim_store`

| Colonne | Type | Description |
|---|---|---|
| `store_key` | `INTEGER` identity, PK | Clé de substitution |
| `store_business_key` | `INTEGER`, unique | `store_id` du système source |
| `store_name` | `VARCHAR(200)` | Nom du magasin |
| `city` | `VARCHAR(100)` | Ville |
| `country` | `VARCHAR(50)` | Pays |

### `dwh.dim_product`

| Colonne | Type | Description |
|---|---|---|
| `product_key` | `INTEGER` identity, PK | Clé de substitution |
| `product_business_key` | `INTEGER`, unique | `product_id` du système source |
| `product_name` | `VARCHAR(300)` | Libellé |
| `category` | `VARCHAR(100)` | Catégorie |
| `subcategory` | `VARCHAR(100)` | Sous-catégorie |

## Tables de staging

Les tables de staging reprennent les CSV colonne pour colonne. Les fichiers doivent avoir
une ligne d'en-tête.

| Table | Fichier CSV | Colonnes |
|---|---|---|
| `staging.customers_raw` | `customers_raw.csv` | `customer_id` (unique), `first_name`, `last_name`, `email` (unique), `country` |
| `staging.stores_raw` | `stores_raw.csv` | `store_id` (unique), `store_name`, `city`, `country` |
| `staging.products_raw` | `products_raw.csv` | `product_id` (unique), `product_name`, `category`, `subcategory`, `price` |
| `staging.sales_raw` | `sales_raw.csv` | `transaction_id` (unique), `date`, `customer_id`, `store_id`, `product_id`, `quantity`, `unit_price` |

`staging.sales_raw` a des clés étrangères vers les trois autres tables : chargez-la en
dernier. `email` et `price` ne sont pas reportés dans le DWH.

## Schéma `marts`

Tables reconstruites intégralement à chaque exécution de `sql/06_analytics.sql`.

### `marts.sales_kpi_global`

Une seule ligne : `total_revenue`, `total_quantity`, `nb_transactions`, `nb_customers`,
`nb_stores`.

### `marts.sales_by_period_rollup`

`GROUP BY ROLLUP (year_number, month_number, month_name)` → colonnes `year_number`,
`month_number`, `month_name`, `revenue`, `quantity`, `g_year`, `g_month`.

| `g_year` | `g_month` | Signification de la ligne |
|---|---|---|
| 0 | 0 | Détail d'un mois |
| 0 | 1 | Total d'une année |
| 1 | 1 | Total global |

### `marts.sales_geo_category_grouping`

`GROUP BY GROUPING SETS ((country, category), (country), (category))` → colonnes
`country`, `category`, `revenue`, `quantity`, `g_country`, `g_category`.
Le pays est celui du **magasin**.

| `g_country` | `g_category` | Signification de la ligne |
|---|---|---|
| 0 | 0 | Pays × catégorie |
| 0 | 1 | Total d'un pays |
| 1 | 0 | Total d'une catégorie |

### `marts.store_ranking_yearly`

CA par magasin et par année avec `rank_in_year = RANK() OVER (PARTITION BY year_number
ORDER BY revenue DESC)`. Colonnes : `year_number`, `store_key`, `store_name`, `city`,
`country`, `revenue`, `rank_in_year`.

### `marts.top_products`

Les 50 produits au plus fort CA (CA > 0) : `product_key`, `product_name`, `category`,
`subcategory`, `revenue`, `quantity`.
