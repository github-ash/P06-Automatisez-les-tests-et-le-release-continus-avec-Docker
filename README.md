# Olympic Participation Tracker et Workshop Organizer

Ce dépôt regroupe deux applications de domaines différents et les outils ajoutés pour les construire, les tester et publier leurs versions :

- **Olympic Participation Tracker** : frontend Angular destiné à visualiser des données de participation aux Jeux olympiques, servi par Nginx.
- **Workshop Organizer Web API** : backend Java/Spring Boot utilisant une base PostgreSQL.
- **CI/CD** : tests unifiés, images Docker publiées sur GitHub Container Registry (GHCR) et releases automatisées avec semantic-release.

> Une liaison pédagogique permet au frontend de vérifier si l'API répond. Les données olympiques restent locales dans `P6_Front_Angular/src/assets/mock/olympic.json` : elles ne proviennent pas de l'API d'ateliers. La spécification OpenAPI décrit d'autres endpoints métier dont l'implémentation n'est pas présente dans ce projet.

Les documentations d'origine restent disponibles : [frontend](P6_Front_Angular/README.md) et [backend](P6_Back_Java/README.md).

## Sommaire

1. [Organisation](#organisation)
2. [Prérequis et installation](#prérequis-et-installation)
3. [Démarrer les applications avec Docker](#démarrer-les-applications-avec-docker)
4. [Tester la liaison entre les applications](#tester-la-liaison-entre-les-applications)
5. [Développement sans Docker](#développement-sans-docker)
6. [Exécuter les tests](#exécuter-les-tests)
7. [GitHub Actions et images Docker](#github-actions-et-images-docker)
8. [Versions et releases](#versions-et-releases)
9. [Dépannage](#dépannage)

## Organisation

| Chemin | Rôle |
| --- | --- |
| [`P6_Front_Angular/`](P6_Front_Angular/) | Application Angular, configuration Nginx et Docker Compose. |
| [`P6_Back_Java/`](P6_Back_Java/) | API Spring Boot, configuration Gradle, PostgreSQL et Docker Compose. |
| [`run-tests.py`](run-tests.py) | Script unifié pour les tests des deux applications. |
| [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | Workflow GitHub Actions : tests, builds Docker et release. |
| [`.github/scripts/`](.github/scripts/) | Scripts de synchronisation des versions et de publication des tags d'images. |
| [`.github/tests/`](.github/tests/) | Tests des scripts de release. |
| [`.releaserc.json`](.releaserc.json) | Configuration de semantic-release et de ses plugins. |
| [`CHANGELOG.md`](CHANGELOG.md) | Historique des versions généré par semantic-release. |
| `test-results/` | Rapports JUnit XML générés localement ; ce dossier n'est pas versionné. |

### Technologies principales

| Composant | Technologies du projet |
| --- | --- |
| Frontend | Angular 20.3, npm, Nginx 1.27. |
| Backend | Java 21, Spring Boot 3.2.4, Gradle Wrapper 8.7, PostgreSQL 13. |
| Automatisation | Python 3, GitHub Actions, Docker, semantic-release. |

Le README d'origine du frontend mentionne Angular 14 ; les dépendances actuelles du projet utilisent Angular 20.

## Prérequis et installation

### 1. Récupérer le projet

Installer [Git](https://git-scm.com/downloads), puis cloner le dépôt dans un terminal :

```bash
git clone https://github.com/github-ash/P06-Automatisez-les-tests-et-le-release-continus-avec-Docker.git
cd P06-Automatisez-les-tests-et-le-release-continus-avec-Docker
```

Les exemples ci-dessous utilisent principalement PowerShell sous Windows. Exécuter chaque commande depuis le dossier indiqué.

### 2. Pour démarrer les applications avec Docker

Installer [Docker Desktop](https://www.docker.com/products/docker-desktop/) ou Docker Engine avec le plugin Docker Compose. Démarrer le moteur Docker ; sous Windows, utiliser le moteur de conteneurs Linux.

Vérifier l'installation :

```powershell
docker --version
docker compose version
docker info
```

Les images de build téléchargent leurs dépendances lors de la première construction : une connexion Internet est nécessaire. Les ports locaux **80** et **8080** doivent être disponibles.

### 3. Pour développer ou lancer les tests localement

Installer et rendre accessibles dans le `PATH` :

- [Node.js 24 et npm](https://nodejs.org/) ; le workflow utilise Node.js 24. Le Dockerfile frontend utilise Node.js 20.
- Un [JDK 21](https://adoptium.net/temurin/releases/) ; le projet utilise son Gradle Wrapper, donc aucune installation globale de Gradle n'est nécessaire.
- [Python 3](https://www.python.org/downloads/) pour le script de tests et les scripts de release.
- Chrome, Chromium ou Microsoft Edge pour les tests Angular avec Karma. Si le navigateur n'est pas détecté, définir `CHROME_BIN` avec son chemin.

Vérifier les versions :

```powershell
node --version
npm --version
java -version
javac -version
python --version
```

Si une autre version de Java est utilisée, adapter le chemin du JDK installé dans PowerShell, puis vérifier à nouveau `java -version` :

```powershell
$env:JAVA_HOME = "C:\chemin\vers\jdk-21"
$env:Path = "$env:JAVA_HOME\bin;$env:Path"
```

Ces variables ne sont définies que pour le terminal courant. Pour installer les dépendances Angular, depuis la racine du dépôt :

```powershell
cd P6_Front_Angular
npm ci
cd ..
```

## Démarrer les applications avec Docker

Les fichiers Compose sont séparés : lancer chaque commande dans le dossier du projet concerné. Le premier démarrage construit et télécharge les images nécessaires.

### Frontend Angular

Depuis la racine :

```powershell
cd P6_Front_Angular
docker compose up -d --build
docker compose ps
```

Ouvrir [http://localhost](http://localhost). Le frontend reste utilisable même si le backend n'est pas lancé : il signale alors que l'API est indisponible. Pour consulter les logs : `docker compose logs -f app`.

Le [Dockerfile frontend](P6_Front_Angular/Dockerfile) utilise une première étape Node.js pour installer les dépendances et construire Angular, puis une image Nginx pour servir les fichiers produits dans `dist/olympic-games-starter/browser`. Le [fichier Nginx](P6_Front_Angular/nginx/nginx.conf) gère également le retour vers `index.html` pour les routes Angular.

Pour arrêter le frontend :

```powershell
docker compose down
cd ..
```

### Backend Spring Boot et PostgreSQL

Depuis la racine, choisir un mot de passe PostgreSQL et le conserver hors du dépôt :

```powershell
cd P6_Back_Java
$env:POSTGRES_PASSWORD = Read-Host "Choisissez le mot de passe PostgreSQL"
docker compose up -d --build
docker compose ps
```

La saisie avec `Read-Host` est visible à l'écran. Ne pas enregistrer le mot de passe dans le dépôt.

Ouvrir [http://localhost:8080](http://localhost:8080) : une application démarrée répond `{"status":"UP"}`. La spécification OpenAPI est accessible sur [http://localhost:8080/openapi.yaml](http://localhost:8080/openapi.yaml).

Pour consulter les logs : `docker compose logs -f app db`. Pour arrêter les services sans supprimer les données :

```powershell
docker compose down
cd ..
```

Le [Dockerfile backend](P6_Back_Java/Dockerfile) compile et teste le projet avec Gradle et un JDK Temurin 21, construit un WAR exécutable, puis le lance avec une image Temurin JRE 21. Compose attend que PostgreSQL soit prêt grâce à son healthcheck avant de démarrer le backend. Les deux fichiers `.dockerignore` limitent les fichiers envoyés lors des builds.

La base est conservée dans le volume Docker `postgres_data`. **Garder le même mot de passe, utilisateur et nom de base pour un volume existant** : modifier les variables ne change pas automatiquement ceux déjà enregistrés dans PostgreSQL. Dans un nouveau terminal, redéfinir le mot de passe avant d'utiliser Compose. Ne pas supprimer le volume si ses données doivent être conservées.

Les variables utilisées par Compose sont :

| Variable | Rôle | Valeur par défaut |
| --- | --- | --- |
| `POSTGRES_PASSWORD` | Mot de passe partagé par PostgreSQL et Spring Boot. | Aucune : à définir avant le lancement. |
| `POSTGRES_USER` | Nom de l'utilisateur PostgreSQL. | `workshops_user` |
| `POSTGRES_DB` | Nom de la base PostgreSQL. | `workshopsdb` |

Compose transmet ces valeurs au backend via `SPRING_DATASOURCE_URL`, `SPRING_DATASOURCE_USERNAME` et `SPRING_DATASOURCE_PASSWORD`. Le port PostgreSQL n'est pas publié sur l'hôte par le fichier Compose actuel. Le fichier SQL dans `P6_Back_Java/db/` n'est pas automatiquement exécuté par Compose.

## Tester la liaison entre les applications

Cette liaison est un **exemple pédagogique**, ajouté à deux projets qui ne traitent pas du même sujet :

1. Démarrer le backend et PostgreSQL, puis le frontend avec les commandes Docker ci-dessus.
2. Ouvrir [http://localhost](http://localhost) et chercher **Connexion à l'API d'ateliers**.
3. Le message **API connectée : réponse UP reçue** confirme que le navigateur a reçu la réponse de l'API. Si le backend n'est pas accessible, un message d'indisponibilité apparaît ; le bouton **Vérifier la connexion** permet de réessayer.
4. La réponse de l'API peut aussi être consultée directement sur [http://localhost:8080](http://localhost:8080). La vérification ne modifie aucune donnée.

Les données olympiques affichées proviennent toujours du fichier local du frontend. La réponse `UP` confirme uniquement que l'endpoint répond : ce n'est pas un test complet des fonctionnalités métier ni une vérification directe de la base de données.

### Comment fonctionne le code ajouté

1. Dans [`home.component.ts`](P6_Front_Angular/src/app/pages/home/home.component.ts), Angular utilise `HttpClient` pour envoyer un `GET` à l'API à l'ouverture de la page ou au clic sur le bouton. Il affiche un état de vérification, puis accepte uniquement une réponse contenant `"status": "UP"`. Une erreur réseau, une réponse inattendue ou un délai dépassé après cinq secondes est signalé à l'utilisateur.
2. Le message et le bouton sont définis dans [`home.component.html`](P6_Front_Angular/src/app/pages/home/home.component.html). Les résultats olympiques continuent de fonctionner indépendamment de l'état de l'API.
3. L'adresse locale de l'API est définie par `workshopStatusUrl` dans [`environment.ts`](P6_Front_Angular/src/environments/environment.ts) pour le développement et [`environment.prod.ts`](P6_Front_Angular/src/environments/environment.prod.ts) pour le build Docker : `http://localhost:8080/`.
4. Dans [`StatusController.java`](P6_Back_Java/src/main/java/fr/oc/devops/backend/StatusController.java), l'annotation `@CrossOrigin` autorise le navigateur à lire cette réponse depuis `http://localhost` et `http://localhost:4200`. Cette autorisation concerne l'endpoint d'état ; les autres origines ne sont pas autorisées.
5. Les tests de [`home.component.spec.ts`](P6_Front_Angular/src/app/pages/home/home.component.spec.ts) vérifient les réponses positives, les erreurs, la nouvelle tentative et les statuts inattendus. Ceux de [`StatusControllerTest.java`](P6_Back_Java/src/test/java/fr/oc/devops/backend/StatusControllerTest.java) vérifient notamment les origines CORS autorisées et refusées.

La liaison est configurée pour un **navigateur sur le même poste** que les deux applications. Pour un déploiement sur un autre domaine ou en HTTPS, il faut adapter l'adresse de l'API au build frontend et les origines CORS du backend, puis reconstruire les images. `localhost` dans le navigateur désigne toujours la machine de l'utilisateur ; ne pas utiliser cette configuration telle quelle pour un accès distant.

## Développement sans Docker

### Frontend

Après `npm ci`, depuis `P6_Front_Angular` :

```powershell
npm start
```

Ouvrir [http://localhost:4200](http://localhost:4200). Autres commandes disponibles :

```powershell
npm run build
npm test
npm pack
```

Le build de production est généré dans `dist/olympic-games-starter/browser`. `npm pack` crée un paquet npm distribuable.

### Backend

Depuis `P6_Back_Java`, avec le JDK 21 :

```powershell
.\gradlew.bat clean compileJava
.\gradlew.bat clean test
.\gradlew.bat bootWar
```

Sur Linux ou macOS, remplacer `.\gradlew.bat` par `./gradlew`. Le WAR exécutable est produit dans `build/libs/`.

Pour lancer le backend localement avec `.\gradlew.bat bootRun`, il faut une base PostgreSQL accessible depuis la machine. Par défaut, l'application utilise `localhost:5432`, la base `workshopsdb` et l'utilisateur `workshops_user`. Définir `SPRING_DATASOURCE_PASSWORD` et, si nécessaire, `SPRING_DATASOURCE_URL` et `SPRING_DATASOURCE_USERNAME` dans le terminal. La base du Compose backend n'étant pas exposée sur l'hôte par défaut, elle n'est pas directement accessible à ce `bootRun` local.

## Exécuter les tests

### Tests unifiés

Après installation des dépendances Angular et des prérequis locaux, lancer depuis la racine :

```powershell
python run-tests.py
```

Le script :

1. Détecte le frontend npm et le backend Gradle, puis vérifie leurs prérequis.
2. Nettoie les anciens rapports et lance `npm test` puis `gradlew clean test`.
3. Rassemble les rapports JUnit XML dans `test-results/frontend/` et `test-results/backend/`.
4. Retourne `0` si les deux suites réussissent, `1` si une suite échoue ou ne produit pas de rapport, et `2` si un prérequis manque.

Les tests backend génèrent aussi leurs rapports Gradle dans `P6_Back_Java/build/test-results/test/`. Le script peut utiliser le navigateur indiqué par `CHROME_BIN`.

### Tests des scripts de release

Depuis la racine, avec Python, npm et Bash disponibles :

```powershell
python -m unittest discover -s .github/tests -p "test_*.py" -v
```

Ces tests vérifient notamment la synchronisation des versions et le retagage des images à l'aide d'un faux exécutable Docker : ils ne publient pas d'images.

## GitHub Actions et images Docker

Le workflow commenté [`.github/workflows/ci.yml`](.github/workflows/ci.yml) se déclenche sur un push, une pull request ou manuellement depuis l'onglet **Actions** de GitHub :

1. **`test`** installe les outils nécessaires, lance les tests des scripts de release et les tests unifiés, puis publie les rapports JUnit dans le résumé du job et comme artefact.
2. **`build`** attend la réussite des tests. Pour chaque application, il construit l'image Docker, vérifie son démarrage et la publie sur GHCR avec le nom de branche et le SHA du commit. Le frontend est vérifié via HTTP ; le backend est vérifié avec un PostgreSQL temporaire.
3. **`release`** attend les tests et les deux builds. Sur `main`, il lance semantic-release si les commits justifient une nouvelle version.

Les pull requests exécutent les tests mais ne publient pas d'images. Les dépendances npm et Gradle ainsi que les couches Docker utilisent des caches dans la CI.

Format des images :

```text
ghcr.io/github-ash/p06-automatisez-les-tests-et-le-release-continus-avec-docker/frontend:<branche>-<sha>
ghcr.io/github-ash/p06-automatisez-les-tests-et-le-release-continus-avec-docker/backend:<branche>-<sha>
```

Les noms de branches sont normalisés pour former des tags Docker valides. Une release ajoute aussi un tag de version, par exemple `1.0.0`. L'accès aux images dépend de la visibilité et des permissions des packages GHCR ; une authentification Docker peut être nécessaire pour les images privées.

### Publication GitLab optionnelle

Les projets conservent aussi leur configuration historique pour une publication manuelle de paquets vers GitLab. Cette publication est distincte du workflow actuel, qui publie les **images Docker sur GHCR** :

- **Frontend** : adapter le scope du paquet npm à son groupe GitLab et configurer le registre npm du projet, puis définir `GITLAB_PROJECT_ID` et `GITLAB_TOKEN` et lancer `npm publish` depuis `P6_Front_Angular`. Voir l'[exemple de configuration npm](P6_Front_Angular/README.md#publishing-to-gitlab-registry).
- **Backend** : définir `GITLAB_PROJECT_ID`, `GITLAB_TOKEN_NAME` et `GITLAB_TOKEN`, puis lancer `.\gradlew.bat publish` depuis `P6_Back_Java` (`./gradlew publish` sur Linux ou macOS).

Ces commandes nécessitent un projet GitLab et un jeton disposant des droits adaptés. Ne jamais enregistrer les jetons dans les fichiers versionnés.

## Versions et releases

Les deux applications partagent une **version commune**. Après un push sur `main` et la réussite des tests et builds, semantic-release analyse les commits depuis la dernière release :

- `fix: corriger ...` déclenche une version corrective.
- `feat: ajouter ...` déclenche une version mineure.
- `feat!: modifier ...` ou un pied de message `BREAKING CHANGE:` déclenche une version majeure.
- Un commit ne correspondant pas à une règle de release ne crée pas nécessairement de version.

Les changements nécessitant une release mettent à jour la version Gradle du backend, les versions du `package.json` et du `package-lock.json` du frontend, et le [changelog](CHANGELOG.md). Le workflow crée ensuite un commit de release, un tag Git et une release GitHub avec les notes générées.

Les deux images `main-<sha>` déjà vérifiées reçoivent le même tag sémantique. Elles correspondent au commit testé ; le commit de release ajoute ensuite les mises à jour de version et le changelog.

La première release commune est [v1.0.0](https://github.com/github-ash/P06-Automatisez-les-tests-et-le-release-continus-avec-Docker/releases/tag/v1.0.0). Le workflow peut être lancé manuellement sur `main` ; sans nouveau commit nécessitant une release, aucune version supplémentaire n'est créée.

Le job utilise le `GITHUB_TOKEN` fourni par GitHub avec les permissions `contents: write` et `packages: write`. Les paramètres du dépôt et une éventuelle protection de branche doivent autoriser la création du commit, du tag, de la release et des packages. Voir la documentation [Conventional Commits](https://www.conventionalcommits.org/fr/v1.0.0/).

## Dépannage

- **Docker inaccessible** : démarrer Docker Desktop ou le moteur Docker, puis relancer `docker info`.
- **Port 80 ou 8080 déjà utilisé** : libérer le port concerné ou adapter le mapping Compose avant le démarrage.
- **`POSTGRES_PASSWORD` manquant** : redéfinir la variable dans le terminal courant avant toute commande Compose du backend.
- **Échec d'authentification PostgreSQL** : vérifier que le mot de passe correspond à celui utilisé lors de la création du volume existant.
- **API indiquée comme indisponible dans le frontend** : vérifier que le backend répond sur `http://localhost:8080/`, utiliser `http://localhost` ou `http://localhost:4200` pour le frontend, puis cliquer sur **Vérifier la connexion**. Ces origines doivent correspondre à celles autorisées par le backend.
- **Java incompatible** : vérifier `java -version` et `javac -version`, puis sélectionner le JDK 21 dans `JAVA_HOME` et le `PATH`.
- **Navigateur Karma introuvable** : installer Chrome, Chromium ou Edge, ou définir `CHROME_BIN` avec le chemin de son exécutable.
- **Dépendances frontend absentes** : lancer `npm ci` dans `P6_Front_Angular`, puis relancer les tests.
- **Workflow ou publication en échec** : consulter les logs du job dans l'onglet **Actions** et vérifier les permissions du dépôt et des packages GHCR.
