# Implementación de un pipeline DevSecOps para la detección automatizada de vulnerabilidades mediante minería de datos y GitHub Actions en arquitecturas de microservicios

**Proyecto Integrador II — `devsecops-microguard-LlChS`**

## 1. Encabezado y Resumen Ejecutivo

Este repositorio implementa un pipeline **DevSecOps** automatizado que integra el modelo de minería de datos **MicroGuard** (metodología **SEMMA**) con **GitHub Actions** para detectar y clasificar vulnerabilidades en arquitecturas de microservicios, bajo los estándares **OWASP Top 10:2025** y **OWASP API Security Top 10:2023**.

El flujo de trabajo aplica una gobernanza estricta de ramas (`feature/* -> dev -> test -> main`), ejecuta análisis de seguridad incrementales sobre los archivos modificados en cada Pull Request, habilita pruebas progresivas (build, unitarias, integración, API y autenticación) según la rama destino y notifica los bloqueos mediante **Telegram Bot API** con tolerancia a fallos, garantizando que un error de notificación nunca altere el resultado del control de seguridad.

- **Diagrama y detalle arquitectónico completo:** [`docs/arquitectura.md`](docs/arquitectura.md)
- **Pipeline CI/CD:** [`.github/workflows/devsecops.yml`](.github/workflows/devsecops.yml)
- **Propietarios de código:** [`.github/CODEOWNERS`](.github/CODEOWNERS)

### Flujo de alto nivel

```mermaid
flowchart LR
    FEAT["feature/*"] -->|"Pull Request<br/>MicroGuard incremental + build + unitarias"| DEV["dev"]
    DEV -->|"Pull Request<br/>MicroGuard + build + unitarias + integración/API/E2E"| TEST["test"]
    TEST -->|"Pull Request<br/>MicroGuard + escaneo final completo"| MAIN["main"]

    FEAT -.->|"Bloqueado"| BLOCK["Flujos no permitidos"]
    DEV -.->|"Bloqueado"| BLOCK
    BLOCK -->|"feature/* -> test<br/>feature/* -> main<br/>dev -> main<br/>push directo"| X["Integración rechazada"]
```

---

## 2. Estructura del Repositorio

```text
devsecops-microguard-LlChS/
├── .github/
│   ├── CODEOWNERS                 # Revisores obligatorios para rutas críticas
│   └── workflows/
│       └── devsecops.yml          # Orquestador CI/CD del pipeline DevSecOps
├── src/microguard/                # Paquete Python de la CLI y el motor de análisis
│   ├── cli.py                     # Comando `microguard scan` y códigos de salida
│   ├── core/
│   │   ├── engine.py              # Inferencia ML y exportación de reportes JSON/HTML
│   │   └── scanner.py             # Descubrimiento de microservicios y extracción de código
│   └── ml/
│       └── features.py            # Normalización y extracción de señales sintácticas
├── models/                        # Artefactos entrenados (SEMMA)
│   ├── binary_classifier.joblib   # RandomForest: vulnerable / seguro
│   ├── multilabel_classifier.joblib # LogisticRegression OVR: categorías OWASP
│   ├── label_binarizer.joblib
│   └── model_metadata.json
├── mappings/
│   └── cwe_owasp_map.json         # Traducción CWE -> OWASP, severidad y remediación
├── scripts/
│   ├── notify_telegram.py         # Notificador tolerante a fallos (Telegram Bot API)
│   ├── build_dataset.py           # Construcción del dataset
│   ├── run_eda.py                 # Análisis exploratorio
│   ├── run_modify.py              # Modificación/limpieza del dataset
│   └── train_and_assess.py        # Entrenamiento y evaluación de modelos
├── docs/
│   ├── arquitectura.md            # Arquitectura DevSecOps y decisiones de diseño
│   ├── Proyecto_integrador_segundo_parciall.md
│   ├── lab-mineria-datos/         # Informe técnico y guía de presentación
│   └── evidencias/                # Evidencias de ejecución de escenarios
├── reports/
│   ├── analisis.json              # Reporte estructurado del último escaneo
│   ├── analisis.html              # Reporte legible del último escaneo
│   ├── assess/                    # Métricas y matrices de evaluación de modelos
│   ├── eda/                       # Figuras del análisis exploratorio
│   └── evidencias/                # Reportes de evidencia por escenario
├── tests/
│   ├── test_microguard.py         # Pruebas de CLI, escaneo incremental y códigos de salida
│   └── fixtures/
│       ├── SecureShop-JLlM/       # api-gateway, ms-users, ms-products, ms-orders
│       └── secure-chat-proyecto-DJF/ # ms-auth-nestjs, ms-stego-nestjs
├── data/                          # Datasets de entrenamiento/validación/prueba
├── notebooks/                     # Cuadernos SEMMA (01_sample a 05_assess)
└── pyproject.toml                 # Empaquetado, dependencias y entrypoint `microguard`
```

| Directorio / archivo                       | Propósito                                                                                                                  |
| :----------------------------------------- | :------------------------------------------------------------------------------------------------------------------------- |
| `src/microguard/`                          | Implementación de la CLI, descubrimiento de microservicios, extracción de fragmentos, inferencia y generación de reportes. |
| `models/`                                  | Modelos serializados (`joblib`) y metadatos; si fallan al cargar o inferir, la CLI retorna código `2` (fail-closed).       |
| `mappings/`                                | Mapa CWE/OWASP con severidad, justificación y remediación por categoría.                                                   |
| `scripts/`                                 | Automatizaciones de minería de datos y el notificador de Telegram.                                                         |
| `.github/workflows/devsecops.yml`          | Pipeline con validación de ramas, MicroGuard, build, pruebas progresivas y escaneo final.                                  |
| `.github/CODEOWNERS`                       | Revisión obligatoria de workflows, modelos y código del motor.                                                             |
| `tests/fixtures/SecureShop-JLlM/`          | Arquitectura de microservicios NestJS con Docker Compose y `verify-secureshop.sh`.                                         |
| `tests/fixtures/secure-chat-proyecto-DJF/` | Microservicios NestJS con PostgreSQL y suite E2E de autenticación.                                                         |
| `docs/`                                    | Arquitectura, informe del proyecto y evidencias.                                                                           |
| `reports/`                                 | Reportes generados por MicroGuard y resultados de evaluación/EDA.                                                          |

---

## 3. Requisitos e Instalación Local

### Prerrequisitos

- **Python 3.11+** (el paquete declara `requires-python >= 3.10`; el pipeline usa 3.11).
- **Node.js 24** y `npm` (para los microservicios NestJS).
- **Docker** y **Docker Compose** (pruebas de integración y E2E).
- **Git**.

### Clonar e instalar

```bash
git clone <URL_DEL_REPOSITORIO>
cd devsecops-microguard-LlChS
python -m venv .venv
```

Activar el entorno virtual:

```powershell
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

```bash
# Linux / macOS
source .venv/bin/activate
```

Instalar MicroGuard:

```bash
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

> `pip install -e .` instala solo la CLI; `pip install -e ".[dev]"` añade `pytest` para ejecutar la suite local.

Verificar la instalación:

```bash
microguard version
microguard --help
```

---

## 4. Uso de la CLI `microguard` y Códigos de Salida

### Escaneo completo

```bash
microguard scan . --threshold 0.80 --output ./reports
```

### Escaneo incremental (archivos modificados)

```bash
git diff --name-only origin/dev...HEAD > changed_files.txt

microguard scan \
  --files changed_files.txt \
  --commit "$(git rev-parse HEAD)" \
  --branch-source "feature/mi-cambio" \
  --branch-target "dev" \
  --pr-number "42" \
  --repo-name "org/devsecops-microguard-LlChS" \
  --threshold 0.80 \
  --output ./reports
```

Opciones principales:

| Opción                                                                         | Descripción                                                                   | Valor por defecto   |
| :----------------------------------------------------------------------------- | :---------------------------------------------------------------------------- | :------------------ |
| `TARGET` (argumento)                                                           | Directorio raíz del proyecto de microservicios.                               | `.`                 |
| `--files`                                                                      | Archivo de texto con rutas modificadas (una por línea o separadas por comas). | Escaneo completo    |
| `--standards`                                                                  | Estándares OWASP a evaluar.                                                   | `owasp2025,api2023` |
| `--format`                                                                     | Formatos de salida.                                                           | `json,html`         |
| `--threshold` / `-t`                                                           | Umbral de confianza del clasificador binario.                                 | `0.80`              |
| `--output`                                                                     | Directorio de salida de reportes.                                             | `./reportes`        |
| `--commit`, `--branch-source`, `--branch-target`, `--pr-number`, `--repo-name` | Contexto de la ejecución para el encabezado del reporte.                      | Vacío               |

### Códigos de salida

| Código  | Significado                                    | Estado del reporte   | Acción esperada                                       |
| :-----: | :--------------------------------------------- | :------------------- | :---------------------------------------------------- |
| **`0`** | Análisis limpio, sin hallazgos bloqueantes.    | `PASSED`             | Permite continuar el pipeline.                        |
| **`1`** | Vulnerabilidades bloqueantes detectadas.       | `BLOCKED`            | Bloquea el merge y dispara la alerta de Telegram.     |
| **`2`** | Error preventivo del modelo o error operativo. | Sin reporte completo | Bloqueo preventivo (_fail-closed_) y alerta de fallo. |

### Estructura del reporte

`reports/analisis.json` contiene el encabezado de la ejecución, el resumen y los hallazgos:

```json
{
  "tool": "MicroGuard CLI v1.0",
  "status": "PASSED | BLOCKED",
  "repository": "org/repo",
  "commit": "sha-del-commit",
  "pull_request": "42",
  "branch_source": "feature/mi-cambio",
  "branch_target": "dev",
  "project": "microservicios",
  "timestamp": "2026-01-01 00:00:00",
  "standards_evaluated": ["owasp2025", "api2023"],
  "non_evaluated_categories": ["..."],
  "severity_summary": { "Crítica": 0, "Alta": 1, "Media": 0, "Baja": 0 },
  "summary": {
    "microservices_count": 6,
    "microservices": ["api-gateway", "ms-users"],
    "files_analyzed": 120,
    "potential_findings": 1,
    "blocking_findings": 1,
    "total_findings": 1,
    "severity_summary": { "Crítica": 0, "Alta": 1, "Media": 0, "Baja": 0 }
  },
  "findings": [
    {
      "id": "HALLAZGO-001",
      "service": "ms-users",
      "file": "src/users/users.service.ts",
      "line": 42,
      "problem": "Construcción dinámica de consultas SQL",
      "evidence": "...",
      "owasp_2025": "A01:2025",
      "owasp_api_2023": "API1:2023",
      "cwe_id": "CWE-89",
      "confidence": 0.97,
      "severity": "Alta",
      "severity_justification": "Severidad Alta determinada por impacto técnico de CWE-89.",
      "remediation": "...",
      "status": "Requiere verificación"
    }
  ]
}
```

`reports/analisis.html` presenta la misma información en una vista legible para revisión técnica y adjunto a las evidencias.

---

## 5. Configuración en GitHub (Secrets, Rulesets y CODEOWNERS)

### Secrets requeridos

En **Settings > Secrets and variables > Actions**:

| Secret               | Uso                                                |
| :------------------- | :------------------------------------------------- |
| `TELEGRAM_BOT_TOKEN` | Token del bot de Telegram que publica las alertas. |
| `TELEGRAM_CHAT_ID`   | Identificador del chat o grupo destino.            |

> El notificador consume únicamente estos secrets y siempre finaliza con `sys.exit(0)`: un fallo de red o de credenciales de Telegram no desbloquea ni altera el resultado del Pull Request (escenario E12).

### Repository Rulesets y protección de ramas

Configurar un ruleset para las ramas `dev`, `test` y `main` con:

- Bloqueo de `push` directo.
- Exigencia de Pull Request aprobado antes de integrar.
- Revisión obligatoria de los propietarios definidos en [`.github/CODEOWNERS`](.github/CODEOWNERS).
- Checks de estado requeridos:
  - `Validar flujo de ramas`
  - `MicroGuard - Analisis de cambios`
  - `MicroGuard - Analisis final (main)` (para `main`)
- Descarte de aprobaciones obsoletas ante nuevos commits.

### CODEOWNERS

```text
/.github/workflows/ @JersonLlM23
/models/ @JersonLlM23
/src/microguard/ @JersonLlM23
```

### Controles progresivos por etapa

| Rama destino | Origen permitido | Jobs ejecutados                                                                                              | Alcance del control                                                                                                    |
| :----------- | :--------------- | :----------------------------------------------------------------------------------------------------------- | :--------------------------------------------------------------------------------------------------------------------- |
| **`dev`**    | `feature/*`      | `validate-branch` → `security-scan` (incremental) + `build-and-unit`                                         | Seguridad temprana (_Shift-Left_) sobre archivos modificados, compilación y pruebas unitarias de los 6 microservicios. |
| **`test`**   | `dev`            | `validate-branch` → `security-scan` + `build-and-unit` → `integration-secureshop` y `integration-securechat` | Todo lo anterior más Docker Compose, PostgreSQL aislado, llaves RSA efímeras y pruebas funcionales/API/E2E reales.     |
| **`main`**   | `test`           | `validate-branch` → `security-scan` (incremental) → `final-security-scan` (`microguard scan .`)              | Verificación integral del repositorio antes de la liberación, con bloqueo preventivo ante códigos `1` o `2`.           |

---

## 6. Matriz de Validación de Escenarios (`E01` – `E12`)

Evidencias: [`docs/evidencias/`](docs/evidencias/) · [`reports/evidencias/`](reports/evidencias/)

| Escenario | Flujo probado                                                             | Resultado esperado                                   | Estado                   | Evidencias                                                |
| :-------: | :------------------------------------------------------------------------ | :--------------------------------------------------- | :----------------------- | :-------------------------------------------------------- |
|  **E01**  | Solicitud desde `feature/*` hacia `dev` sin hallazgos bloqueantes.        | Controles exitosos y merge habilitado.               | **Completado**           | [docs](docs/evidencias/) · [reports](reports/evidencias/) |
|  **E02**  | Solicitud desde `feature/*` hacia `dev` con vulnerabilidades bloqueantes. | Merge bloqueado y notificación enviada.              | **Pendiente de captura** | [docs](docs/evidencias/) · [reports](reports/evidencias/) |
|  **E03**  | Solicitud desde `feature/*` hacia `test`.                                 | Integración bloqueada.                               | **Pendiente de captura** | [docs](docs/evidencias/) · [reports](reports/evidencias/) |
|  **E04**  | Solicitud desde `feature/*` hacia `main`.                                 | Integración bloqueada.                               | **Pendiente de captura** | [docs](docs/evidencias/) · [reports](reports/evidencias/) |
|  **E05**  | Solicitud desde `dev` hacia `main`.                                       | Integración bloqueada.                               | **Completado**           | [docs](docs/evidencias/) · [reports](reports/evidencias/) |
|  **E06**  | Solicitud desde `dev` hacia `test` con controles exitosos.                | Promoción habilitada.                                | **Completado**           | [docs](docs/evidencias/) · [reports](reports/evidencias/) |
|  **E07**  | Solicitud desde `test` hacia `main` con controles exitosos.               | Integración final habilitada.                        | **Completado**           | [docs](docs/evidencias/) · [reports](reports/evidencias/) |
|  **E08**  | Fallo durante la ejecución del modelo.                                    | Bloqueo preventivo del merge.                        | **Pendiente de captura** | [docs](docs/evidencias/) · [reports](reports/evidencias/) |
|  **E09**  | Fallo durante las pruebas automatizadas.                                  | Integración bloqueada.                               | **Pendiente de captura** | [docs](docs/evidencias/) · [reports](reports/evidencias/) |
|  **E10**  | Corrección de vulnerabilidades y registro de un nuevo commit.             | Nueva ejecución del pipeline.                        | **Completado**           | [docs](docs/evidencias/) · [reports](reports/evidencias/) |
|  **E11**  | Intento de `push` directo a una rama protegida.                           | Operación rechazada.                                 | **Pendiente de captura** | [docs](docs/evidencias/) · [reports](reports/evidencias/) |
|  **E12**  | Fallo en el envío de una notificación mediante Telegram.                  | Error registrado sin modificar el bloqueo del merge. | **Pendiente de captura** | [docs](docs/evidencias/) · [reports](reports/evidencias/) |

> **Completados:** E01, E05, E06, E07 y E10. **Pendientes de captura:** E02, E03, E04, E08, E09, E11 y E12.

<!-- E10: verificacion de remediacion en pipeline -->
