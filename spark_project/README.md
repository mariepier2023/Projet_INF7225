# 🚀 Spark Project – Scalabilité PostgreSQL vs MongoDB

## Description

Ce projet évalue la **scalabilité et la performance** de PostgreSQL et MongoDB en utilisant **Apache Spark** pour traiter les données en parallèle. L'objectif est de comparer comment ces deux bases de données se comportent lors de l'exécution de requêtes distribuées avec différents niveaux de partitionnement.

---

## 🎯 Objectifs

- Comparer les performances de PostgreSQL et MongoDB avec Spark
- Évaluer l'impact du partitionnement sur les performances
- Mesurer les temps d'exécution avec différents nombres de partitions (1, 2, 4, 8, 16)
- Identifier la stratégie optimale pour traiter les données à grande échelle

---

## 🧱 Architecture

Le projet utilise :

- **Apache Spark** → framework de traitement distribué
- **PostgreSQL** → base relationnelle
- **MongoDB** → base NoSQL
- **Python** → scripts de configuration et benchmark
- **Docker** → environnement d'exécution

---

## ⚙️ Prérequis

- Docker Desktop
- Python 3.12 (recommandé)
- Java 11+ (requis par Spark)

---

## ⚠️ Configuration requise sous Windows (Hadoop / winutils)

Apache Spark sur Windows nécessite un outil appelé `winutils.exe` pour fonctionner correctement.

### 📥 1. Télécharger winutils.exe

Télécharger depuis GitHub :

👉 https://github.com/cdarlint/winutils

Naviguer vers : hadoop-3.2.2/bin/
Puis télécharger : winutils.exe

---

### 📁 2. Créer le dossier Hadoop

Créer le dossier suivant sur votre machine :C:\hadoop\bin

---

### 📦 3. Copier le fichier

Placer le fichier téléchargé dans : C:\hadoop\bin\winutils.exe

### 🔧 4. Configurer la variable d'environnement

```bash
$env:HADOOP_HOME="C:\hadoop"
$env:PATH="$env:HADOOP_HOME\bin;$env:PATH"
```

# 🧪 Installation

## 1. Créer un environnement virtuel

Dans le dossier `spark_project` :

```bash
python -m venv .venv
```

### 2. Installer les dépendances Python

Via `requirements.txt` (recommandé) :

```bash
pip install -r requirements.txt
```

### 3. Démarrer les bases de données

```bash
docker compose up -d
```

Vérifiez que les conteneurs sont actifs :

```bash
docker compose ps
```

### 3. Générer et charger les données

```bash
python seed_data_RPS.py
```

Ce script va :
- Générer 200 000 produits
- Insérer les données dans PostgreSQL
- Insérer les données dans MongoDB

## Utilisation

### Lancer les tests de performance

```bash
python spark_compare.py
```

Le script va exécuter des requêtes Spark avec différents niveaux de partitionnement (1, 2, 4, 8, 16) sur les deux bases de données.

**Requête exécutée** :
```
SELECT category, COUNT(*) 
FROM product 
WHERE price < 50 
GROUP BY category
```

## Fichiers du projet

- `spark_compare.py` : Script principal pour les benchmarks Spark
- `seed_data_RPS.py` : Script de génération et d'insertion des données
- `docker-compose.yml` : Configuration Docker pour PostgreSQL et MongoDB
- `README.md` : Documentation du projet

## Configuration PostgreSQL

| Paramètre | Valeur |
|-----------|--------|
| Host | localhost |
| Port | 5432 |
| Base | inf7225 |
| Utilisateur | admin |
| Mot de passe | admin |

## Configuration MongoDB

| Paramètre | Valeur |
|-----------|--------|
| URI | mongodb://localhost:27017/ |
| Base | inf7225 |
| Collection | product |

## Données de test

Chaque produit contient :
- `id` : identifiant unique
- `name` : nom du produit
- `category` : catégorie (hair, skin, body)
- `price` : prix (1-100)
- `stock` : stock disponible (0-1000)

## Résultats attendus

Le script affichera les temps d'exécution pour chaque configuration :

```
PostgreSQL - Partitions: 1
Temps: X.XX sec

MongoDB - Partitions: 1
Temps: X.XX sec
...
```

## Notes importantes

⚠️ **Première exécution** : Spark peut prendre quelques secondes à démarrer
⚠️ **Memory** : Ajustez la mémoire Spark si nécessaire via `--driver-memory`
⚠️ **Connectivité** : Assurez-vous que PostgreSQL et MongoDB sont accessibles sur localhost

Pour arrêter les conteneurs Docker :

```bash
docker compose down
```

Pour arrêter les conteneurs **et supprimer les volumes** (données persistantes) :

```bash
docker compose down -v
```
