#!/usr/bin/env bash
set -euo pipefail

version="${1:?A semantic version is required}"
if [[ ! "$version" =~ ^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$ ]]; then
  echo "Invalid stable semantic version: $version" >&2
  exit 1
fi
if [[ ! "${GITHUB_SHA:?GITHUB_SHA is required}" =~ ^[0-9a-f]{40}$ ]]; then
  echo "GITHUB_SHA must be a full lowercase commit SHA" >&2
  exit 1
fi

repository=$(printf '%s' "${GITHUB_REPOSITORY:?GITHUB_REPOSITORY is required}" | tr '[:upper:]' '[:lower:]')
prefix="${REGISTRY:?REGISTRY is required}/${repository}"

for application in frontend backend; do
  source_image="${prefix}/${application}:main-${GITHUB_SHA}"
  release_image="${prefix}/${application}:${version}"
  docker pull "$source_image"
  docker tag "$source_image" "$release_image"
done

for application in frontend backend; do
  docker push "${prefix}/${application}:${version}"
done
