# Relatório Final — Estudo de Caso DevSecOps

**Sistema de Gerenciamento de Tarefas Pessoais**
Especialização DevSecOps — Hackers do Bem

**Autor:** Alexandre Gomes
**Data:** 10/06/2026

---

## 1. Introdução e Objetivo

Este relatório documenta o desenvolvimento, a implantação e a aplicação de
práticas de segurança em um sistema de gerenciamento de tarefas pessoais,
conduzido por um desenvolvedor individual. O projeto cobre todo o ciclo
SDLC, integrando DevOps e DevSecOps por meio de um pipeline CI/CD
automatizado com SAST, SCA, DAST e monitoramento contínuo com alertas de
segurança.

## 2. Etapa 1 — Planejamento e Requisitos

**Requisitos funcionais**
- Registro e autenticação de usuários.
- CRUD de tarefas (criar, editar, concluir/reabrir, excluir, visualizar).
- Pesquisa de tarefas por palavra-chave.

**Requisitos não funcionais**
- **Segurança**: autenticação obrigatória antes de qualquer ação; senhas com
  hash (Werkzeug); proteção CSRF (Flask-WTF); headers de segurança (CSP,
  `X-Frame-Options`, `X-Content-Type-Options` etc.).
- **Observabilidade**: log de todas as atividades via stdout/syslog,
  incluindo sucesso e falha de autenticação.
- **Portabilidade**: execução em container Docker (usuário não-root) com
  Gunicorn.
- **Disponibilidade**: healthcheck e alerta automático de força bruta.

**Casos de uso e fluxo**
```
Registro → conta criada e autenticada
Login    → AUTH_LOGIN_SUCCESS ou AUTH_LOGIN_FAILURE (logado)
Tarefas  → CRUD/pesquisa, somente autenticado (TASK_CREATE/TOGGLE/DELETE)
```

**Ameaças e mitigações**

| Ameaça | Mitigação |
|---|---|
| Vazamento de credenciais | Hash de senha (Werkzeug) + cookies seguros |
| Força bruta em login | Logs de falha + alerta automático no Grafana/Loki |
| CSRF | Tokens Flask-WTF em todos os formulários |
| Injeção SQL | ORM SQLAlchemy parametrizado |
| Dependências vulneráveis | OWASP Dependency-Check no pipeline |
| Superfície web exposta | Varredura DAST com OWASP ZAP |

## 3. Etapa 2 — Desenvolvimento da Aplicação

A aplicação base (`Task-Manager-using-Flask`) foi adaptada em Python/Flask
(back-end) com templates Jinja2/HTML/CSS (front-end), incluindo:
autenticação obrigatória (Flask-Login), proteção CSRF (Flask-WTF), hash de
senhas, logging estruturado (stdout + syslog) e headers de segurança. A
aplicação roda em container Docker com usuário não-root, Gunicorn e
healthcheck (`/health`).

![Tela de login](prints/1_login.png)
*Print 1 — Tela de login (`/login`)*

![Tela de lista de tarefas](prints/2_Tarefas.png)
*Print 2 — Tela de lista de tarefas (`/tasks`), com itens criados e concluídos*

## 4. Etapas 3 e 4 — Pipeline CI/CD, SAST e Análise de Dependências

Pipeline GitLab CI/CD com 8 estágios:
`build → test → sast → dependency-check → dast → deploy-stage → dast-stage → deploy-prod`.
Versionamento com Git (branches `develop`, `stage`, `production`, `master`)
e tags semânticas (`vX.Y.Z`) para releases.

- **Bandit (SAST)**: análise estática do código Python a cada pipeline;
  `allow_failure: false` — qualquer novo achado quebra o build.
- **OWASP Dependency-Check (SCA)**: identifica bibliotecas com
  vulnerabilidades conhecidas (base NVD).

![Pipeline completo no GitLab](prints/3_Pipeline.png)
*Print 3 — Pipeline completo no GitLab (CI/CD → Pipelines), todos os estágios concluídos*

![Resultado do job sast-bandit](prints/4_sast_bandit.png)
*Print 4 — Resultado do job `sast-bandit`*

![Resultado do job dependency-check](prints/5_dependency_check.png)
*Print 5 — Resultado do job `dependency-check`*

## 5. Etapa 5 — DAST com OWASP ZAP

A aplicação em execução em container foi submetida ao ZAP Baseline Scan
(`zap-baseline.py`), que identificou pontos como ausência de headers de
segurança e cookies sem as flags `Secure`/`HttpOnly`. As correções (CSP,
`X-Content-Type-Options`, cookies seguros) foram aplicadas e a varredura
repetida até a aplicação não apresentar falhas críticas (`FAIL-NEW: 0`).

![Relatório ZAP](prints/6_zap.png)
*Print 6 — Relatório ZAP (resumo PASS/WARN/FAIL) — job `dast-zap`*

## 6. Etapas 6 e 7 — Entrega Contínua e Monitoramento

- **Review apps**: ambiente temporário criado automaticamente a cada merge
  request, removido ao final.
- **Deploy em stage**: automático ao push na branch `stage`, seguido de novo
  scan (`dast-stage`).
- **Deploy em produção**: manual, branch `production`.
- **Observabilidade**: Grafana + Loki + Promtail + Prometheus coletando os
  logs da aplicação.
- **Alerta de força bruta**: regra provisionada no Grafana — dispara quando
  há mais de 5 falhas de login em 5 minutos, com notificação via webhook.

![Dashboard Acessos de Login](prints/7_grafana.png)
*Print 7 — Dashboard "Acessos de Login - Task Manager" (Grafana, pasta Security)*

![Alerta de força bruta firing](prints/8_alert.png)
*Print 8 — Alerta de força bruta em estado Firing (Alerting → Alert rules)*

## 7. Ferramentas Utilizadas

| Categoria | Ferramenta(s) |
|---|---|
| Aplicação | Python 3.12, Flask, Flask-Login, Flask-WTF, SQLAlchemy, Gunicorn |
| Containerização | Docker, Docker Compose |
| CI/CD | GitLab CE + GitLab Runner |
| SAST | Bandit |
| SCA | OWASP Dependency-Check |
| DAST | OWASP ZAP (baseline scan) |
| Observabilidade | Grafana, Loki, Promtail, Prometheus |
| Testes | Pytest |

## 8. Resultados Alcançados

- Pipeline 100% automatizado, do commit ao deploy, com gate de segurança
  bloqueante (SAST).
- Vulnerabilidades web identificadas pelo ZAP corrigidas (headers, cookies).
- Dashboard e alerta de força bruta validados de ponta a ponta
  (`inactive → pending → firing`).
- Aplicação conteinerizada, com usuário não-root, healthcheck e logs
  centralizados.

## 9. Lições Aprendidas

- *Shift-left security*: identificar vulnerabilidades antes do deploy reduz
  o custo de correção.
- SAST + SCA + DAST cobrem camadas de risco complementares (código,
  dependências, runtime).
- Observabilidade (Loki/Grafana) é essencial para detecção proativa de
  incidentes, não apenas para depuração.
- Segurança é um processo contínuo, embutido em todo o SDLC — não uma etapa
  final.

## 10. Conclusão

O estudo de caso permitiu aplicar de ponta a ponta os conceitos de SDLC,
DevOps e DevSecOps, resultando em uma aplicação funcional, conteinerizada,
segura e monitorada, com pipeline automatizado de qualidade e segurança.

---

## Anexo — Versão Final do Pipeline CI/CD (`.gitlab-ci.yml`)

```yaml
stages:
  - build
  - test
  - sast
  - dependency-check
  - dast
  - deploy-stage
  - dast-stage
  - deploy-prod

variables:
  PIP_CACHE_DIR: "$CI_PROJECT_DIR/.pip-cache"
  DOCKER_IMAGE: "$CI_REGISTRY_IMAGE:$CI_COMMIT_SHORT_SHA"
  # Mesmo nome de projeto usado pelo docker compose ao subir a stack
  # localmente (pasta Task-Manager-using-Flask). Sem isso, o checkout do
  # runner (/builds/root/task-manager) gera o projeto "task-manager", que
  # não reconhece a rede "devsecops" nem os containers loki/promtail já em
  # execução e tenta recriá-los, colidindo com os nomes fixos existentes.
  COMPOSE_PROJECT_NAME: "task-manager-using-flask"

cache:
  paths:
    - .pip-cache/
    - .dependency-check/

# -------- BUILD --------
build:
  stage: build
  image: python:3.12-slim
  script:
    - pip install --cache-dir .pip-cache -r requirements.txt
    - python -c "import app; print('Build OK')"

# -------- TESTES (unit/integração/funcionais) --------
test:
  stage: test
  image: python:3.12-slim
  dependencies: []
  script:
    - mkdir -p reports
    - pip install --cache-dir .pip-cache -r requirements.txt
    - pytest -v --maxfail=1 --junitxml=reports/report.xml
  artifacts:
    when: always
    reports:
      junit: reports/report.xml

# -------- SAST: Bandit --------
# allow_failure: false -> o codigo atual nao tem achados (ver reports/bandit-report.json),
# entao qualquer nova vulnerabilidade introduzida quebra o pipeline (shift-left).
sast-bandit:
  stage: sast
  image: python:3.12-slim
  dependencies: []
  script:
    - mkdir -p reports
    - pip install bandit
    - bandit -r app -f json -o reports/bandit-report.json || true
    - bandit -r app
  artifacts:
    paths:
      - reports/
    when: always
  allow_failure: false

# -------- Análise de Dependências: OWASP Dependency-Check --------
# allow_failure: true -> mantido pois depende da base NVD externa (rate limit/
# indisponibilidade nao devem bloquear o pipeline); o relatorio HTML/JSON
# fica disponivel como artefato para revisao manual a cada execucao.
dependency-check:
  stage: dependency-check
  image:
    name: owasp/dependency-check:latest
    entrypoint: [""]
  dependencies: []
  script:
    - mkdir -p reports .dependency-check
    - |
      if [ -n "${NVD_API_KEY:-}" ]; then
        echo "Using NVD_API_KEY for initial vulnerability data updates."
        NVD_API_KEY_ARG="--nvdApiKey $NVD_API_KEY"
      else
        echo "No NVD_API_KEY set; first run may be rate limited by NVD."
        NVD_API_KEY_ARG=""
      fi
    - |
      if [ -d .dependency-check ] && [ "$(ls -A .dependency-check)" ]; then
        echo "Using existing dependency-check cache and skipping updates."
        DC_OPTS="--data .dependency-check --noupdate $NVD_API_KEY_ARG"
      else
        echo "No dependency-check cache found; updating local NVD data."
        DC_OPTS="--data .dependency-check $NVD_API_KEY_ARG"
      fi
    - set +e
    - |
      /usr/share/dependency-check/bin/dependency-check.sh \
        --scan . \
        --format HTML \
        --format JSON \
        --project "task-manager" \
        --out reports \
        $DC_OPTS \
        --failOnCVSS 8
      DC_EXIT_CODE=$?
    - set -e
    - |
      if [ -f reports/dependency-check-report.html ] || [ -f reports/dependency-check-report.json ]; then
        echo "Dependency-Check report was generated."
        exit $DC_EXIT_CODE
      fi
      echo "WARNING: dependency-check did not produce a report. If this is the first run, set NVD_API_KEY in CI or preserve the cache across runs."
      exit 0
  artifacts:
    paths:
      - reports/
    when: always
  allow_failure: true

# -------- DAST: OWASP ZAP --------
dast-zap:
  stage: dast
  image: zaproxy/zap-stable:2.15.0
  dependencies: []
  variables:
    # /data nao existe/nao e gravavel pelo usuario "zap" (non-root) da imagem
    # zaproxy/zap-stable; usa um caminho gravavel so para esta execucao.
    DATABASE_URL: "sqlite:////tmp/zap.db"
  script:
    # python3/pip3/zap-baseline.py ja vem na imagem zaproxy/zap-stable; o
    # "apt-get update" falhava com Permission denied (usuario "zap" nao e
    # root), abortando o script antes do zap-baseline.py rodar.
    - mkdir -p reports /zap/wrk
    - pip3 install -r requirements.txt
    - python3 run.py &
    - sleep 5
    - zap-baseline.py -t http://127.0.0.1:8080 -r zap-report.html -I || true
    # com a Automation Framework, o zap-baseline.py sempre grava o relatorio
    # em /zap/wrk/<nome>, nao no diretorio de trabalho atual.
    - cp /zap/wrk/zap-report.html reports/ 2>/dev/null || true
  artifacts:
    paths:
      - reports/
    when: always
  allow_failure: true

# -------- Review (ambiente temporário p/ merge request) --------
review:
  stage: deploy-stage
  dependencies: []
  variables:
    REVIEW_PORT: "8081"
  script:
    - echo "Criando ambiente de review para MR $CI_MERGE_REQUEST_IID"
    - docker rm -f review-$CI_MERGE_REQUEST_IID || true
    - docker build -t review-$CI_MERGE_REQUEST_IID:$CI_COMMIT_SHORT_SHA .
    - |
      docker run -d --name review-$CI_MERGE_REQUEST_IID \
        -p ${REVIEW_PORT}:8080 \
        -e SECRET_KEY=review-secret \
        -e DATABASE_URL=sqlite:////tmp/review.db \
        review-$CI_MERGE_REQUEST_IID:$CI_COMMIT_SHORT_SHA
    - echo "Ambiente de review disponível em http://127.0.0.1:${REVIEW_PORT}"
  environment:
    name: review/$CI_COMMIT_REF_SLUG
    url: http://127.0.0.1:8081
    on_stop: stop_review
    auto_stop_in: 1 day
  rules:
    - if: '$CI_PIPELINE_SOURCE == "merge_request_event"'

stop_review:
  stage: deploy-stage
  dependencies: []
  script:
    - echo "Removendo ambiente de review"
    - docker rm -f review-$CI_MERGE_REQUEST_IID || true
  environment:
    name: review/$CI_COMMIT_REF_SLUG
    action: stop
  rules:
    - if: '$CI_PIPELINE_SOURCE == "merge_request_event"'
      when: manual

# -------- Deploy em STAGE --------
deploy-stage:
  stage: deploy-stage
  dependencies: []
  script:
    - echo "Deploy no ambiente de STAGE..."
    # --no-deps: atualiza somente o container da app. loki/promtail/
    # prometheus/grafana sao infraestrutura compartilhada, ja em execucao
    # (subida via docker-compose.yml + docker-compose.gitlab.yml direto no
    # host); recria-los aqui quebraria os bind mounts de config (o caminho
    # de checkout do runner, /builds/..., nao existe no host do Docker
    # Desktop/DooD).
    - docker compose -f docker-compose.yml up -d --build --no-deps app
  environment:
    name: staging
    url: http://127.0.0.1:8080
  rules:
    - if: '$CI_COMMIT_BRANCH == "stage"'

# -------- DAST: OWASP ZAP contra o ambiente de STAGE --------
dast-stage:
  stage: dast-stage
  image: zaproxy/zap-stable:2.15.0
  dependencies: []
  script:
    # ver comentario em dast-zap sobre /zap/wrk e a Automation Framework.
    - mkdir -p reports /zap/wrk
    - zap-baseline.py -t http://127.0.0.1:8080 -r zap-stage-report.html -I || true
    - cp /zap/wrk/zap-stage-report.html reports/ 2>/dev/null || true
  artifacts:
    paths:
      - reports/
    when: always
  allow_failure: true
  rules:
    - if: '$CI_COMMIT_BRANCH == "stage"'

# -------- Deploy em PRODUÇÃO (manual) --------
deploy-prod:
  stage: deploy-prod
  dependencies: []
  script:
    - echo "Deploy em PRODUÇÃO..."
    # --no-deps: ver comentário em deploy-stage.
    - docker compose -f docker-compose.yml up -d --build --no-deps app
  environment:
    name: production
    url: http://127.0.0.1:8080
  rules:
    - if: '$CI_COMMIT_BRANCH == "production"'
      when: manual
```
