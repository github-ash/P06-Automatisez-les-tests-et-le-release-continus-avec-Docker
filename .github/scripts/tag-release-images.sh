#!/usr/bin/env bash
# Exécute ce script avec Bash et arrête le traitement en cas d'erreur.
# Signale aussi les variables non définies et les erreurs dans les pipelines.
set -euo pipefail

# Récupère la version passée en premier argument et échoue si elle est absente.
version="${1:?A semantic version is required}"
# Accepte uniquement une version stable majeure.mineure.correctif, sans zéro initial.
if [[ ! "$version" =~ ^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$ ]]; then
  # Affiche le message d'erreur sur la sortie d'erreur.
  echo "Invalid stable semantic version: $version" >&2
  # Termine le script avec un code d'échec.
  exit 1
# Termine la vérification de la version.
fi
# Vérifie que le SHA GitHub existe et contient 40 caractères hexadécimaux minuscules.
if [[ ! "${GITHUB_SHA:?GITHUB_SHA is required}" =~ ^[0-9a-f]{40}$ ]]; then
  # Explique que le SHA doit être complet et en minuscules.
  echo "GITHUB_SHA must be a full lowercase commit SHA" >&2
  # Termine le script avec un code d'échec.
  exit 1
# Termine la vérification du SHA.
fi

# Récupère le dépôt GitHub et met son nom en minuscules pour le registre Docker.
repository=$(printf '%s' "${GITHUB_REPOSITORY:?GITHUB_REPOSITORY is required}" | tr '[:upper:]' '[:lower:]')
# Construit le préfixe commun des images à partir du registre et du dépôt.
prefix="${REGISTRY:?REGISTRY is required}/${repository}"

# Prépare successivement les images du frontend et du backend.
for application in frontend backend; do
  # Désigne l'image déjà construite et vérifiée pour le commit sur main.
  source_image="${prefix}/${application}:main-${GITHUB_SHA}"
  # Désigne la même image avec la version sémantique comme tag.
  release_image="${prefix}/${application}:${version}"
  # Télécharge l'image existante depuis le registre.
  docker pull "$source_image"
  # Ajoute localement le tag de version à l'image téléchargée.
  docker tag "$source_image" "$release_image"
# Termine la préparation des deux images avant toute publication.
done

# Publie ensuite les images versionnées des deux applications.
for application in frontend backend; do
  # Envoie le tag de version de l'application courante vers le registre.
  docker push "${prefix}/${application}:${version}"
# Termine la publication des images.
done
