#!/usr/bin/env bash
# Gera eventos de login (sucesso e falha) na aplicacao para popular o
# dashboard "Acessos de Login - Task Manager" e disparar o alerta de
# forca bruta no Grafana (pasta "Security Alerts").
#
# Uso:
#   ./simulate-login-activity.sh
#
# Variaveis de ambiente opcionais:
#   TARGET_URL       URL base da aplicacao             (padrao: http://localhost:8080)
#   TEST_USER        usuario de teste                  (padrao: bruteforce_test)
#   TEST_PASS        senha do usuario de teste         (padrao: Senha@123)
#   FAIL_ATTEMPTS    qtd. de logins invalidos a enviar (padrao: 8, > 5 dispara o alerta)
#   SUCCESS_ATTEMPTS qtd. de logins validos a enviar   (padrao: 3)

set -euo pipefail

TARGET_URL="${TARGET_URL:-http://localhost:8080}"
TEST_USER="${TEST_USER:-bruteforce_test}"
TEST_PASS="${TEST_PASS:-Senha@123}"
FAIL_ATTEMPTS="${FAIL_ATTEMPTS:-8}"
SUCCESS_ATTEMPTS="${SUCCESS_ATTEMPTS:-3}"

COOKIES="$(mktemp)"
PAGE="$(mktemp)"
trap 'rm -f "$COOKIES" "$PAGE"' EXIT

# Extrai o token CSRF de um formulario (Flask-WTF), buscando a pagina informada.
fetch_csrf_token() {
  curl -fsS -c "$COOKIES" -b "$COOKIES" "$TARGET_URL$1" -o "$PAGE"
  grep -oP 'name="csrf_token" type="hidden" value="\K[^"]+' "$PAGE"
}

post_login() {
  local user="$1" pass="$2" csrf
  csrf="$(fetch_csrf_token /login)"
  curl -fsS -b "$COOKIES" -c "$COOKIES" \
    -d "csrf_token=${csrf}&username=${user}&password=${pass}&submit=Entrar" \
    "$TARGET_URL/login" -o /dev/null
}

echo "==> Verificando aplicacao em $TARGET_URL ..."
curl -fsS "$TARGET_URL/health" >/dev/null

echo "==> Garantindo usuario de teste '$TEST_USER'..."
csrf="$(fetch_csrf_token /register)"
curl -fsS -b "$COOKIES" -c "$COOKIES" \
  -d "csrf_token=${csrf}&username=${TEST_USER}&password=${TEST_PASS}&submit=Registrar" \
  "$TARGET_URL/register" -o /dev/null
# Se o usuario ja existir, /register apenas reexibe o formulario com um aviso;
# nesse caso seguimos normalmente usando as credenciais informadas acima.

echo "==> Disparando $FAIL_ATTEMPTS tentativas de login invalidas (AUTH_LOGIN_FAILURE)..."
for i in $(seq 1 "$FAIL_ATTEMPTS"); do
  post_login "$TEST_USER" "senha-errada-$i"
  echo "  tentativa invalida $i/$FAIL_ATTEMPTS"
done

echo "==> Disparando $SUCCESS_ATTEMPTS logins validos (AUTH_LOGIN_SUCCESS)..."
for i in $(seq 1 "$SUCCESS_ATTEMPTS"); do
  post_login "$TEST_USER" "$TEST_PASS"
  curl -fsS -b "$COOKIES" -c "$COOKIES" "$TARGET_URL/logout" -o /dev/null
  echo "  login valido $i/$SUCCESS_ATTEMPTS"
done

cat <<EOF

Concluido!

No Grafana (http://localhost:3000, admin/admin):
  - Dashboard "Acessos de Login - Task Manager" (pasta Security) deve mostrar
    $FAIL_ATTEMPTS falha(s) e $SUCCESS_ATTEMPTS sucesso(s) recentes, e o painel
    "Falhas de Login (ultimos 5 min)" deve ficar vermelho.
  - Em Alerting > Alert rules (pasta Security Alerts), a regra
    "Brute Force - Falhas de Login (task-manager)" deve transitar
    Normal -> Pending -> Firing em ate ~2 minutos.
EOF
