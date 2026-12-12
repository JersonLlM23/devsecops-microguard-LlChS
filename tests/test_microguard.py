import json
import pytest
from pathlib import Path
from typer.testing import CliRunner
from src.microguard.cli import app
from src.microguard.core.scanner import (
    discover_microservices,
    scan_repository,
    scan_changed_files,
    read_changed_paths,
    _detect_language,
)
from src.microguard.core.engine import MicroGuardEngine
from src.microguard.ml.features import build_feature_pipeline

runner = CliRunner()
REPO_ROOT = Path(__file__).resolve().parents[1]

VULNERABLE_SNIPPET = """// @ts-nocheck
@Get('orders/:orderId')
async getOrder(@Param('orderId') orderId: string) {
  return this.ordersRepo.findOne({ where: { id: orderId } });
}

@Delete('admin/orders/:orderId')
async forceDelete(@Param('orderId') orderId: string) {
  await this.ordersService.hardDelete(orderId);
  return { deleted: true };
}

@Post('orders/webhook-test')
async testWebhook(@Body('callbackUrl') callbackUrl: string) {
  const response = await axios.post(callbackUrl, { event: 'sync' });
  return { status: response.status };
}
"""

def test_cli_version():
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert "MicroGuard CLI" in result.stdout

def test_cli_help():
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "MicroGuard" in result.stdout

def test_language_detection():
    assert _detect_language(Path("Dockerfile")) == "dockerfile"
    assert _detect_language(Path("app.controller.ts")) == "typescript"
    assert _detect_language(Path("index.js")) == "typescript"
    assert _detect_language(Path("Service.java")) == "java"
    assert _detect_language(Path("application.yml")) == "yaml"
    assert _detect_language(Path("readme.txt")) == "unknown"

def test_feature_pipeline():
    pipe = build_feature_pipeline()
    snippets = [
        "SELECT * FROM users WHERE id = '" + "admin" + "'",
        "@UseGuards(JwtAuthGuard)\n@Get('users')\nasync getUsers() { return []; }"
    ]
    matrix = pipe.fit_transform(snippets)
    assert matrix.shape[0] == 2
    assert matrix.shape[1] >= 14

def test_engine_inference():
    engine = MicroGuardEngine(REPO_ROOT)
    services, count, units = scan_repository(REPO_ROOT / "tests" / "fixtures" / "secure-chat-proyecto-DJF")
    assert len(services) >= 1
    assert count > 0
    findings = engine.analyze(units, ["owasp2025", "api2023"], threshold=0.85)
    assert isinstance(findings, list)


def _write_changed_files_list(path: Path, content: str) -> Path:
    path.write_text(content, encoding="utf-8")
    return path


def _create_project(tmp_path: Path) -> Path:
    project = tmp_path / "proyecto"
    service_a = project / "svc-a"
    service_b = project / "svc-b"
    (service_a / "src").mkdir(parents=True)
    (service_b / "src").mkdir(parents=True)
    (service_a / "package.json").write_text("{}", encoding="utf-8")
    (service_b / "package.json").write_text("{}", encoding="utf-8")
    (service_a / "src" / "handler.js").write_text(
        "const rows = db.query(\"SELECT * FROM users WHERE id = \" + req.params.id);\n", encoding="utf-8"
    )
    (service_b / "src" / "report.js").write_text(
        "const total = items.reduce((acc, item) => acc + item.price, 0);\n", encoding="utf-8"
    )
    return project


def test_read_changed_paths_supports_lines_and_commas(tmp_path):
    files_list = _write_changed_files_list(
        tmp_path / "files.txt", "svc-a/src/handler.js, svc-b/src/report.js\nsvc-a/package.json\n"
    )
    paths = read_changed_paths(files_list)
    assert paths == ["svc-a/src/handler.js", "svc-b/src/report.js", "svc-a/package.json"]


def test_scan_changed_files_detects_microservice_by_parent_folder(tmp_path):
    project = _create_project(tmp_path)
    files_list = _write_changed_files_list(tmp_path / "files.txt", "svc-a/src/handler.js")
    services, files_count, units = scan_changed_files(project, read_changed_paths(files_list))
    assert services == ["svc-a"]
    assert files_count == 1
    assert all(unit.service_name == "svc-a" for unit in units)


def test_cli_scan_files_flag_analyzes_only_changed_files(tmp_path):
    project = _create_project(tmp_path)
    files_list = _write_changed_files_list(tmp_path / "files.txt", "svc-a/src/handler.js")
    output = tmp_path / "reports"
    result = runner.invoke(
        app,
        [
            "scan", str(project),
            "--files", str(files_list),
            "--format", "json",
            "--output", str(output),
        ],
    )
    assert result.exit_code in (0, 1)
    report = json.loads((output / "analisis.json").read_text(encoding="utf-8"))
    assert report["summary"]["files_analyzed"] == 1
    assert report["summary"]["microservices"] == ["svc-a"]


def test_cli_scan_exit_0_without_blocking_findings(tmp_path):
    target = tmp_path / "sin_codigo"
    target.mkdir()
    (target / "README.txt").write_text("sin codigo fuente analizable", encoding="utf-8")
    output = tmp_path / "reports"
    result = runner.invoke(app, ["scan", str(target), "--format", "json", "--output", str(output)])
    assert result.exit_code == 0
    report = json.loads((output / "analisis.json").read_text(encoding="utf-8"))
    assert report["status"] == "PASSED"
    assert report["summary"]["potential_findings"] == 0


def test_cli_scan_exit_1_with_blocking_findings(tmp_path):
    project = tmp_path / "vulnerable"
    (project / "api-service" / "src").mkdir(parents=True)
    (project / "api-service" / "package.json").write_text("{}", encoding="utf-8")
    (project / "api-service" / "src" / "orders.controller.ts").write_text(
        VULNERABLE_SNIPPET, encoding="utf-8"
    )
    output = tmp_path / "reports"
    result = runner.invoke(
        app, ["scan", str(project), "--format", "json", "--output", str(output), "--threshold", "0.5"]
    )
    assert result.exit_code == 1
    report = json.loads((output / "analisis.json").read_text(encoding="utf-8"))
    assert report["status"] == "BLOCKED"
    assert report["summary"]["potential_findings"] > 0



def test_cli_scan_exit_2_on_error(tmp_path):
    result = runner.invoke(app, ["scan", str(tmp_path / "no-existe"), "--format", "json"])
    assert result.exit_code == 2


def test_cli_scan_exit_2_when_files_list_missing(tmp_path):
    result = runner.invoke(
        app,
        ["scan", str(tmp_path), "--files", str(tmp_path / "faltante.txt"), "--format", "json"],
    )
    assert result.exit_code == 2

