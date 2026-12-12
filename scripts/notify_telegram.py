"""Notificador de resultados de MicroGuard hacia Telegram Bot API.

Uso:
    python scripts/notify_telegram.py --report reports/analisis.json

Variables de entorno requeridas:
    TELEGRAM_BOT_TOKEN  Token del bot (GitHub Secret)
    TELEGRAM_CHAT_ID    Identificador del chat/grupo destino (GitHub Secret)
    GITHUB_RUN_URL      Enlace a la ejecución de GitHub Actions (opcional)

El script nunca altera el resultado del control de seguridad: ante cualquier
error imprime el diagnóstico en consola y finaliza siempre con sys.exit(0).
"""

import json
import os
import sys
import urllib.request


def _parse_args(argv):
    report_path = None
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--report" and i + 1 < len(argv):
            report_path = argv[i + 1]
            i += 2
            continue
        if arg.startswith("--report="):
            report_path = arg.split("=", 1)[1]
            i += 1
            continue
        i += 1
    return report_path


def _escape(value):
    if value is None:
        return ""
    return (
        str(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _owasp_label(finding):
    labels = []
    web = finding.get("owasp_2025")
    api = finding.get("owasp_api_2023")
    if web and web != "NONE":
        labels.append(f"OWASP Top 10 {web}")
    if api and api != "NONE":
        labels.append(f"OWASP API {api}")
    return " / ".join(labels) if labels else "Categoría no especificada"


def _build_message(report, run_url):
    summary = report.get("summary", {}) or {}
    findings = report.get("findings", []) or []
    status = report.get("status", "BLOCKED" if findings else "PASSED")

    repository = report.get("repository") or os.environ.get("GITHUB_REPOSITORY") or "No disponible"
    actor = os.environ.get("GITHUB_ACTOR") or "No disponible"
    pr_number = report.get("pull_request") or os.environ.get("PR_NUMBER") or "No disponible"
    commit = report.get("commit") or os.environ.get("GITHUB_SHA") or "No disponible"
    branch_source = report.get("branch_source") or "No disponible"
    branch_target = report.get("branch_target") or "No disponible"

    microservices = summary.get("microservices") or []
    total = summary.get("total_findings", len(findings))
    integration_state = "Integración rechazada" if status == "BLOCKED" else "Integración aprobada"

    lines = []
    lines.append("<b>ALERTA DE SEGURIDAD: MERGE BLOQUEADO</b>")
    lines.append("")
    lines.append(f"<b>Repositorio:</b> {_escape(repository)}")
    lines.append(f"<b>Desarrollador:</b> {_escape(actor)}")
    lines.append(f"<b>Pull Request:</b> #{_escape(pr_number)}")
    lines.append(f"<b>Commit:</b> {_escape(commit)}")
    lines.append(f"<b>Integración:</b> {_escape(branch_source)} → {_escape(branch_target)}")
    lines.append(
        "<b>Microservicios afectados:</b> "
        + (_escape(", ".join(microservices)) if microservices else "No disponible")
    )
    lines.append("")
    lines.append("<b>Resultados del análisis</b>")

    if findings:
        for index, finding in enumerate(findings, start=1):
            problem = finding.get("problem") or "Hallazgo de seguridad"
            severity = finding.get("severity") or "No determinada"
            lines.append(
                f"Vulnerabilidad {index}: {_escape(problem)} "
                f"[{_escape(_owasp_label(finding))} | Severidad: {_escape(severity)}]"
            )
    else:
        lines.append("Sin vulnerabilidades bloqueantes detectadas.")

    lines.append("")
    lines.append(f"<b>Total de vulnerabilidades detectadas:</b> {_escape(total)}")
    lines.append(f"<b>Estado:</b> {_escape(integration_state)}")
    if run_url:
        lines.append(f'<a href="{_escape(run_url)}">Consultar reporte en GitHub Actions</a>')

    return "\n".join(lines)


def _send_message(token, chat_id, text):
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        return response.status, response.read().decode("utf-8", errors="ignore")


def main():
    try:
        report_path = _parse_args(sys.argv[1:])
        if not report_path:
            print("Error: falta el parámetro --report <ruta/analisis.json>.")
            return

        token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
        chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
        run_url = os.environ.get("GITHUB_RUN_URL", "").strip()

        if not token or not chat_id:
            print("Error: TELEGRAM_BOT_TOKEN y TELEGRAM_CHAT_ID deben estar configurados.")
            return

        try:
            with open(report_path, "r", encoding="utf-8") as handle:
                report = json.load(handle)
        except (OSError, ValueError) as exc:
            print(f"Error: no se pudo leer el reporte '{report_path}': {exc}")
            return

        message = _build_message(report, run_url)

        try:
            status, body = _send_message(token, chat_id, message)
            if status == 200:
                print("Notificación enviada a Telegram correctamente.")
            else:
                print(f"Error HTTP {status} al enviar a Telegram: {body}")
        except Exception as exc:  # noqa: BLE001 - se registra sin afectar el pipeline
            print(f"Error de conexión o HTTP al enviar a Telegram: {exc}")
    except Exception as exc:  # noqa: BLE001 - nunca debe romper el control de seguridad
        print(f"Error inesperado en el notificador de Telegram: {exc}")
    finally:
        sys.exit(0)


if __name__ == "__main__":
    main()
