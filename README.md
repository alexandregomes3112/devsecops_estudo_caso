# Task Manager DevSecOps — Estudo de Caso

Sistema de gerenciamento de tarefas pessoais (Python + Flask) com pipeline
CI/CD seguro (SAST, Dependency-Check, DAST) e observabilidade
(Grafana + Loki + Promtail + Prometheus).

## 📋 Requisitos atendidos

- **Autenticação obrigatória** antes de qualquer ação (`@login_required`).
- **Logs via syslog/stdout** de todas as atividades, incluindo
  **sucesso e fracasso** de autenticação.
- CRUD de tarefas + busca por palavra-chave.
- Execução em **container Docker**.
- Pipeline CI/CD com SAST (Bandit), análise de dependências
  (OWASP Dependency-Check) e DAST (OWASP ZAP).
- Monitoramento pós-implantação com alerta de **brute force**.

---

## 🧰 Pré-requisitos (Windows + WSL2)

1. **Instalar o WSL2**
   ```powershell
   wsl --install -d Ubuntu
   ```
2. **Instalar o Docker Desktop** e habilitar a integração com o WSL2
   em *Settings → Resources → WSL Integration*.
3. Verificar dentro do Ubuntu (WSL2):
   ```bash
   docker --version
   docker compose version
   ```

---

## 🚀 Execução local

### 1. Clonar/criar o projeto
```bash
git clone <seu-repo> task-manager-devsecops
cd task-manager-devsecops
```

### 2. (Opcional) Rodar sem Docker
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python run.py
# Acesse http://localhost:8080
```

### 3. Subir tudo com Docker Compose
```bash
docker compose up -d --build
```

Serviços disponíveis:

| Serviço      | URL                       | Credenciais   |
|--------------|---------------------------|---------------|
| Aplicação    | http://localhost:8080     | crie no /register |
| Grafana      | http://localhost:3000     | admin / admin |
| Prometheus   | http://localhost:9090     | —             |
| Loki (API)   | http://localhost:3100     | —             |

### 4. Rodar os testes
```bash
docker compose run --rm app pytest -v
# ou localmente:
pytest -v
```

---

## 🔒 Análise de Segurança (manual)

### SAST — Bandit
```bash
pip install bandit
bandit -r app
```

### Dependências — OWASP Dependency-Check
```bash
docker run --rm -v $(pwd):/src owasp/dependency-check \
  --scan /src --format HTML --out /src/reports --project task-manager
```

### DAST — OWASP ZAP
```bash
# Suba a app e o ZAP
docker compose --profile dast up -d

# Rodar baseline scan apontando para a aplicação
docker run --rm --network task-manager-using-flask_devsecops \
  -v "$(pwd):/zap/wrk/:rw" \
  zaproxy/zap-stable:2.15.0 zap-baseline.py \
  -t http://app:8080 -r zap-report.html
```

---

## 📊 Observabilidade e Alertas

1. Acesse o **Grafana** em http://localhost:3000 (admin/admin).
2. Adicione o **data source Loki**: `http://loki:3100`.
3. Crie um painel com a query LogQL:
   ```logql
   sum(count_over_time({container="task-manager"} |= "AUTH_LOGIN_FAILURE" [5m]))
   ```
4. Configure um **alerta** disparado quando o valor for maior que 5
   (indicando possível ataque de força bruta).

1. Acesse a criação de regra
Menu lateral → Alerting (ícone de sino 🔔) → Alert rules → botão + New alert rule.

2. Nomeie a regra
No topo, em Name, coloque algo descritivo:

Brute Force - Falhas de Login (task-manager)

3. Defina a query e a condição (seção Define query and alert condition)
Aqui é o ponto-chave. O Grafana trabalha com letras (A, B, C) que representam etapas:

Query A — selecione o data source Loki e cole a LogQL:

sum(count_over_time({container="task-manager"} |= "AUTH_LOGIN_FAILURE" [5m]))


⚠️ Para alerta, o tipo da query deve ser Range ou Instant. Use Instant (canto da query) para o alerta avaliar o valor atual — funciona melhor para condição de threshold.

Expressão B (Reduce) — normalmente o Grafana já cria. Configure:

Function: Last (pega o último valor)
Input: A
Expressão C (Threshold) — esta é a condição do alerta:

Input: B
Condition: IS ABOVE → 5
Marque a expressão C como Alert condition (botão "Set as alert condition").

4. Defina o comportamento de avaliação (Set evaluation behavior)
Folder: crie/escolha uma pasta, ex: Security Alerts.
Evaluation group: crie um grupo, ex: bruteforce-group.
Evaluation interval: 1m (avalia a cada 1 minuto).
Pending period: 0s ou 1m.
0s = dispara imediatamente ao ultrapassar 5.
1m = só dispara se continuar acima de 5 por 1 minuto (reduz falso positivo).
5. Anotações e labels (Configure labels and notifications)
Em Annotations, capriche na mensagem (aparece na notificação):

Summary: Possível ataque de força bruta detectado
Description: Mais de 5 falhas de login (AUTH_LOGIN_FAILURE) em 5 minutos no container task-manager.
Em Labels (opcional, mas bom para roteamento):

severity = critical
team = security


6. Salvar
Botão Save rule and exit (canto superior direito).


📬 Configurar o canal de notificação (Contact Point)
Criar a regra não basta — você precisa dizer para onde a notificação vai.

Para o estudo de caso (mais simples):
Menu Alerting → Contact points. Já existe um padrão chamado grafana-default-email. Para o caso, você pode:

Opção A — Webhook (recomendado para demonstrar):

Alerting → Contact points → + Add contact point
Name: webhook-security
Integration: Webhook → URL de um endpoint de teste (ex: https://webhook.site gera uma URL grátis para você ver o JSON chegando).
Save.

### Simular brute force para testar o alerta
```bash
for i in $(seq 1 10); do
  curl -s -X POST http://localhost:8080/login \
    -d "username=admin&password=wrong$i" > /dev/null
done
```
Em seguida verifique o painel/alerta no Grafana.

---

## 🌳 Estratégia de branches (Git)

```text
develop      -> desenvolvimento
stage        -> homologação (deploy automático em stage)
production   -> produção (deploy manual)
```
Use **tags** para versões: `git tag -a v1.0.0 -m "Release 1.0.0"`.

---

## 🧹 Encerrar
```bash
docker compose down -v
```
