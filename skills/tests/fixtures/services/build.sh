#!/bin/sh
# One command builds the image of every service in scope, as a build of several modules does.
# It stops at the first image that fails.
set -eu
for service in owners vets; do
  docker build --quiet --build-arg "SERVICE=$service" --tag "$ESZ_REGISTRY/$service:$ESZ_TAG" . > /dev/null
  echo "built $service"
done
