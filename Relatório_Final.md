Relatório Final — Estudo de Caso DevSecOps
Sistema de Gerenciamento de Tarefas Pessoais Especialização DevSecOps — Hackers do Bem Autor: Alexandre · Data: 09/06/2026

1. Introdução e Objetivo
Este relatório documenta o desenvolvimento, a implementação e a aplicação de práticas de segurança em um sistema de gerenciamento de tarefas pessoais, atuando como desenvolvedor individual. O projeto cobre todo o ciclo SDLC, integrando DevOps e DevSecOps por meio de um pipeline CI/CD automatizado com análises SAST, DAST, verificação de dependências e monitoramento contínuo.

2. Etapa 1 — Planejamento e Requisitos
Requisitos Funcionais

Registro e autenticação de usuários.
Criar, editar, marcar como concluída, excluir e visualizar tarefas.
Pesquisar tarefas por palavra-chave.
Requisitos Não Funcionais

Segurança: autenticação obrigatória antes de qualquer ação; senhas com hash (Werkzeug); proteção CSRF (Flask-WTF).
Observabilidade: logging de todas as atividades via syslog/stdout, incluindo sucesso e falha de autenticação.
Desempenho/Portabilidade: execução em container Docker com Gunicorn.
Disponibilidade: healthcheck e mitigação de brute force via alertas.
Casos de Uso (resumo)

Usuário registra conta → fornece credenciais → conta criada e logada.
Usuário autentica → sistema valida → registra AUTH_LOGIN_SUCCESS ou AUTH_LOGIN_FAILURE.
Usuário gerencia tarefas → cria/edita/exclui/pesquisa (somente autenticado).
Ameaças e Mitigações




| Ameaça | Mitigação |
| --- | --- |
| Vazamento de credenciais | Hash de senha + HTTPS em produção |
| Brute force | Logs de falha + alerta no Grafana/Loki |
| CSRF | Tokens Flask-WTF |
| Injeção SQL | ORM SQLAlchemy parametrizado |
| Dependências vulneráveis | OWASP Dependency-Check no pipeline |

[PRINT: diagrama de fluxo / casos de uso]

3. Etapa 2 — Desenvolvimento
A aplicação base (Flask Task Manager) foi adaptada para incluir autenticação obrigatória, busca por palavra-chave e logging estruturado de eventos de segurança. Back-end em Python/Flask; front-end em HTML/CSS/JS. A aplicação roda em container com usuário não-root e healthcheck.

[PRINT: tela de login / lista de tarefas]

4. Etapas 3 e 4 — Pipeline CI/CD e SAST
Implementado pipeline com estágios build → test → sast → dependency-check → dast → deploy. Controle de versão com Git utilizando branches develop, stage e production e tags de versão.

Bandit (SAST): análise estática do código Python.
OWASP Dependency-Check: identificação de bibliotecas vulneráveis.
[PRINT: pipeline GitLab/GitHub verde] · [PRINT: relatório Bandit]

5. Etapa 5 — DAST com OWASP ZAP
A aplicação foi executada em container e submetida ao ZAP Baseline Scan, gerando relatório de vulnerabilidades web (headers ausentes, CSRF, etc.). As correções foram aplicadas (cookies seguros, headers de segurança) e os testes repetidos.

[PRINT: relatório ZAP]

6. Etapas 6 e 7 — CD e Monitoramento
Review apps por merge request; deploy em stage automático e produção manual.
Stack de observabilidade Grafana + Loki + Promtail + Prometheus coletando logs da aplicação.
Alerta configurado para possível ataque de força bruta (mais de 5 falhas de login em curto intervalo).
[PRINT: dashboard Grafana com alerta de brute force]

7. Versão Final do Pipeline (.gitlab-ci.yml)
(Inserir aqui o conteúdo completo do arquivo .gitlab-ci.yml apresentado no projeto.)

8. Resultados e Lições Aprendidas
O pipeline detectou e permitiu corrigir vulnerabilidades antes do deploy, validando o conceito shift-left security.
A integração de SAST, DAST e análise de dependências aumentou significativamente a maturidade de segurança.
A observabilidade com Loki/Grafana mostrou-se essencial para detecção proativa de incidentes.
Lição principal: segurança não é uma etapa final, mas um processo contínuo embutido em todo o SDLC.
9. Conclusão
O estudo de caso permitiu aplicar de ponta a ponta os conceitos de SDLC, DevOps e DevSecOps, resultando em uma aplicação funcional, conteinerizada, segura e monitorada, com pipeline automatizado de qualidade e segurança.
