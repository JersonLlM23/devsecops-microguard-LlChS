from pathlib import Path
from typing import Optional
import typer
from rich.console import Console
from rich.panel import Panel
from src.microguard.core.scanner import scan_repository, scan_changed_files, read_changed_paths
from src.microguard.core.engine import MicroGuardEngine, export_reports

app = typer.Typer(help="MicroGuard: Análisis de vulnerabilidades en microservicios mediante Minería de Datos.")
console = Console()

# Ruta base del repositorio donde residen models/ y mappings/
REPO_BASE_DIR = Path(__file__).resolve().parents[2]


@app.command()
def scan(
    target: Optional[Path] = typer.Argument(Path("."), help="Directorio raíz del proyecto de microservicios."),
    standards: str = typer.Option("owasp2025,api2023", "--standards", help="Estándares OWASP separados por coma."),
    format: str = typer.Option("json,html", "--format", help="Formatos de salida: json, html."),
    output: Path = typer.Option(Path("./reportes"), "--output", help="Directorio de salida para reportes."),
    threshold: float = typer.Option(0.80, "--threshold", "-t", help="Umbral de confianza mínimo del clasificador binario (0.0 a 1.0)."),
    files: Optional[Path] = typer.Option(None, "--files", help="Archivo de texto con rutas modificadas (una por línea o separadas por comas)."),
    commit: Optional[str] = typer.Option(None, "--commit", help="Identificador del commit para el encabezado del reporte."),
    branch_source: Optional[str] = typer.Option(None, "--branch-source", help="Rama origen de la solicitud de integración."),
    branch_target: Optional[str] = typer.Option(None, "--branch-target", help="Rama destino de la solicitud de integración."),
    pr_number: Optional[str] = typer.Option(None, "--pr-number", help="Número de la solicitud de integración (Pull Request)."),
    repo_name: Optional[str] = typer.Option(None, "--repo-name", help="Nombre del repositorio para el encabezado del reporte.")
):
    """Analiza un proyecto de microservicios desde su directorio raíz."""
    try:
        target_path = target.resolve()
        if not target_path.exists() or not target_path.is_dir():
            console.print(f"[bold red]Error:[/bold red] El directorio '{target_path}' no existe.")
            raise typer.Exit(code=2)

        std_list = [s.strip().lower() for s in standards.split(",") if s.strip()]
        fmt_list = [f.strip().lower() for f in format.split(",") if f.strip()]

        use_changed = files is not None and str(files).strip() != ""
        changed_paths = read_changed_paths(files) if use_changed else []
        if use_changed and changed_paths:
            services, files_count, units = scan_changed_files(target_path, changed_paths)
            console.print(f"[bold cyan]Modo incremental:[/bold cyan] {len(changed_paths)} ruta(s) en '{files}'.")
        else:
            services, files_count, units = scan_repository(target_path)

        engine = MicroGuardEngine(REPO_BASE_DIR)
        findings = engine.analyze(units, std_list, threshold=threshold)
    except typer.Exit:
        raise
    except Exception as exc:
        console.print(f"[bold red]Error durante el análisis:[/bold red] {exc}")
        raise typer.Exit(code=2)

    console.print(Panel.fit(
        f"[bold cyan]MICROGUARD SECURITY SCAN[/bold cyan]\n"
        f"Proyecto: [bold]{target_path.name}[/bold]\n"
        f"Microservicios identificados: [bold]{len(services)}[/bold] ({', '.join(services)})\n"
        f"Archivos analizados: [bold]{files_count}[/bold]\n"
        f"Hallazgos potenciales: [bold yellow]{len(findings)}[/bold yellow]",
        border_style="cyan"
    ))

    for f in findings:
        console.print(f"\n[bold red]{f['id']}[/bold red]")
        console.print("=" * 24)
        console.print(f"Servicio: [bold]{f['service']}[/bold]")
        console.print(f"Archivo: {f['file']}")
        console.print(f"Linea: {f['line']}")
        if f["owasp_2025"] != "NONE":
            console.print(f"OWASP Top 10: [bold]{f['owasp_2025']}[/bold]")
        if f["owasp_api_2023"] != "NONE":
            console.print(f"OWASP API: [bold]{f['owasp_api_2023']}[/bold]")
        console.print(f"CWE: {f['cwe_id']}")
        console.print(f"Problema potencial: {f['problem']}")
        console.print(f"Confianza del modelo: {f['confidence']}")
        console.print(f"Severidad estimada: [bold]{f['severity']}[/bold]")
        console.print(f"Estado: {f['status']}")

    context = {
        "commit": commit,
        "branch_source": branch_source,
        "branch_target": branch_target,
        "pr_number": pr_number,
        "repo_name": repo_name,
    }
    generated_files = export_reports(
        target_path.name, services, files_count, findings, std_list, fmt_list, output, context=context
    )
    if generated_files:
        console.print("\n[bold green]REPORTES GENERADOS[/bold green]")
        for gf in generated_files:
            console.print(f" - {gf}")

    blocking = len(findings) > 0
    status = "BLOCKED" if blocking else "PASSED"
    console.print(f"\n[bold]Resultado del análisis:[/bold] {status}")
    if blocking:
        console.print(f"[bold red]Se detectaron {len(findings)} vulnerabilidad(es) bloqueante(s).[/bold red]")
        raise typer.Exit(code=1)
    console.print("[bold green]Sin vulnerabilidades bloqueantes.[/bold green]")
    raise typer.Exit(code=0)


@app.command()
def version():
    """Muestra la versión de MicroGuard CLI."""
    console.print("[bold cyan]MicroGuard CLI v1.0.0[/bold cyan] - Análisis de Seguridad en Microservicios")

if __name__ == "__main__":
    app()