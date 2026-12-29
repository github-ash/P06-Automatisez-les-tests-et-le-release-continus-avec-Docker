# Automatisation des tests et des builds Docker

Ce dépôt contient deux applications distinctes, leurs configurations Docker et un workflow GitHub Actions commun :

- [Olympic Participation Tracker](P6_Front_Angular/README.md) : interface Angular servie par Nginx.
- [Workshop Organizer Web API](P6_Back_Java/README.md) : API Spring Boot avec une base PostgreSQL.

## Prérequis

- Docker et Docker Compose pour exécuter les applications.
- Pour les tests locaux : Python 3, Node.js 24 et npm, JDK 21, ainsi que Chrome, Chromium ou Microsoft Edge.

Les deux applications sont des projets séparés : leurs fichiers Compose se lancent depuis leurs dossiers respectifs.

## Démarrer les applications

### Frontend

Depuis `P6_Front_Angular` :

```bash
docker compose up -d
```

Ouvrir [http://localhost](http://localhost). Pour arrêter le frontend : `docker compose down`.

### Backend

Depuis `P6_Back_Java`, définir un mot de passe PostgreSQL sans le sauvegarder dans le dépôt, puis démarrer les services. Exemple dans PowerShell :

```powershell
$env:POSTGRES_PASSWORD = Read-Host "Mot de passe PostgreSQL"
docker compose up -d
```

L'API répond à [http://localhost:8080](http://localhost:8080). PostgreSQL conserve ses données dans un volume Docker ; `docker compose down` arrête les services sans supprimer ce volume. Conserver le même mot de passe lors des redémarrages utilisant cette base.

## Tests

Installer d'abord les dépendances du frontend depuis `P6_Front_Angular` :

```bash
npm ci
```

Puis, depuis la racine du dépôt :

```bash
python run-tests.py
```

Le script exécute les tests des deux applications, signale les échecs et rassemble les rapports JUnit XML dans `test-results/frontend` et `test-results/backend`. Les anciens résultats sont supprimés au début d'une nouvelle exécution.

## Intégration continue

Le workflow [GitHub Actions](.github/workflows/ci.yml) est lancé lors d'un push, d'une pull request ou manuellement. Il exécute les tests et publie leurs rapports dans le résumé du job ainsi qu'en artefact.

Après réussite des tests, les pushs de branches et les lancements manuels sur une branche construisent et vérifient les deux images Docker avant leur publication dans GitHub Container Registry :

- `ghcr.io/<proprietaire>/<depot>/frontend:<branche>-<sha>`
- `ghcr.io/<proprietaire>/<depot>/backend:<branche>-<sha>`

Le nom de branche est normalisé pour former un tag Docker valide ; le SHA est celui du commit. Les pull requests ne publient pas d'images. L'accès aux images dépend des permissions configurées sur les packages GitHub.

## Versions et releases

Les deux applications partagent une même version. Après réussite des tests et des builds sur `main`, semantic-release analyse les commits depuis la dernière version. Si nécessaire, il met à jour les versions du frontend et du backend, alimente `CHANGELOG.md`, crée un tag Git et publie une release GitHub.

Les images de `main` déjà vérifiées reçoivent également le tag de version, par exemple `frontend:1.0.0` et `backend:1.0.0`. Elles correspondent au commit testé ; le commit de release ajoute ensuite uniquement les mises à jour de version et le changelog.

Utiliser des [Conventional Commits](https://www.conventionalcommits.org/fr/v1.0.0/) pour les prochains changements :

- `fix: corriger ...` déclenche une version corrective.
- `feat: ajouter ...` déclenche une version mineure.
- `feat!: modifier ...` ou un pied de message `BREAKING CHANGE:` déclenche une version majeure.

Un lancement manuel sur `main` peut relancer le workflow. Sans commit nécessitant une version, aucune release n'est créée. Le workflow utilise `GITHUB_TOKEN` avec les permissions d'écriture sur le contenu et les packages ; une éventuelle protection de branche doit autoriser son commit de release.
