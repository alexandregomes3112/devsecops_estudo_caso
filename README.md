# 📝 Task Manager — Estudo de Caso DevSecOps

Aplicação web de gerenciamento de tarefas pessoais (**Python + Flask**),
desenvolvida como estudo de caso de **DevSecOps**: pipeline de CI/CD seguro
(SAST, SCA e DAST), deploy containerizado e observabilidade com alertas de
segurança em tempo real.

Todo o ambiente — aplicação, observabilidade e o próprio GitLab usado para
rodar o pipeline — sobe localmente via **Docker Compose**, permitindo
reproduzir o estudo de caso de ponta a ponta em qualquer máquina com Docker.

## 📑 Sumário

- [📝 Task Manager — Estudo de Caso DevSecOps](#-task-manager--estudo-de-caso-devsecops)
  - [📑 Sumário](#-sumário)
  - [🧭 Visão geral](#-visão-geral)
  - [🏗️ Arquitetura](#️-arquitetura)
  - [✅ Requisitos atendidos](#-requisitos-atendidos)
  - [🧰 Pré-requisitos](#-pré-requisitos)
    - [Windows (WSL2)](#windows-wsl2)
    - [Linux / macOS](#linux--macos)
  - [📁 Estrutura do projeto](#-estrutura-do-projeto)
  - [⚙️ Configuração (variáveis de ambiente)](#️-configuração-variáveis-de-ambiente)
  - [🚀 Executando a aplicação](#-executando-a-aplicação)
    - [Opção A — Stack completa via Docker Compose (recomendado)](#opção-a--stack-completa-via-docker-compose-recomendado)
    - [Opção B — Sem Docker (ambiente virtual Python)](#opção-b--sem-docker-ambiente-virtual-python)
    - [Testes automatizados](#testes-automatizados)
  - [🔁 CI/CD local com GitLab](#-cicd-local-com-gitlab)
    - [1. Subir o GitLab CE + Runner](#1-subir-o-gitlab-ce--runner)
    - [2. Criar o projeto e enviar o código](#2-criar-o-projeto-e-enviar-o-código)
    - [3. Registrar o GitLab Runner](#3-registrar-o-gitlab-runner)
    - [4. Pipeline (`.gitlab-ci.yml`)](#4-pipeline-gitlab-ciyml)
  - [📊 Observabilidade e alertas (Grafana + Loki + Prometheus)](#-observabilidade-e-alertas-grafana--loki--prometheus)
    - [Dashboard "Acessos de Login - Task Manager"](#dashboard-acessos-de-login---task-manager)
    - [Alerta de força bruta](#alerta-de-força-bruta)
    - [Canal de notificação (contact point)](#canal-de-notificação-contact-point)
    - [Simulando um ataque de força bruta](#simulando-um-ataque-de-força-bruta)
  - [🔒 Análise de segurança manual](#-análise-de-segurança-manual)
    - [SAST — Bandit](#sast--bandit)
    - [SCA — OWASP Dependency-Check](#sca--owasp-dependency-check)
    - [DAST — OWASP ZAP](#dast--owasp-zap)
  - [🌳 Estratégia de branches e versionamento](#-estratégia-de-branches-e-versionamento)
  - [🛠️ Operações comuns e troubleshooting](#️-operações-comuns-e-troubleshooting)
  - [🧹 Encerrando o ambiente](#-encerrando-o-ambiente)

---

## 🧭 Visão geral

A aplicação permite que usuários se cadastrem, façam login e gerenciem suas
próprias listas de tarefas (criar, concluir/reabrir, excluir e buscar por
palavra-chave). Toda ação relevante (login, logout, registro, CRUD de
tarefas) é registrada em log estruturado, enviado tanto para `stdout`
quanto via **syslog**.

Em torno da aplicação existe uma esteira completa de DevSecOps:

- **CI/CD** (GitLab CE + GitLab Runner, executando localmente em Docker)
  com build, testes automatizados, SAST, análise de dependências (SCA) e
  DAST em três ambientes (build/test, stage e produção).
- **Observabilidade** (Grafana + Loki + Promtail + Prometheus) com um
  dashboard de acessos de login e um alerta automático de possível
  **ataque de força bruta**.

---

## 🏗️ Arquitetura

```text
                         ┌────────────────────┐
   Usuário ────────────> │ app (Flask +       │
   :8080                 │ gunicorn, non-root)│
                         └──────────┬─────────┘
                       stdout       │ syslog UDP :1514
                  (docker logs)     ▼
                         ┌────────────────────┐
                         │      Promtail      │
                         └──────────┬─────────┘
                              push  │ :3100
                                    ▼
                         ┌────────────────────┐        ┌──────────────┐
                         │        Loki        │<────── │  Prometheus  │
                         └──────────┬─────────┘ scrape │    :9090     │
                                    │ datasource       |       :9090  |
                                    ▼                  └──────────────┘
                         ┌────────────────────┐
                         │      Grafana       │  :3000
                         │ dashboard "Acessos │
                         │ de Login" + alerta │
                         │ de força bruta     │
                         └────────────────────┘

   ┌─────────────────────────────────────────────────────────┐
   │  GitLab CE (:8929) + GitLab Runner (Docker executor)    │
   │  Pipeline: build → test → sast → dependency-check →     │
   │  dast → deploy-stage → dast-stage → deploy-prod         │
   │  (compartilha a rede "devsecops" com a stack acima)     │
   └─────────────────────────────────────────────────────────┘
```

Todos os serviços compartilham a rede Docker `devsecops`, o que permite que
os jobs do pipeline (rodando via Docker-out-of-Docker no Runner) acessem os
containers da aplicação e da stack de observabilidade pelo nome.

---

## ✅ Requisitos atendidos

- **Autenticação obrigatória** (`@login_required`) com senhas em hash
  (Werkzeug `generate_password_hash`).
- **CRUD de tarefas** por usuário + busca por palavra-chave.
- **Logs de todas as atividades** (login com sucesso/falha, logout,
  registro, criação/edição/remoção de tarefas) via `stdout` e **syslog**.
- **Headers de segurança** (CSP, `X-Frame-Options`, `X-Content-Type-Options`,
  `Referrer-Policy`, `Permissions-Policy`) e mascaramento do header `Server`.
- **Execução em container Docker** com usuário não-root e healthcheck.
- **Pipeline CI/CD** (GitLab) com:
  - **SAST** — [Bandit](https://bandit.readthedocs.io/)
  - **SCA** — [OWASP Dependency-Check](https://owasp.org/www-project-dependency-check/)
  - **DAST** — [OWASP ZAP](https://www.zaproxy.org/) (baseline scan)
  - Deploy automático em **stage** e manual em **produção**
- **Observabilidade pós-implantação**: dashboard de acessos de login
  (sucesso vs. falha) e **alerta de força bruta** (Grafana + Loki).

---

## 🧰 Pré-requisitos

| Requisito | Versão recomendada | Observação |
|---|---|---|
| Docker Engine | 24+ | com Docker Compose v2 (`docker compose`) |
| Git | qualquer recente | para clonar o repositório e gerenciar branches |
| RAM disponível | 8 GB+ | o GitLab CE sozinho recomenda ~4 GB |
| Portas livres | 8080, 3000, 9090, 3100, 1514/udp, 8929, 2224 | ver tabela de serviços abaixo |

### Windows (WSL2)

1. Instalar o WSL2:
   ```powershell
   wsl --install -d Ubuntu
   ```
2. Instalar o **Docker Desktop** e habilitar a integração com o WSL2 em
   *Settings → Resources → WSL Integration*.
3. Validar dentro do Ubuntu (WSL2):
   ```bash
   docker --version
   docker compose version
   ```

### Linux / macOS

Instale o [Docker Engine](https://docs.docker.com/engine/install/) (ou
Docker Desktop) com o plugin Compose v2 e siga normalmente a partir da
seção [Executando a aplicação](#-executando-a-aplicação).

> ⚠️ **Importante sobre o nome da pasta do projeto**: o pipeline de CI/CD
> define `COMPOSE_PROJECT_NAME: "task-manager-using-flask"` para que os jobs
> de deploy reconheçam os containers/rede já existentes no host. O Docker
> Compose deriva esse nome automaticamente do **nome da pasta** (em
> minúsculas). Mantenha o repositório em uma pasta chamada
> `Task-Manager-using-Flask` — ou ajuste a variável `COMPOSE_PROJECT_NAME`
> em `.gitlab-ci.yml` caso use outro nome.

---

## 📁 Estrutura do projeto

```text
.
├── app/
│   ├── __init__.py           # App factory: config, headers de segurança, logging
│   ├── auth.py               # Login / Registro / Logout (logs AUTH_*)
│   ├── routes.py             # CRUD de tarefas (logs TASK_*)
│   ├── models.py             # Modelos SQLAlchemy (User, Task)
│   ├── logging_config.py     # Handlers de log (stdout + syslog)
│   └── templates/            # Templates Jinja2 (login, tarefas, erros)
├── tests/                    # Testes automatizados (pytest)
├── grafana/provisioning/
│   ├── datasources/loki.yml  # Datasource Loki
│   ├── dashboards/           # Dashboard "Acessos de Login" + provider
│   └── alerting/             # Regra de alerta de força bruta + contact point
├── Dockerfile                # Imagem da aplicação (gunicorn, non-root)
├── gunicorn.conf.py          # Mascara o header "Server"
├── docker-compose.yml        # app + Loki + Promtail + Prometheus + Grafana (+ ZAP)
├── docker-compose.gitlab.yml # GitLab CE + GitLab Runner (CI/CD local)
├── gitlab-runner.sh          # Registra o Runner no GitLab local
├── simulate-login-activity.sh # Gera logins de sucesso/falha p/ Grafana
├── loki-config.yml / promtail-config.yml / prometheus.yml
├── .gitlab-ci.yml            # Pipeline de CI/CD
└── requirements.txt
```

---

## ⚙️ Configuração (variáveis de ambiente)

As variáveis abaixo já vêm com valores padrão no `docker-compose.yml`,
adequados para uso local/estudo. **Altere `SECRET_KEY` antes de qualquer uso
real.**

| Variável | Padrão | Descrição |
|---|---|---|
| `SECRET_KEY` | `supersecret-change-me` | Chave usada para sessão e CSRF |
| `DATABASE_URL` | `sqlite:////data/tasks.db` | URI do banco (SQLAlchemy) |
| `FLASK_DEBUG` | `false` | Ativa o modo debug do Flask (não usar em produção) |
| `SYSLOG_HOST` | `promtail` | Host que recebe logs via syslog |
| `SYSLOG_PORT` | `1514` | Porta UDP do receptor syslog (Promtail) |
| `SESSION_COOKIE_SECURE` | `false` | Defina `true` quando servir via HTTPS |

---

## 🚀 Executando a aplicação

### Opção A — Stack completa via Docker Compose (recomendado)

```bash
git clone <url-do-repositorio> Task-Manager-using-Flask
cd Task-Manager-using-Flask
docker compose up -d --build
```

Isso sobe a aplicação **e** toda a stack de observabilidade
(Loki, Promtail, Prometheus, Grafana).

| Serviço | URL | Credenciais | Descrição |
|---|---|---|---|
| Aplicação | http://localhost:8080 | crie em `/register` | Task Manager |
| Healthcheck | http://localhost:8080/health | — | retorna `{"status": "ok"}` |
| Grafana | http://localhost:3000 | `admin` / `admin` | Dashboards e alertas |
| Prometheus | http://localhost:9090 | — | Métricas (scrape de Loki/Prometheus) |
| Loki (API) | http://localhost:3100 | — | Backend de logs (consumido pelo Grafana) |

Acompanhe os logs com:

```bash
docker compose logs -f app
```

### Opção B — Sem Docker (ambiente virtual Python)

Útil para desenvolvimento rápido (sem observabilidade):

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Banco SQLite local em vez de /data/tasks.db
export DATABASE_URL="sqlite:///$(pwd)/tasks.db"
export SECRET_KEY="dev-secret"

python run.py
# Acesse http://localhost:8080
```

### Testes automatizados

```bash
# localmente (com o venv ativo)
pytest -v

# ou dentro do container, sem precisar de um venv local
docker compose run --rm app pytest -v
```

---

## 🔁 CI/CD local com GitLab

O pipeline de CI/CD roda em uma instância **local** do GitLab CE com um
GitLab Runner próprio (executor Docker), definidos em
`docker-compose.gitlab.yml`.

### 1. Subir o GitLab CE + Runner

Suba a stack principal **junto** com o GitLab (combine os dois arquivos de
compose):

```bash
docker compose -f docker-compose.yml -f docker-compose.gitlab.yml up -d --build
```

A primeira inicialização do GitLab CE leva alguns minutos. Acompanhe até
aparecer `gitlab Reconfigured!`:

```bash
docker compose -f docker-compose.yml -f docker-compose.gitlab.yml logs -f gitlab
```

Acesse **http://localhost:8929** quando o serviço responder.

Credenciais iniciais: usuário `root` e senha gerada automaticamente
(válida por 24h):

```bash
docker exec -it gitlab grep 'Password:' /etc/gitlab/initial_root_password
```

> Se a senha já tiver expirado, redefina-a com:
> `docker exec -it gitlab gitlab-rake "gitlab:password:reset[root]"`

### 2. Criar o projeto e enviar o código

1. No GitLab, crie um **projeto em branco** (ex.: `task-manager`) no
   namespace `root`, **sem** inicializar com README.
2. Adicione o repositório local como remoto e envie todas as branches e
   tags:

   ```bash
   git remote add gitlab-local http://localhost:8929/root/task-manager.git
   git push gitlab-local --all
   git push gitlab-local --tags
   ```

   Em pushes via HTTP, use o usuário `root` e a senha (ou um
   [Personal Access Token](http://localhost:8929/-/user_settings/personal_access_tokens)
   com escopo `write_repository`) quando solicitado.

### 3. Registrar o GitLab Runner

1. No GitLab: **Admin Area → CI/CD → Runners → "New instance runner"**.
2. Crie o runner (tags são opcionais) e copie o **token de autenticação**
   exibido (formato `glrt-...`).
3. Registre o runner no container `gitlab-runner` usando o script
   `gitlab-runner.sh`:

   ```bash
   REGISTRATION_TOKEN=glrt-xxxxxxxxxxxxxxxxxxxx ./gitlab-runner.sh
   ```

   O script registra um runner com **executor Docker**,
   `--docker-network-mode host` (necessário para os jobs DAST acessarem
   `127.0.0.1:8080`) e o socket do Docker montado (Docker-out-of-Docker),
   permitindo que os jobs de deploy executem `docker compose` no host.

A partir daqui, todo `git push` para o GitLab local dispara o pipeline
definido em `.gitlab-ci.yml`.

### 4. Pipeline (`.gitlab-ci.yml`)

| Estágio | Job(s) | O que faz |
|---|---|---|
| `build` | `build` | Instala dependências e valida o import da aplicação |
| `test` | `test` | Executa `pytest` com relatório JUnit |
| `sast` | `sast-bandit` | Análise estática com **Bandit**; `allow_failure: false` — qualquer novo achado quebra o pipeline |
| `dependency-check` | `dependency-check` | **OWASP Dependency-Check** (SCA); `allow_failure: true` (depende da base NVD externa) |
| `dast` | `dast-zap` | **OWASP ZAP** *baseline scan* contra a aplicação iniciada no próprio job |
| `deploy-stage` | `deploy-stage`, `review`, `stop_review` | Deploy automático no branch `stage`; ambiente de *review* temporário para Merge Requests |
| `dast-stage` | `dast-stage` | **OWASP ZAP** *baseline scan* contra o ambiente de stage |
| `deploy-prod` | `deploy-prod` | Deploy **manual** no branch `production` |

Todos os relatórios (`reports/*.html`, `*.json`, `*.xml`) ficam disponíveis
como **artefatos** de cada job, com `dependencies: []` para que cada
estágio publique apenas o seu próprio relatório.

> Os jobs `deploy-stage`/`deploy-prod` rodam
> `docker compose -f docker-compose.yml up -d --build --no-deps app`: o
> `--no-deps` garante que apenas o container da aplicação é recriado,
> preservando a infraestrutura compartilhada (Loki/Promtail/Prometheus/
> Grafana) já em execução no host.

---

## 📊 Observabilidade e alertas (Grafana + Loki + Prometheus)

O dashboard e o alerta abaixo já vêm **provisionados automaticamente** ao
subir o Grafana (pasta **Security**) — não é necessário nenhum passo manual.

### Dashboard "Acessos de Login - Task Manager"

Acesse **http://localhost:3000** (`admin`/`admin`) → menu lateral →
*Dashboards* → pasta **Security** → *Acessos de Login - Task Manager*.

| Painel | Conteúdo |
|---|---|
| Login: Sucesso vs Falha | Série temporal com `AUTH_LOGIN_SUCCESS` (verde) e `AUTH_LOGIN_FAILURE` (vermelho) |
| Falhas de Login (últimos 5 min) | Indicador numérico — fica vermelho acima de 5 (mesmo limiar do alerta) |
| Logins com Sucesso (últimos 5 min) | Indicador numérico |
| Top IPs - Falhas de Login | Ranking dos IPs com mais falhas de login no período selecionado |
| Eventos de Login (bruto) | Stream dos logs `AUTH_LOGIN_*` |

### Alerta de força bruta

Regra **"Brute Force - Falhas de Login (task-manager)"**
(*Alerting → Alert rules*, pasta **Security Alerts**):

- **Query (LogQL)**:
  ```logql
  sum(count_over_time({container="task-manager"} |= "AUTH_LOGIN_FAILURE" [5m]))
  ```
- **Condição**: dispara quando o valor for **maior que 5**.
- **Avaliação**: a cada 1 minuto, com `for: 1m` (precisa permanecer acima do
  limiar por 1 minuto para evitar falsos positivos).

### Canal de notificação (contact point)

Por padrão, o alerta envia notificações para o contact point
**`webhook-security`** (`grafana/provisioning/alerting/contact-points.yml`),
apontando para uma URL de exemplo do [webhook.site](https://webhook.site).

Para usar seu próprio endpoint, gere uma URL em https://webhook.site e
substitua o campo `url` em `contactPoints[0].receivers[0].settings.url`
nesse arquivo (ou edite o contact point pela própria UI do Grafana em
*Alerting → Contact points*).

### Simulando um ataque de força bruta

> ⚠️ A aplicação usa proteção **CSRF** (Flask-WTF) — um `POST /login` sem
> token CSRF válido **não** chega a registrar `AUTH_LOGIN_FAILURE`. O
> script `simulate-login-activity.sh` obtém um token e um cookie de sessão
> válidos antes de disparar as tentativas.

Use o script `simulate-login-activity.sh` (na raiz do projeto) para gerar,
de uma só vez, tentativas de login com falha (acima do limiar do alerta) e
com sucesso, populando todos os painéis do dashboard:

```bash
./simulate-login-activity.sh
```

Por padrão, ele cria/usa o usuário `bruteforce_test`, envia **8** logins
inválidos e **3** logins válidos. Os parâmetros podem ser ajustados via
variáveis de ambiente — veja os comentários no início do script
(`TARGET_URL`, `TEST_USER`, `TEST_PASS`, `FAIL_ATTEMPTS`,
`SUCCESS_ATTEMPTS`).

Em seguida:

1. No dashboard, o painel **"Falhas de Login (últimos 5 min)"** deve subir
   acima de 5 e ficar vermelho.
2. Em *Alerting → Alert rules*, a regra deve transitar
   `Normal → Pending → Firing` em até ~2 minutos (1 min de avaliação +
   1 min de `for`).
3. O contact point configurado recebe a notificação.

---

## 🔒 Análise de segurança manual

Os comandos abaixo reproduzem localmente o que cada job do pipeline executa,
úteis para investigar achados sem esperar o CI/CD.

### SAST — Bandit

```bash
pip install bandit
bandit -r app
```

### SCA — OWASP Dependency-Check

```bash
mkdir -p reports
docker run --rm -v "$(pwd):/src:ro" -v "$(pwd)/reports:/report" \
  owasp/dependency-check:latest \
  --scan /src --format HTML --format JSON \
  --project task-manager --out /report
```

> Na primeira execução, a ferramenta baixa a base de dados do NVD (pode
> levar bastante tempo e está sujeita a *rate limit*). Para acelerar,
> defina `--nvdApiKey <sua-chave>` (obtenha em
> https://nvd.nist.gov/developers/request-an-api-key).

### DAST — OWASP ZAP

Com a aplicação já em execução (`docker compose up -d`), rode um
*baseline scan* do ZAP contra o container `task-manager`, na mesma rede
`devsecops`:

```bash
mkdir -p reports
docker run --rm --network devsecops -v "$(pwd)/reports:/zap/wrk-out" \
  zaproxy/zap-stable:2.15.0 sh -c '
    mkdir -p /zap/wrk &&
    zap-baseline.py -t http://task-manager:8080 -r zap-report.html -I || true
    cp /zap/wrk/zap-report.html /zap/wrk-out/ 2>/dev/null
  '
```

O relatório fica em `reports/zap-report.html`.

> 💡 O `zap-baseline.py` (modo *Automation Framework*) sempre grava o
> relatório em `/zap/wrk/<arquivo>` — por isso criamos esse diretório e
> copiamos o resultado para fora do container ao final.

---

## 🌳 Estratégia de branches e versionamento

```text
develop      -> integração contínua (todo o desenvolvimento parte daqui)
master       -> branch estável/principal
stage        -> dispara deploy automático + DAST no ambiente de stage
production   -> dispara deploy manual no ambiente de produção
```

Fluxo de trabalho:

1. Desenvolva e faça commits em `develop`.
2. Quando estiver pronto para promover, faça *fast-forward* das demais
   branches:
   ```bash
   git checkout master     && git merge --ff-only develop
   git checkout stage      && git merge --ff-only develop
   git checkout production && git merge --ff-only develop
   git checkout develop
   ```
3. Envie tudo de uma vez:
   ```bash
   git push origin develop master stage production
   ```
4. Use **tags semânticas** (`vMAJOR.MINOR.PATCH`) para marcar releases:
   ```bash
   git tag -a v1.0.0 -m "Release 1.0.0"
   git push origin v1.0.0
   ```

---

## 🛠️ Operações comuns e troubleshooting

**Ver status e logs dos containers**

```bash
docker compose -f docker-compose.yml -f docker-compose.gitlab.yml ps
docker compose -f docker-compose.yml -f docker-compose.gitlab.yml logs -f <serviço>
```

**Recriar apenas a aplicação (após alterar código)**

```bash
docker compose up -d --build app
```

**"Conflict: container name ... already in use" / rede `devsecops` não
encontrada**

Geralmente indica que o `docker compose` foi executado a partir de uma pasta
com nome diferente de `Task-Manager-using-Flask`, gerando um
`COMPOSE_PROJECT_NAME` diferente. Renomeie a pasta ou exporte
`COMPOSE_PROJECT_NAME=task-manager-using-flask` antes de rodar os comandos
de compose (e mantenha o mesmo valor em `.gitlab-ci.yml`).

**Porta já em uso**

Verifique o que está usando a porta (`8080`, `3000`, `9090`, `3100`, `8929`,
`2224`) com `docker ps` ou `ss -ltnp`, e ajuste o mapeamento de portas no
`docker-compose.yml`/`docker-compose.gitlab.yml` se necessário.

---

## 🧹 Encerrando o ambiente

```bash
# Para a aplicação e a observabilidade, mantendo os volumes (dados/DB)
docker compose down

# Para tudo, incluindo GitLab + Runner
docker compose -f docker-compose.yml -f docker-compose.gitlab.yml down

# Reset completo (apaga volumes: banco de dados, Grafana, GitLab, etc.)
docker compose -f docker-compose.yml -f docker-compose.gitlab.yml down -v
```
