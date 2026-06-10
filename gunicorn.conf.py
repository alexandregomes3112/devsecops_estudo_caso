# Configuração do Gunicorn.
#
# O gunicorn trata "Server"/"Date" como headers hop-by-hop e descarta
# qualquer valor definido pela aplicação (app/__init__.py), sempre
# respondendo "Server: gunicorn". Para mascarar a versão/identidade do
# servidor (endurecimento de headers), sobrescrevemos default_headers()
# substituindo apenas a linha "Server:".
import gunicorn.http.wsgi as wsgi

_default_headers = wsgi.Response.default_headers


def _masked_default_headers(self):
    return [
        "Server: task-manager\r\n" if h.startswith("Server:") else h
        for h in _default_headers(self)
    ]


wsgi.Response.default_headers = _masked_default_headers
