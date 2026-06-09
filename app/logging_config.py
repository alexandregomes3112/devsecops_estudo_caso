import logging
import logging.handlers
import os
import sys


def configure_logging(app):
    """Configura logging para stdout (capturado pelo Promtail/Loki)
    e opcionalmente para syslog."""
    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    )

    # Handler para stdout -> coletado pelo Docker/Promtail
    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)

    handlers = [stream_handler]

    # Handler para syslog (host configurável)
    syslog_host = os.getenv("SYSLOG_HOST")
    if syslog_host:
        try:
            syslog_handler = logging.handlers.SysLogHandler(
                address=(syslog_host, int(os.getenv("SYSLOG_PORT", "514")))
            )
            syslog_handler.setFormatter(formatter)
            handlers.append(syslog_handler)
        except Exception as exc:  # noqa: BLE001
            app.logger.warning("Falha ao conectar no syslog: %s", exc)

    root = logging.getLogger()
    root.setLevel(logging.INFO)
    for h in handlers:
        root.addHandler(h)

    app.logger.handlers = handlers
    app.logger.setLevel(logging.INFO)
