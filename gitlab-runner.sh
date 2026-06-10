#!/bin/sh
# Token e Registro
registration_token="glrt-jBdixkoaxsJebZtqSZ6iVW86MQpwOjEKdDozCnU6MQ8.01.171jdetlu"
url="http://localhost:8929"

docker exec -it gitlab-runner gitlab-runner register \
  --non-interactive \
  --url ${url} \
  --token ${registration_token}  \
  --executor "docker" \
  --docker-image "docker:24.0" \
  --docker-privileged \
  --docker-volumes "/var/run/docker.sock:/var/run/docker.sock" \
  --docker-network-mode host
