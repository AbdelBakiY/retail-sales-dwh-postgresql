"""
Analyse des ventes et génération des dashboards (PNG + résumé texte).

Reproduit en pandas les agrégats de sql/06_analytics.sql à partir des CSV
sources placés dans le dossier `generation_des_donnes/`.
Les sorties sont écrites dans le dossier `dashboard/`.

Usage : python analytics_dashboard.py
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

# Configuration
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")

# Chemins des fichiers
DATA_DIR = Path("generation_des_donnes")
DASHBOARD_DIR = Path("dashboard")

# Créer le dossier dashboard s'il n'existe pas
DASHBOARD_DIR.mkdir(exist_ok=True)

print("=" * 80)
print("CHARGEMENT DES DONNÉES")
print("=" * 80)

# Chargement des données CSV
customers = pd.read_csv(DATA_DIR / "customers_raw.csv")
stores = pd.read_csv(DATA_DIR / "stores_raw.csv")
products = pd.read_csv(DATA_DIR / "products_raw.csv")
sales = pd.read_csv(DATA_DIR / "sales_raw.csv")

print(f"[OK] Customers charges : {len(customers)} lignes")
print(f"[OK] Stores charges : {len(stores)} lignes")
print(f"[OK] Products charges : {len(products)} lignes")
print(f"[OK] Sales charges : {len(sales)} lignes")

# Conversion de la colonne date
sales['date'] = pd.to_datetime(sales['date'])
sales['year'] = sales['date'].dt.year
sales['month'] = sales['date'].dt.month
sales['month_name'] = sales['date'].dt.strftime('%B')

# Calcul du montant total
sales['total_amount'] = sales['quantity'] * sales['unit_price']

print("\n" + "=" * 80)
print("ANALYSE 1: KPIs GLOBAUX")
print("=" * 80)

# =========================================================
# 1) KPIs globaux (similaire à sales_kpi_global)
# =========================================================
kpi_global = {
    'total_revenue': sales['total_amount'].sum(),
    'total_quantity': sales['quantity'].sum(),
    'nb_transactions': sales['transaction_id'].nunique(),
    'nb_customers': sales['customer_id'].nunique(),
    'nb_stores': sales['store_id'].nunique()
}

print(f"Chiffre d'affaires total : {kpi_global['total_revenue']:,.2f} €")
print(f"Quantité totale vendue : {kpi_global['total_quantity']:,}")
print(f"Nombre de transactions : {kpi_global['nb_transactions']:,}")
print(f"Nombre de clients : {kpi_global['nb_customers']:,}")
print(f"Nombre de magasins : {kpi_global['nb_stores']:,}")

# Visualisation KPIs
fig, axes = plt.subplots(2, 3, figsize=(18, 10))
fig.suptitle('KPIs Globaux du Projet Data Warehouse', fontsize=20, fontweight='bold')

# Revenue
axes[0, 0].bar(['Revenue Total'], [kpi_global['total_revenue']], color='#2ecc71', width=0.5)
axes[0, 0].set_title('Chiffre d\'Affaires Total', fontsize=14, fontweight='bold')
axes[0, 0].set_ylabel('Montant (€)', fontsize=12)
axes[0, 0].text(0, kpi_global['total_revenue']/2, f"{kpi_global['total_revenue']:,.0f} €",
                ha='center', va='center', fontsize=16, fontweight='bold', color='white')

# Quantity
axes[0, 1].bar(['Quantité Totale'], [kpi_global['total_quantity']], color='#3498db', width=0.5)
axes[0, 1].set_title('Quantité Totale Vendue', fontsize=14, fontweight='bold')
axes[0, 1].set_ylabel('Quantité', fontsize=12)
axes[0, 1].text(0, kpi_global['total_quantity']/2, f"{kpi_global['total_quantity']:,}",
                ha='center', va='center', fontsize=16, fontweight='bold', color='white')

# Transactions
axes[0, 2].bar(['Transactions'], [kpi_global['nb_transactions']], color='#e74c3c', width=0.5)
axes[0, 2].set_title('Nombre de Transactions', fontsize=14, fontweight='bold')
axes[0, 2].set_ylabel('Transactions', fontsize=12)
axes[0, 2].text(0, kpi_global['nb_transactions']/2, f"{kpi_global['nb_transactions']:,}",
                ha='center', va='center', fontsize=16, fontweight='bold', color='white')

# Customers
axes[1, 0].bar(['Clients'], [kpi_global['nb_customers']], color='#9b59b6', width=0.5)
axes[1, 0].set_title('Nombre de Clients Uniques', fontsize=14, fontweight='bold')
axes[1, 0].set_ylabel('Clients', fontsize=12)
axes[1, 0].text(0, kpi_global['nb_customers']/2, f"{kpi_global['nb_customers']:,}",
                ha='center', va='center', fontsize=16, fontweight='bold', color='white')

# Stores
axes[1, 1].bar(['Magasins'], [kpi_global['nb_stores']], color='#f39c12', width=0.5)
axes[1, 1].set_title('Nombre de Magasins', fontsize=14, fontweight='bold')
axes[1, 1].set_ylabel('Magasins', fontsize=12)
axes[1, 1].text(0, kpi_global['nb_stores']/2, f"{kpi_global['nb_stores']:,}",
                ha='center', va='center', fontsize=16, fontweight='bold', color='white')

# Panier moyen
panier_moyen = kpi_global['total_revenue'] / kpi_global['nb_transactions']
axes[1, 2].bar(['Panier Moyen'], [panier_moyen], color='#1abc9c', width=0.5)
axes[1, 2].set_title('Panier Moyen', fontsize=14, fontweight='bold')
axes[1, 2].set_ylabel('Montant (€)', fontsize=12)
axes[1, 2].text(0, panier_moyen/2, f"{panier_moyen:.2f} €",
                ha='center', va='center', fontsize=16, fontweight='bold', color='white')

plt.tight_layout()
plt.savefig(DASHBOARD_DIR / "01_kpis_globaux.png", dpi=300, bbox_inches='tight')
plt.close(fig)
print(f"\n[OK] Dashboard sauvegarde : {DASHBOARD_DIR / '01_kpis_globaux.png'}")

print("\n" + "=" * 80)
print("ANALYSE 2: VENTES PAR PÉRIODE (ROLLUP)")
print("=" * 80)

# =========================================================
# 2) Ventes par période avec ROLLUP
# =========================================================
sales_by_month = sales.groupby(['year', 'month', 'month_name']).agg({
    'total_amount': 'sum',
    'quantity': 'sum'
}).reset_index()

sales_by_year = sales.groupby('year').agg({
    'total_amount': 'sum',
    'quantity': 'sum'
}).reset_index()

print("\nVentes par année:")
for _, row in sales_by_year.iterrows():
    print(f"  {int(row['year'])}: {row['total_amount']:,.2f} € ({row['quantity']:,} unités)")

# Visualisation par période
fig, axes = plt.subplots(2, 2, figsize=(18, 12))
fig.suptitle('Analyse Temporelle des Ventes', fontsize=20, fontweight='bold')

# Évolution mensuelle du CA
sales_by_month['year_month'] = sales_by_month['year'].astype(str) + '-' + sales_by_month['month'].astype(str).str.zfill(2)
axes[0, 0].plot(range(len(sales_by_month)), sales_by_month['total_amount'], marker='o', linewidth=2, markersize=6)
axes[0, 0].set_title('Évolution Mensuelle du Chiffre d\'Affaires', fontsize=14, fontweight='bold')
axes[0, 0].set_xlabel('Période', fontsize=12)
axes[0, 0].set_ylabel('Chiffre d\'Affaires (€)', fontsize=12)
axes[0, 0].grid(True, alpha=0.3)
axes[0, 0].tick_params(axis='x', rotation=45)

# CA par année
axes[0, 1].bar(sales_by_year['year'].astype(str), sales_by_year['total_amount'], color='#3498db', width=0.6)
axes[0, 1].set_title('Chiffre d\'Affaires par Année', fontsize=14, fontweight='bold')
axes[0, 1].set_xlabel('Année', fontsize=12)
axes[0, 1].set_ylabel('Chiffre d\'Affaires (€)', fontsize=12)
for i, row in sales_by_year.iterrows():
    axes[0, 1].text(i, row['total_amount'], f"{row['total_amount']:,.0f}",
                    ha='center', va='bottom', fontsize=10, fontweight='bold')

# Quantité par année
axes[1, 0].bar(sales_by_year['year'].astype(str), sales_by_year['quantity'], color='#e74c3c', width=0.6)
axes[1, 0].set_title('Quantité Vendue par Année', fontsize=14, fontweight='bold')
axes[1, 0].set_xlabel('Année', fontsize=12)
axes[1, 0].set_ylabel('Quantité', fontsize=12)
for i, row in sales_by_year.iterrows():
    axes[1, 0].text(i, row['quantity'], f"{row['quantity']:,}",
                    ha='center', va='bottom', fontsize=10, fontweight='bold')

# Comparaison mois par année
sales_pivot = sales_by_month.pivot(index='month', columns='year', values='total_amount').fillna(0)
sales_pivot.plot(kind='bar', ax=axes[1, 1], width=0.8)
axes[1, 1].set_title('Comparaison Mensuelle par Année', fontsize=14, fontweight='bold')
axes[1, 1].set_xlabel('Mois', fontsize=12)
axes[1, 1].set_ylabel('Chiffre d\'Affaires (€)', fontsize=12)
axes[1, 1].legend(title='Année', fontsize=10)
axes[1, 1].tick_params(axis='x', rotation=45)

plt.tight_layout()
plt.savefig(DASHBOARD_DIR / "02_ventes_par_periode.png", dpi=300, bbox_inches='tight')
plt.close(fig)
print(f"[OK] Dashboard sauvegarde : {DASHBOARD_DIR / '02_ventes_par_periode.png'}")

print("\n" + "=" * 80)
print("ANALYSE 3: VENTES PAR PAYS & CATÉGORIE")
print("=" * 80)

# =========================================================
# 3) Ventes par pays & catégorie avec GROUPING SETS
# =========================================================
sales_with_geo = sales.merge(stores, on='store_id')
sales_with_full = sales_with_geo.merge(products, on='product_id')

# Par (pays, catégorie)
sales_geo_cat = sales_with_full.groupby(['country', 'category']).agg({
    'total_amount': 'sum',
    'quantity': 'sum'
}).reset_index()

# Par pays seul
sales_by_country = sales_with_full.groupby('country').agg({
    'total_amount': 'sum',
    'quantity': 'sum'
}).reset_index().sort_values('total_amount', ascending=False)

# Par catégorie seule
sales_by_category = sales_with_full.groupby('category').agg({
    'total_amount': 'sum',
    'quantity': 'sum'
}).reset_index().sort_values('total_amount', ascending=False)

print("\nTop 3 pays par CA:")
for i, row in sales_by_country.head(3).iterrows():
    print(f"  {row['country']}: {row['total_amount']:,.2f} €")

print("\nTop 3 catégories par CA:")
for i, row in sales_by_category.head(3).iterrows():
    print(f"  {row['category']}: {row['total_amount']:,.2f} €")

# Visualisation géographique et catégorielle
fig, axes = plt.subplots(2, 2, figsize=(18, 12))
fig.suptitle('Analyse Géographique et Catégorielle', fontsize=20, fontweight='bold')

# CA par pays
axes[0, 0].barh(sales_by_country['country'], sales_by_country['total_amount'], color='#2ecc71')
axes[0, 0].set_title('Chiffre d\'Affaires par Pays', fontsize=14, fontweight='bold')
axes[0, 0].set_xlabel('Chiffre d\'Affaires (€)', fontsize=12)
axes[0, 0].set_ylabel('Pays', fontsize=12)

# CA par catégorie
axes[0, 1].barh(sales_by_category['category'], sales_by_category['total_amount'], color='#9b59b6')
axes[0, 1].set_title('Chiffre d\'Affaires par Catégorie', fontsize=14, fontweight='bold')
axes[0, 1].set_xlabel('Chiffre d\'Affaires (€)', fontsize=12)
axes[0, 1].set_ylabel('Catégorie', fontsize=12)

# Heatmap pays x catégorie
pivot_geo_cat = sales_geo_cat.pivot(index='country', columns='category', values='total_amount').fillna(0)
sns.heatmap(pivot_geo_cat, annot=True, fmt='.0f', cmap='YlGnBu', ax=axes[1, 0], cbar_kws={'label': 'CA (€)'})
axes[1, 0].set_title('Heatmap: CA par Pays et Catégorie', fontsize=14, fontweight='bold')
axes[1, 0].set_xlabel('Catégorie', fontsize=12)
axes[1, 0].set_ylabel('Pays', fontsize=12)

# Distribution des ventes par pays (pie chart)
axes[1, 1].pie(sales_by_country['total_amount'], labels=sales_by_country['country'],
               autopct='%1.1f%%', startangle=90)
axes[1, 1].set_title('Répartition du CA par Pays', fontsize=14, fontweight='bold')

plt.tight_layout()
plt.savefig(DASHBOARD_DIR / "03_ventes_geo_categorie.png", dpi=300, bbox_inches='tight')
plt.close(fig)
print(f"[OK] Dashboard sauvegarde : {DASHBOARD_DIR / '03_ventes_geo_categorie.png'}")

print("\n" + "=" * 80)
print("ANALYSE 4: CLASSEMENT DES MAGASINS")
print("=" * 80)

# =========================================================
# 4) Classement annuel des magasins
# =========================================================
store_ranking = sales_with_geo.groupby(['year', 'store_id', 'store_name', 'city', 'country']).agg({
    'total_amount': 'sum'
}).reset_index()

store_ranking['rank'] = store_ranking.groupby('year')['total_amount'].rank(method='dense', ascending=False)
store_ranking = store_ranking.sort_values(['year', 'rank'])

print("\nTop 5 magasins par année:")
for year in sorted(store_ranking['year'].unique()):
    print(f"\n  Année {int(year)}:")
    top_stores = store_ranking[store_ranking['year'] == year].head(5)
    for _, row in top_stores.iterrows():
        print(f"    {int(row['rank'])}. {row['store_name']} ({row['city']}, {row['country']}): {row['total_amount']:,.2f} €")

# Visualisation ranking magasins
fig, axes = plt.subplots(1, 2, figsize=(18, 8))
fig.suptitle('Classement des Magasins', fontsize=20, fontweight='bold')

# Top 10 magasins tous les temps
store_total = sales_with_geo.groupby(['store_id', 'store_name', 'city', 'country']).agg({
    'total_amount': 'sum'
}).reset_index().sort_values('total_amount', ascending=False).head(10)

axes[0].barh(range(len(store_total)), store_total['total_amount'], color=sns.color_palette("viridis", len(store_total)))
axes[0].set_yticks(range(len(store_total)))
axes[0].set_yticklabels([f"{row['store_name']}\n({row['city']})" for _, row in store_total.iterrows()], fontsize=9)
axes[0].set_title('Top 10 Magasins (Tous les temps)', fontsize=14, fontweight='bold')
axes[0].set_xlabel('Chiffre d\'Affaires (€)', fontsize=12)
axes[0].invert_yaxis()

# Performance par année des top 5
top_5_stores = store_total.head(5)['store_id'].tolist()
store_year_perf = store_ranking[store_ranking['store_id'].isin(top_5_stores)].pivot(
    index='store_name', columns='year', values='total_amount'
).fillna(0)

store_year_perf.plot(kind='bar', ax=axes[1], width=0.8)
axes[1].set_title('Performance Annuelle des Top 5 Magasins', fontsize=14, fontweight='bold')
axes[1].set_xlabel('Magasin', fontsize=12)
axes[1].set_ylabel('Chiffre d\'Affaires (€)', fontsize=12)
axes[1].legend(title='Année', fontsize=10)
axes[1].tick_params(axis='x', rotation=45)

plt.tight_layout()
plt.savefig(DASHBOARD_DIR / "04_classement_magasins.png", dpi=300, bbox_inches='tight')
plt.close(fig)
print(f"[OK] Dashboard sauvegarde : {DASHBOARD_DIR / '04_classement_magasins.png'}")

print("\n" + "=" * 80)
print("ANALYSE 5: TOP PRODUITS")
print("=" * 80)

# =========================================================
# 5) Top produits
# =========================================================
top_products = sales_with_full.groupby(['product_id', 'product_name', 'category', 'subcategory']).agg({
    'total_amount': 'sum',
    'quantity': 'sum'
}).reset_index().sort_values('total_amount', ascending=False).head(50)

print("\nTop 10 produits par CA:")
for i, row in top_products.head(10).iterrows():
    print(f"  {row['product_name']} ({row['category']}): {row['total_amount']:,.2f} € ({row['quantity']} unités)")

# Visualisation top produits
fig, axes = plt.subplots(2, 2, figsize=(18, 12))
fig.suptitle('Analyse des Produits', fontsize=20, fontweight='bold')

# Top 15 produits par CA
top_15 = top_products.head(15)
axes[0, 0].barh(range(len(top_15)), top_15['total_amount'], color=sns.color_palette("rocket", len(top_15)))
axes[0, 0].set_yticks(range(len(top_15)))
axes[0, 0].set_yticklabels(top_15['product_name'], fontsize=8)
axes[0, 0].set_title('Top 15 Produits par CA', fontsize=14, fontweight='bold')
axes[0, 0].set_xlabel('Chiffre d\'Affaires (€)', fontsize=12)
axes[0, 0].invert_yaxis()

# Top 15 produits par quantité
top_15_qty = sales_with_full.groupby(['product_name', 'category']).agg({
    'quantity': 'sum'
}).reset_index().sort_values('quantity', ascending=False).head(15)

axes[0, 1].barh(range(len(top_15_qty)), top_15_qty['quantity'], color=sns.color_palette("mako", len(top_15_qty)))
axes[0, 1].set_yticks(range(len(top_15_qty)))
axes[0, 1].set_yticklabels(top_15_qty['product_name'], fontsize=8)
axes[0, 1].set_title('Top 15 Produits par Quantité', fontsize=14, fontweight='bold')
axes[0, 1].set_xlabel('Quantité Vendue', fontsize=12)
axes[0, 1].invert_yaxis()

# Répartition par sous-catégorie
subcategory_sales = sales_with_full.groupby('subcategory').agg({
    'total_amount': 'sum'
}).reset_index().sort_values('total_amount', ascending=False).head(10)

axes[1, 0].bar(range(len(subcategory_sales)), subcategory_sales['total_amount'],
               color=sns.color_palette("coolwarm", len(subcategory_sales)))
axes[1, 0].set_xticks(range(len(subcategory_sales)))
axes[1, 0].set_xticklabels(subcategory_sales['subcategory'], rotation=45, ha='right', fontsize=9)
axes[1, 0].set_title('Top 10 Sous-Catégories par CA', fontsize=14, fontweight='bold')
axes[1, 0].set_ylabel('Chiffre d\'Affaires (€)', fontsize=12)

# Prix moyen par catégorie
avg_price_cat = sales_with_full.groupby('category').agg({
    'unit_price': 'mean'
}).reset_index().sort_values('unit_price', ascending=False)

axes[1, 1].barh(avg_price_cat['category'], avg_price_cat['unit_price'], color='#f39c12')
axes[1, 1].set_title('Prix Moyen par Catégorie', fontsize=14, fontweight='bold')
axes[1, 1].set_xlabel('Prix Moyen (€)', fontsize=12)
axes[1, 1].set_ylabel('Catégorie', fontsize=12)

plt.tight_layout()
plt.savefig(DASHBOARD_DIR / "05_top_produits.png", dpi=300, bbox_inches='tight')
plt.close(fig)
print(f"[OK] Dashboard sauvegarde : {DASHBOARD_DIR / '05_top_produits.png'}")

print("\n" + "=" * 80)
print("ANALYSE 6: ANALYSE CLIENT")
print("=" * 80)

# =========================================================
# 6) Analyse client (bonus)
# =========================================================
sales_with_customers = sales_with_full.merge(customers, on='customer_id')

customer_analysis = sales_with_customers.groupby(['customer_id', 'first_name', 'last_name', 'country_y']).agg({
    'total_amount': 'sum',
    'transaction_id': 'count',
    'quantity': 'sum'
}).reset_index()
customer_analysis.columns = ['customer_id', 'first_name', 'last_name', 'country', 'total_spent', 'nb_transactions', 'total_qty']
customer_analysis['avg_basket'] = customer_analysis['total_spent'] / customer_analysis['nb_transactions']
customer_analysis = customer_analysis.sort_values('total_spent', ascending=False)

print("\nTop 10 clients par dépenses:")
for i, row in customer_analysis.head(10).iterrows():
    print(f"  {row['first_name']} {row['last_name']} ({row['country']}): {row['total_spent']:,.2f} € en {int(row['nb_transactions'])} transactions")

# Visualisation analyse client
fig, axes = plt.subplots(2, 2, figsize=(18, 12))
fig.suptitle('Analyse des Clients', fontsize=20, fontweight='bold')

# Distribution des dépenses
axes[0, 0].hist(customer_analysis['total_spent'], bins=50, color='#3498db', edgecolor='black')
axes[0, 0].set_title('Distribution des Dépenses Clients', fontsize=14, fontweight='bold')
axes[0, 0].set_xlabel('Dépenses Totales (€)', fontsize=12)
axes[0, 0].set_ylabel('Nombre de Clients', fontsize=12)

# Distribution du nombre de transactions
axes[0, 1].hist(customer_analysis['nb_transactions'], bins=30, color='#e74c3c', edgecolor='black')
axes[0, 1].set_title('Distribution du Nombre de Transactions', fontsize=14, fontweight='bold')
axes[0, 1].set_xlabel('Nombre de Transactions', fontsize=12)
axes[0, 1].set_ylabel('Nombre de Clients', fontsize=12)

# Scatter: transactions vs dépenses
axes[1, 0].scatter(customer_analysis['nb_transactions'], customer_analysis['total_spent'],
                   alpha=0.5, color='#9b59b6')
axes[1, 0].set_title('Relation Transactions vs Dépenses', fontsize=14, fontweight='bold')
axes[1, 0].set_xlabel('Nombre de Transactions', fontsize=12)
axes[1, 0].set_ylabel('Dépenses Totales (€)', fontsize=12)
axes[1, 0].grid(True, alpha=0.3)

# Clients par pays
customer_by_country = customer_analysis.groupby('country').agg({
    'customer_id': 'count',
    'total_spent': 'sum'
}).reset_index().sort_values('total_spent', ascending=False)

axes[1, 1].barh(customer_by_country['country'], customer_by_country['customer_id'], color='#1abc9c')
axes[1, 1].set_title('Nombre de Clients par Pays', fontsize=14, fontweight='bold')
axes[1, 1].set_xlabel('Nombre de Clients', fontsize=12)
axes[1, 1].set_ylabel('Pays', fontsize=12)

plt.tight_layout()
plt.savefig(DASHBOARD_DIR / "06_analyse_clients.png", dpi=300, bbox_inches='tight')
plt.close(fig)
print(f"[OK] Dashboard sauvegarde : {DASHBOARD_DIR / '06_analyse_clients.png'}")

print("\n" + "=" * 80)
print("RÉSUMÉ EXÉCUTIF")
print("=" * 80)

# Génération du fichier de résumé
summary_file = DASHBOARD_DIR / "resume_analytique.txt"
with open(summary_file, 'w', encoding='utf-8') as f:
    f.write("=" * 80 + "\n")
    f.write("RÉSUMÉ ANALYTIQUE - PROJET DATA WAREHOUSE\n")
    f.write("=" * 80 + "\n\n")

    f.write("1. KPIs GLOBAUX\n")
    f.write("-" * 80 + "\n")
    f.write(f"   • Chiffre d'affaires total : {kpi_global['total_revenue']:,.2f} €\n")
    f.write(f"   • Quantité totale vendue : {kpi_global['total_quantity']:,} unités\n")
    f.write(f"   • Nombre de transactions : {kpi_global['nb_transactions']:,}\n")
    f.write(f"   • Nombre de clients uniques : {kpi_global['nb_customers']:,}\n")
    f.write(f"   • Nombre de magasins : {kpi_global['nb_stores']:,}\n")
    f.write(f"   • Panier moyen : {panier_moyen:.2f} €\n\n")

    f.write("2. PERFORMANCE PAR ANNÉE\n")
    f.write("-" * 80 + "\n")
    for _, row in sales_by_year.iterrows():
        f.write(f"   • {int(row['year'])}: {row['total_amount']:,.2f} € ({row['quantity']:,} unités)\n")
    f.write("\n")

    f.write("3. TOP 5 PAYS PAR CA\n")
    f.write("-" * 80 + "\n")
    for i, row in sales_by_country.head(5).iterrows():
        f.write(f"   • {row['country']}: {row['total_amount']:,.2f} €\n")
    f.write("\n")

    f.write("4. TOP 5 CATÉGORIES PAR CA\n")
    f.write("-" * 80 + "\n")
    for i, row in sales_by_category.head(5).iterrows():
        f.write(f"   • {row['category']}: {row['total_amount']:,.2f} €\n")
    f.write("\n")

    f.write("5. TOP 5 MAGASINS\n")
    f.write("-" * 80 + "\n")
    for i, row in store_total.head(5).iterrows():
        f.write(f"   • {row['store_name']} ({row['city']}, {row['country']}): {row['total_amount']:,.2f} €\n")
    f.write("\n")

    f.write("6. TOP 5 PRODUITS\n")
    f.write("-" * 80 + "\n")
    for i, row in top_products.head(5).iterrows():
        f.write(f"   • {row['product_name']} ({row['category']}): {row['total_amount']:,.2f} €\n")
    f.write("\n")

    f.write("7. TOP 5 CLIENTS\n")
    f.write("-" * 80 + "\n")
    for i, row in customer_analysis.head(5).iterrows():
        f.write(f"   • {row['first_name']} {row['last_name']} ({row['country']}): {row['total_spent']:,.2f} € ({int(row['nb_transactions'])} transactions)\n")
    f.write("\n")

print(f"\n[OK] Resume analytique sauvegarde : {summary_file}")

print("\n" + "=" * 80)
print("GÉNÉRATION TERMINÉE")
print("=" * 80)
print(f"\nTous les dashboards ont été générés dans le dossier: {DASHBOARD_DIR}")
print("\nFichiers créés:")
print("  1. 01_kpis_globaux.png - KPIs principaux du projet")
print("  2. 02_ventes_par_periode.png - Analyse temporelle")
print("  3. 03_ventes_geo_categorie.png - Analyse géographique et catégorielle")
print("  4. 04_classement_magasins.png - Performance des magasins")
print("  5. 05_top_produits.png - Analyse des produits")
print("  6. 06_analyse_clients.png - Comportement des clients")
print("  7. resume_analytique.txt - Résumé exécutif")
print("\n" + "=" * 80)
