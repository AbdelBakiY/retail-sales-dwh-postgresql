# Architecture

## Vue d'ensemble

Le data warehouse est organisé en trois couches, une par schéma PostgreSQL :

| Schéma | Rôle | Alimenté par |
|---|---|---|
| `staging` | Copie brute des fichiers CSV, sans transformation | `\copy` depuis les CSV |
| `dwh` | Modèle en étoile historisé, source de vérité analytique | fonctions ETL `dwh.load_*` |
| `marts` | Tables d'agrégats prêtes à consommer | `sql/06_analytics.sql` |

```mermaid
flowchart TB
    subgraph staging
        C[customers_raw]
        S[stores_raw]
        P[products_raw]
        SA[sales_raw]
    end
    subgraph dwh
        DC[dim_customer]
        DS[dim_store]
        DP[dim_product]
        DD[dim_date]
        F[fact_sales]
    end
    subgraph marts
        K[sales_kpi_global]
        R[sales_by_period_rollup]
        G[sales_geo_category_grouping]
        RK[store_ranking_yearly]
        T[top_products]
    end
    C --> DC
    S --> DS
    P --> DP
    SA --> F
    DC & DS & DP & DD --> F
    F --> K & R & G & RK & T
```

## Ordre d'exécution

| Étape | Script / commande | Effet |
|---|---|---|
| 1 | `sql/01_setup.sql` | Supprime puis recrée les schémas |
| 2 | `sql/02_create_tables.sql` | Crée les dimensions, la table de faits et les tables de staging |
| 3 | `sql/03_sample_data.sql` | Crée `dwh.populate_test_date()` et remplit `dim_date` pour 2022-2023 |
| 4 | `sql/04_etl_functions.sql` | Crée les index de clés métier et les fonctions ETL |
| 5 | `\copy` des CSV | Remplit le staging |
| 6 | `SELECT * FROM dwh.run_full_etl();` | Charge dimensions puis faits |
| 7 | `sql/05_optimizations.sql` | Index de jointure / filtrage + `ANALYZE` |
| 8 | `sql/06_analytics.sql` | (Re)construit les tables du schéma `marts` |

Les étapes 5 à 8 peuvent être rejouées pour intégrer de nouvelles données :
l'ETL est incrémental et `06_analytics.sql` reconstruit les marts de zéro.

## Pipeline ETL (`sql/04_etl_functions.sql`)

### Fonctions

| Fonction | Retour | Description |
|---|---|---|
| `dwh.load_dim_customer()` | `INTEGER` | Insère les clients absents de `dim_customer` |
| `dwh.load_dim_store()` | `INTEGER` | Insère les magasins absents de `dim_store` |
| `dwh.load_dim_product()` | `INTEGER` | Insère les produits absents de `dim_product` |
| `dwh.load_fact_sales()` | `INTEGER` | Insère les ventes absentes de `fact_sales` |
| `dwh.run_full_etl()` | `TABLE(...)` | Orchestre les quatre chargements et renvoie les compteurs |

Chaque fonction renvoie le nombre de lignes insérées et l'affiche via `RAISE NOTICE`.

### Principes

- **Chargement incrémental** : chaque fonction fait un `LEFT JOIN` entre la source et la
  cible sur la clé métier et n'insère que les lignes absentes (`WHERE cible.key IS NULL`).
  Relancer l'ETL sur les mêmes données insère donc 0 ligne.
- **Garde-fous d'unicité** : index uniques sur `store_business_key`,
  `product_business_key` et `fact_sales.transaction_id`.
- **Ordre de chargement** : les dimensions d'abord, puis la table de faits, qui résout
  les clés de substitution par jointure sur les clés métier.
- **Résolution de la date** : `date_key = TO_CHAR(date, 'YYYYMMDD')::INTEGER`.
- **Calcul dérivé** : `total_amount = quantity * unit_price` est calculé à l'ETL.
- **Concurrence** : `run_full_etl()` prend un verrou consultatif transactionnel
  (`pg_advisory_xact_lock`) ; deux exécutions simultanées sont sérialisées.
- **Qualité** : les ventes dont une clé (transaction, date, client, magasin, produit) est
  `NULL` sont ignorées.

### Limites connues

- **Pas d'historisation (SCD)** : un client, magasin ou produit déjà présent n'est pas mis
  à jour si ses attributs changent dans le staging (comportement SCD type 0).
- **Couverture de `dim_date`** : seules 2022 et 2023 sont générées. Une vente hors de cette
  période est écartée silencieusement par la jointure interne. Pour étendre la période :
  `SELECT dwh.populate_test_date('2024-01-01', '2024-12-31');`
- **Rejets non tracés** : les ventes écartées (clé manquante ou introuvable) ne sont pas
  enregistrées dans une table d'erreurs.

## Optimisations (`sql/05_optimizations.sql`)

- Index B-tree sur chaque clé étrangère de `fact_sales` (`date_key`, `customer_key`,
  `store_key`, `product_key`) pour accélérer les jointures étoile.
- Index sur les colonnes de filtrage fréquentes : `dim_customer(country)`,
  `dim_store(country, city)`, `dim_product(category, subcategory)`.
- `ANALYZE` des tables du DWH pour que le planificateur dispose de statistiques à jour.

## Dashboards (`analytics_dashboard.py`)

Le script travaille sur les CSV sources avec pandas (pas de connexion à la base) et
reproduit les mêmes agrégats que les marts, plus une analyse client. Deux écarts avec le SQL :

- le classement annuel des magasins utilise un rang dense (`method='dense'`) là où le SQL
  utilise `RANK()` ;
- les ventes ne sont pas filtrées sur la couverture de `dim_date`, ni sur les clés nulles.

Sur des données propres couvrant 2022-2023, les chiffres sont identiques.
