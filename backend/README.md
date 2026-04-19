# INF7225 – Gestion des données dans les organisations

## Projet : Analyse de performance SQL vs MongoDB (Indexation)

### Description du projet

Ce projet a pour objectif de comparer les performances d’une base de données **relationnelle (PostgreSQL)** et d’une base **NoSQL (MongoDB)** en mettant l’accent sur **l’impact de l’indexation**.

L’étude repose sur une approche expérimentale :
- génération de données synthétiques
- exécution de requêtes
- comparaison des performances **avec et sans index**

### Objectifs

- Évaluer l’impact des index sur les performances
- Comparer SQL vs NoSQL sur des requêtes similaires
- Mesurer les temps d’exécution pour différents types de requêtes
- Identifier les cas où l’indexation est la plus efficace

### Architecture du projet

Le projet utilise :

- **PostgreSQL** → base relationnelle
- **MongoDB** → base NoSQL
- **Python** → scripts de génération et de benchmark
- **Docker** → environnement d’exécution

### Prérequis

- Docker Desktop
- Python 3.12 (recommandé)
- pip

### Installation et exécution

1. **Démarrer les bases de données** :
   ```bash
   cd backend
   docker compose up -d
   ```

2. **Installer les dépendances Python** :
   ```bash
   pip install -r requirements.txt
   ```

3. **Générer les données synthétiques** :
   ```bash
   python generate_data_index.py
   ```
    ou
   ```bash
   python seed_data_RPS.py
   ```
4. **Lancer les benchmarks** :
   ```bash
   python benchmark_index.py
   ```
    ou
   ```bash
   python benchmark_RPS.py
   ```
Les résultats des benchmarks seront affichés dans la console, comparant les performances avec et sans index pour PostgreSQL et MongoDB.

### Arrêter les services

Pour arrêter les conteneurs Docker :

```bash
docker compose down
```

Pour arrêter les conteneurs **et supprimer les volumes** (données persistantes) :

```bash
docker compose down -v
```

⚠️ **Attention** : L'option `-v` supprime les données des bases de données. Utilisez-la uniquement si vous souhaitez réinitialiser complètement l'environnement.

### Structure du projet

- `backend/` : Contient tous les scripts Python, le docker-compose, et les fichiers de configuration.
  - `generate_data.py` : Génère et insère des données dans les deux bases.
  - `benchmark.py` : Exécute les requêtes de test et mesure les performances.
  - `requirements.txt` : Dépendances Python.
  - `docker-compose.yml` : Configuration Docker pour PostgreSQL et MongoDB.
  - `README.md` : Documentation détaillée du backend.
