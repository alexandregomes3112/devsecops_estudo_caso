#!/bin/sh
# Token e Registro
# Defina REGISTRATION_TOKEN no ambiente antes de executar este script,
# ex: REGISTRATION_TOKEN=glrt-xxxx ./gitlab-runner.sh
# (obtenha o token em Admin Area > CI/CD > Runners no GitLab local)
: "${REGISTRATION_TOKEN:?defina a variavel de ambiente REGISTRATION_TOKEN}"
url="http://localhost:8929"

docker exec -it gitlab-runner gitlab-runner register \
  --non-interactive \
  --url ${url} \
  --token ${REGISTRATION_TOKEN}  \
  --executor "docker" \
  --docker-image "docker:24.0" \
  --docker-privileged \
  --docker-volumes "/var/run/docker.sock:/var/run/docker.sock" \
  --docker-network-mode host
