import os
import re
from pathlib import Path
from dataclasses import dataclass
from typing import List, Dict

SERVICE_MARKERS = {"package.json", "pom.xml", "build.gradle", "requirements.txt", "Dockerfile"}
SUPPORTED_EXTENSIONS = {".ts", ".js", ".java", ".yml", ".yaml"}
IGNORE_DIRS = {".git", "node_modules", ".venv", "venv", "target", "dist", "build", "__pycache__", ".idea", ".vscode", "postman", "test", "__tests__", "e2e", "coverage"}


@dataclass
class CodeUnit:
    service_name: str
    file_path: str
    line_number: int
    language: str
    snippet: str


def discover_microservices(root_dir: Path) -> Dict[str, Path]:
    """Identifica los microservicios a partir de sus descriptores de proyecto."""
    services: Dict[str, Path] = {}
    for current_root, dirs, files in os.walk(root_dir):
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
        current_path = Path(current_root)
        if any(marker in files for marker in SERVICE_MARKERS):
            rel = current_path.relative_to(root_dir)
            if str(rel) == ".":
                svc_name = root_dir.name
                svc_path = root_dir
            else:
                svc_name = current_path.name
                svc_path = current_path
            if svc_name not in services:
                services[svc_name] = svc_path
    if not services:
        services[root_dir.name] = root_dir
    return services


def _detect_language(file_path: Path) -> str:
    if file_path.name == "Dockerfile" or file_path.name.startswith("Dockerfile."):
        return "dockerfile"
    ext = file_path.suffix.lower()
    if ext in {".ts", ".js"}:
        return "typescript"
    if ext == ".java":
        return "java"
    if ext in {".yml", ".yaml"}:
        return "yaml"
    return "unknown"


def _extract_code_blocks(content: str, language: str) -> List[tuple[int, str]]:
    """Divide el archivo en bloques lógicos (funciones/endpoints o secciones config) con su línea inicial."""
    lines = content.splitlines()
    if not lines:
        return []

    if language in {"dockerfile", "yaml"}:
        return [(1, "\n".join(lines[:120]))]

    blocks: List[tuple[int, str]] = []
    # Detectar inicios de endpoints, métodos o clases en TS/Java
    pattern = re.compile(
        r"^\s*(@(Get|Post|Put|Patch|Delete|GetMapping|PostMapping|PutMapping|DeleteMapping|ExceptionHandler|Service|RestController|Controller)\b|"
        r"(public|private|protected|async)\s+[\w<>\[\],\s]+\s*\()"
    )

    indices = [idx for idx, line in enumerate(lines) if pattern.search(line)]
    if not indices:
        # Si no hay decoradores/métodos explícitos, analizar en ventanas de 25 líneas
        for start in range(0, len(lines), 25):
            chunk = "\n".join(lines[start:start + 25]).strip()
            if len(chunk) >= 30:
                blocks.append((start + 1, chunk))
        return blocks

    for idx in indices:
        line_text = lines[idx].strip()
        # Evitar capturar firmas aisladas de métodos privados o imports
        if line_text.startswith("private ") and "@" not in lines[max(0, idx - 2)]:
            continue
        start = max(0, idx - 2)
        end = min(len(lines), idx + 16)
        chunk = "\n".join(lines[start:end]).strip()
        if len(chunk) >= 35 and not chunk.startswith("import "):
            blocks.append((start + 1, chunk))

    return blocks


def _is_ignored(fpath: Path, root_dir: Path) -> bool:
    try:
        rel = fpath.relative_to(root_dir)
    except ValueError:
        return False
    return any(part in IGNORE_DIRS for part in rel.parts[:-1])


def _is_test_file(fname: str) -> bool:
    return any(fname.endswith(suffix) for suffix in (".spec.ts", ".test.ts", ".spec.js", ".test.js")) or "vitest.config" in fname


def _service_for_file(root_dir: Path, services: Dict[str, Path], fpath: Path) -> str:
    """Determina el microservicio de un archivo según su carpeta padre."""
    resolved_root = root_dir.resolve()
    resolved_file = fpath.resolve()
    best_name = None
    best_len = -1
    for svc_name, svc_path in services.items():
        try:
            resolved_file.relative_to(svc_path.resolve())
        except ValueError:
            continue
        depth = len(svc_path.resolve().parts)
        if depth > best_len:
            best_len = depth
            best_name = svc_name
    if best_name is not None:
        return best_name
    try:
        rel = resolved_file.relative_to(resolved_root)
    except ValueError:
        return root_dir.name
    if len(rel.parts) > 1 and rel.parts[0] in services:
        return rel.parts[0]
    return root_dir.name


def _units_from_file(fpath: Path, rel_path: Path, svc_name: str) -> List[CodeUnit]:
    lang = _detect_language(fpath)
    if lang == "unknown":
        return []
    content = fpath.read_text(encoding="utf-8", errors="ignore")
    units: List[CodeUnit] = []
    for line_num, snippet in _extract_code_blocks(content, lang):
        units.append(CodeUnit(
            service_name=svc_name,
            file_path=str(rel_path).replace("\\", "/"),
            line_number=line_num,
            language=lang,
            snippet=snippet
        ))
    return units


def scan_repository(root_dir: Path) -> tuple[List[str], int, List[CodeUnit]]:
    """Escanea el repositorio completo y retorna servicios, total de archivos y unidades extraídas."""
    services = discover_microservices(root_dir)
    units: List[CodeUnit] = []
    analyzed_files = 0

    for current_root, dirs, files in os.walk(root_dir):
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
        for fname in files:
            if _is_test_file(fname):
                continue
            fpath = Path(current_root) / fname
            lang = _detect_language(fpath)
            if lang == "unknown":
                continue

            analyzed_files += 1
            rel_path = fpath.relative_to(root_dir)
            svc_name = _service_for_file(root_dir, services, fpath)

            try:
                content = fpath.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue

            for line_num, snippet in _extract_code_blocks(content, lang):
                units.append(CodeUnit(
                    service_name=svc_name,
                    file_path=str(rel_path).replace("\\", "/"),
                    line_number=line_num,
                    language=lang,
                    snippet=snippet
                ))

    return sorted(services.keys()), analyzed_files, units


def read_changed_paths(files_file: Path) -> List[str]:
    """Lee rutas modificadas desde un archivo de texto (una por línea o separadas por comas)."""
    if not files_file.exists() or not files_file.is_file():
        raise FileNotFoundError(f"No existe el archivo de rutas modificadas: {files_file}")
    raw = files_file.read_text(encoding="utf-8", errors="ignore")
    normalized = raw.replace("\r", "\n").replace("\n", ",")
    paths = []
    for chunk in normalized.split(","):
        candidate = chunk.strip().strip('"').strip("'")
        if candidate:
            paths.append(candidate)
    return paths


def scan_changed_files(root_dir: Path, changed_paths: List[str]) -> tuple[List[str], int, List[CodeUnit]]:
    """Analiza únicamente los archivos indicados, detectando su microservicio por carpeta padre."""
    services = discover_microservices(root_dir)
    resolved_root = root_dir.resolve()
    units: List[CodeUnit] = []
    analyzed_files = 0
    affected_services = set()

    for raw_path in changed_paths:
        candidate = Path(raw_path)
        fpath = candidate if candidate.is_absolute() else (root_dir / raw_path)
        fpath = fpath.resolve()
        try:
            rel_path = fpath.relative_to(resolved_root)
        except ValueError:
            continue
        if not fpath.is_file() or _is_ignored(fpath, resolved_root) or _is_test_file(fpath.name):
            continue
        lang = _detect_language(fpath)
        if lang == "unknown":
            continue

        analyzed_files += 1
        svc_name = _service_for_file(root_dir, services, fpath)
        affected_services.add(svc_name)
        units.extend(_units_from_file(fpath, rel_path, svc_name))

    return sorted(affected_services), analyzed_files, units