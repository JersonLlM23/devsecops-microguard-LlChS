# Arquitectura DevSecOps — `devsecops-microguard-LlChS`

Este documento describe la arquitectura DevSecOps implementada en el repositorio `devsecops-microguard-LlChS`, integrando gobernanza de ramas, análisis estático incremental basado en minería de datos (**MicroGuard**, metodología SEMMA), pruebas progresivas sobre arquitecturas de microservicios y alertas tolerantes a fallos mediante Telegram Bot API.

Volver al [README principal](../README.md).

---

## 1. Diagrama de Arquitectura DevSecOps

```mermaid
flowchart TB
    subgraph SG_LOCAL["1. Entorno Local del Desarrollador"]
        DEV_BRANCH["Creacion de rama feature/* desde dev"]
        DEV_COMMIT["Commits locales de codigo"]
        DEV_PUSH["git push origin feature/*"]
        DEV_BRANCH --> DEV_COMMIT --> DEV_PUSH
    end

    subgraph SG_REPO["2. Repositorio GitHub (devsecops-microguard-LlChS)"]
        RULESETS["Gobernanza: Repository Rulesets y .github/CODEOWNERS<br/>Proteccion en dev, test y main"]
        BR_FEAT(["Rama feature/*"])
        BR_DEV(["Rama dev"])
        BR_TEST(["Rama test"])
        BR_MAIN(["Rama main"])
        BLOCKED_FLOWS["Flujos bloqueados por politica<br/>feature/* hacia test o main<br/>dev hacia main | push directo"]

        DEV_PUSH -->|"Push al remoto"| BR_FEAT
        BR_FEAT -->|"PR permitido hacia dev"| BR_DEV
        BR_DEV -->|"PR permitido hacia test"| BR_TEST
        BR_TEST -->|"PR permitido hacia main"| BR_MAIN

        BR_FEAT -.->|"Bloqueado por Rulesets y CI"| BLOCKED_FLOWS
        BR_DEV -.->|"Bloqueado hacia main"| BLOCKED_FLOWS
        RULESETS --- BR_DEV
        RULESETS --- BR_TEST
        RULESETS --- BR_MAIN
    end

    subgraph SG_MICRO["3. Microservicios Evaluados (tests/fixtures/)"]
        SVC_SHOP["SecureShop-JLlM<br/>api-gateway | ms-users<br/>ms-products | ms-orders"]
        SVC_CHAT["secure-chat-proyecto-DJF<br/>ms-auth-nestjs | ms-stego-nestjs"]
    end

    subgraph SG_PIPELINE["4. Pipeline GitHub Actions (.github/workflows/devsecops.yml)"]
        JOB_VALIDATE["Job: validate-branch<br/>Control estricto origen hacia destino"]
        DEC_BRANCH{"Flujo de ramas<br/>permitido?"}
        FAIL_BRANCH["PR bloqueado<br/>Exit 1 en validate-branch"]

        JOB_SCAN["Job: security-scan<br/>Extraccion incremental con git diff<br/>Ejecucion CLI microguard scan --files"]
        SEMMA_MODELS["Modelos SEMMA en models/<br/>RandomForest y LogisticRegression_OVR<br/>Mapeos OWASP Top 10:2025 y API 2023 en mappings/"]
        ART_INC["Artifact: microguard-security-reports<br/>reports/analisis.json y analisis.html"]
        DEC_EXIT{"Codigo de salida<br/>MicroGuard"}

        EXIT_0["Codigo 0: Limpio<br/>Sin hallazgos bloqueantes"]
        EXIT_1["Codigo 1: Hallazgos bloqueantes<br/>Merge bloqueado"]
        EXIT_2["Codigo 2: Fallo preventivo del modelo<br/>Merge bloqueado fail-closed"]

        DEC_TARGET{"Rama destino<br/>del PR?"}
        JOB_BUILD["Job: build-and-unit<br/>Matrix de 6 microservicios<br/>npm ci, npm run build y npm test"]
        JOB_INT["Jobs progresivos en test<br/>integration-secureshop y integration-securechat<br/>Docker Compose, PostgreSQL, llaves RSA y E2E"]
        JOB_FINAL["Job: final-security-scan<br/>Escaneo completo microguard scan .<br/>Artifact: microguard-final-reports"]
        DEC_FINAL{"Codigo de salida<br/>escaneo final"}
        MERGE_OK["Checks aprobados<br/>Listo para revision CODEOWNERS y Merge"]

        JOB_VALIDATE --> DEC_BRANCH
        DEC_BRANCH -->|"No"| FAIL_BRANCH
        DEC_BRANCH -->|"Si"| JOB_SCAN
        DEC_BRANCH -->|"Si y destino dev o test"| JOB_BUILD

        SEMMA_MODELS -->|"Clasificacion y mapeo CWE/OWASP"| JOB_SCAN
        SVC_SHOP -.->|"Archivos analizados"| JOB_SCAN
        SVC_CHAT -.->|"Archivos analizados"| JOB_SCAN

        JOB_SCAN -->|"if: always"| ART_INC
        JOB_SCAN --> DEC_EXIT

        DEC_EXIT -->|"0"| EXIT_0
        DEC_EXIT -->|"1"| EXIT_1
        DEC_EXIT -->|"2"| EXIT_2

        EXIT_0 --> DEC_TARGET
        JOB_BUILD -->|"Exito en dev"| DEC_TARGET
        JOB_BUILD -->|"Exito en test"| JOB_INT
        JOB_INT -->|"Exito en test"| DEC_TARGET

        DEC_TARGET -->|"dev o test"| MERGE_OK
        DEC_TARGET -->|"main"| JOB_FINAL
        SEMMA_MODELS -->|"Validacion integral"| JOB_FINAL
        JOB_FINAL --> DEC_FINAL
        DEC_FINAL -->|"0"| MERGE_OK
        DEC_FINAL -->|"1"| EXIT_1
        DEC_FINAL -->|"2"| EXIT_2

        SVC_SHOP -.->|"Build, unitarias e integracion"| JOB_BUILD
        SVC_CHAT -.->|"Build, unitarias y auth E2E"| JOB_BUILD
    end

    subgraph SG_NOTIFY["5. Notificaciones y Secretos (Telegram Bot API)"]
        GH_SECRETS["GitHub Secrets<br/>TELEGRAM_BOT_TOKEN<br/>TELEGRAM_CHAT_ID"]
        NOTIFY_PY["scripts/notify_telegram.py<br/>continue-on-error: true y sys.exit 0<br/>Tolerancia a fallos sin alterar bloqueo"]
        TG_API["Telegram Bot API<br/>Alerta HTML al grupo DevSecOps"]

        GH_SECRETS -->|"Variables de entorno seguras"| NOTIFY_PY
        NOTIFY_PY -->|"HTTPS POST sendMessage"| TG_API
    end

    BR_DEV -->|"PR feature/* hacia dev"| JOB_VALIDATE
    BR_TEST -->|"PR dev hacia test"| JOB_VALIDATE
    BR_MAIN -->|"PR test hacia main"| JOB_VALIDATE

    EXIT_1 -->|"Dispara alerta si scan_exit != 0"| NOTIFY_PY
    EXIT_2 -->|"Dispara alerta si scan_exit != 0"| NOTIFY_PY

    classDef branchProtected fill:#dbeafe,stroke:#1d4ed8,stroke-width:2px,color:#0f172a
    classDef branchTemp fill:#f1f5f9,stroke:#475569,stroke-width:1.5px,color:#0f172a
    classDef blocked fill:#fee2e2,stroke:#dc2626,stroke-width:2px,color:#7f1d1d
    classDef success fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#14532d
    classDef warn fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#78350f
    classDef job fill:#eff6ff,stroke:#2563eb,stroke-width:1.5px,color:#1e293b
    classDef asset fill:#f3e8ff,stroke:#7c3aed,stroke-width:1.5px,color:#2e1065

    class BR_DEV,BR_TEST,BR_MAIN branchProtected
    class BR_FEAT branchTemp
    class BLOCKED_FLOWS,FAIL_BRANCH,EXIT_1,EXIT_2 blocked
    class EXIT_0,MERGE_OK success
    class DEC_BRANCH,DEC_EXIT,DEC_TARGET,DEC_FINAL warn
    class JOB_VALIDATE,JOB_SCAN,JOB_BUILD,JOB_INT,JOB_FINAL job
    class SEMMA_MODELS,GH_SECRETS,RULESETS asset
```

---

## 2. Tabla Resumida de Componentes

| Componente | Ubicación en el repo | Responsabilidad | Controles de seguridad |
| :--- | :--- | :--- | :--- |
| **Gobernanza de ramas y revisores** | [`.github/CODEOWNERS`](../.github/CODEOWNERS) y GitHub Repository Rulesets | Exigir revisión de propietarios para cambios críticos y restringir la promoción de ramas (`dev`, `test`, `main`). | Bloqueo de `push` directo, exigencia de Pull Request aprobado y revisión obligatoria en `/.github/workflows/`, `/models/` y `/src/microguard/` asignada a `@JersonLlM23`. |
| **Orquestador CI/CD DevSecOps** | [`.github/workflows/devsecops.yml`](../.github/workflows/devsecops.yml) | Orquestar la validación de ramas, análisis incremental/completo con MicroGuard, compilación, pruebas progresivas, carga de artifacts y notificaciones. | Permisos mínimos `contents: read`, `concurrency` por número de PR con `cancel-in-progress: true`, ejecución encadenada por `needs` y puerta obligatoria `validate-branch`. |
| **Validación de flujo de ramas** | Job `validate-branch` en [`.github/workflows/devsecops.yml`](../.github/workflows/devsecops.yml) | Verificar la regla estricta de promoción: `feature/* → dev`, `dev → test`, `test → main`. | Rechazo inmediato (`exit 1`) ante cualquier salto de rama (`feature/* → test`, `feature/* → main`, `dev → main`). |
| **CLI y motor MicroGuard** | [`src/microguard/cli.py`](../src/microguard/cli.py), [`src/microguard/core/scanner.py`](../src/microguard/core/scanner.py), [`src/microguard/core/engine.py`](../src/microguard/core/engine.py) | Descubrir microservicios, extraer bloques de código de archivos modificados (`--files`) o completos (`.`), ejecutar inferencia ML y generar `analisis.json` y `analisis.html`. | Umbral de confianza binario (`--threshold 0.80`), filtro multietiqueta (`>= 0.30`) para reducir falsos positivos, desacoplamiento de severidad vía CWE y códigos de salida deterministas (`0`, `1`, `2`). |
| **Extractor de características ML** | [`src/microguard/ml/features.py`](../src/microguard/ml/features.py) | Normalizar literales (`CodeNormalizer`) y extraer 14 señales sintácticas de seguridad (`SecuritySyntacticExtractor`) combinadas con TF-IDF. | Detección de SQL dinámico, comandos de sistema, HTTP saliente (SSRF), criptografía débil, secretos hardcodeados y ausencia de guards o verificación de propiedad (BOLA). |
| **Modelos SEMMA entrenados** | [`models/`](../models/) (`binary_classifier.joblib`, `multilabel_classifier.joblib`, `label_binarizer.joblib`, [`model_metadata.json`](../models/model_metadata.json)) | Clasificar fragmentos vulnerables (`RandomForest`) y asignar categorías OWASP (`LogisticRegression_OVR`). | Versionado bajo control de `CODEOWNERS`; si algún artefacto del modelo falla al cargar o inferir, la CLI retorna código `2` (bloqueo preventivo). |
| **Mapeo CWE y OWASP** | [`mappings/cwe_owasp_map.json`](../mappings/cwe_owasp_map.json) | Traducir las predicciones del modelo hacia **OWASP Top 10:2025**, **OWASP API Security Top 10:2023**, identificadores CWE, severidad y remediación. | Trazabilidad estándar de cada hallazgo y declaración explícita de categorías no evaluables por análisis estático (`NON_EVALUATED_CATEGORIES`). |
| **Microservicios SecureShop** | [`tests/fixtures/SecureShop-JLlM/`](../tests/fixtures/SecureShop-JLlM/) (`api-gateway`, `ms-users`, `ms-products`, `ms-orders`) | Suite de microservicios objetivo validada en `build-and-unit` e `integration-secureshop` (Docker Compose). | Compilación y pruebas unitarias por servicio en `dev`/`test`; pruebas funcionales, de API y autenticación sobre el API Gateway (`verify-secureshop.sh`) en `test`. |
| **Microservicios Secure Chat** | [`tests/fixtures/secure-chat-proyecto-DJF/`](../tests/fixtures/secure-chat-proyecto-DJF/) (`ms-auth-nestjs`, `ms-stego-nestjs`) | Suite de microservicios NestJS validada en `build-and-unit` e `integration-securechat`. | Compilación y pruebas unitarias en `dev`/`test`; pruebas E2E de autenticación con PostgreSQL aislado y generación efímera de llaves RSA-2048 en `test`. |
| **Notificador Telegram** | [`scripts/notify_telegram.py`](../scripts/notify_telegram.py) | Formatear el resumen del reporte JSON (actor, PR, commit, ramas, microservicios, hallazgos y enlace al run) y enviarlo vía Telegram Bot API. | Consumo exclusivo de `TELEGRAM_BOT_TOKEN` y `TELEGRAM_CHAT_ID` desde GitHub Secrets, escape HTML contra inyección en mensajes, `continue-on-error: true` y `sys.exit(0)` garantizado. |
| **Reportes y Artifacts** | `./reports/analisis.json` y `./reports/analisis.html` | Persistir la evidencia técnica de cada escaneo en los artifacts `microguard-security-reports` y `microguard-final-reports`. | Publicación garantizada mediante `if: always()` incluso cuando el PR es bloqueado por códigos `1` o `2`. |

---

## 3. Flujo de Decisión por Códigos de Salida (`0`, `1`, `2`)

La CLI `microguard scan` comunica el resultado del análisis mediante tres códigos de salida evaluados en los jobs `security-scan` (incremental por `git diff` en `dev`, `test` y `main`) y `final-security-scan` (escaneo completo en `main`):

| Código de salida | Significado | Estado del reporte | Acción del pipeline en `devsecops.yml` | Notificación Telegram | Decisión sobre el Merge |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **`0`** | **Análisis limpio** | `PASSED` (`0` hallazgos bloqueantes) | Sube artifacts (`if: always()`), omite el paso de bloqueo (`scan_exit != '0'` es falso) y habilita el flujo hacia `build-and-unit`, integración o `main`. | No se envía alerta. | **Permitido** (sujeto al resto de jobs obligatorios y `CODEOWNERS`). |
| **`1`** | **Vulnerabilidades bloqueantes detectadas** | `BLOCKED` (`>= 1` hallazgo sobre el umbral) | Ejecuta `scripts/notify_telegram.py`, sube `analisis.json` y `analisis.html` como artifacts y falla el job con `exit 1`. | **Activa** (`scan_exit != '0'`). Consume `TELEGRAM_BOT_TOKEN` y `TELEGRAM_CHAT_ID` desde GitHub Secrets con `continue-on-error: true`. | **Bloqueado**. Un fallo de red o credenciales en Telegram **no** altera el bloqueo del PR. |
| **`2`** | **Fallo preventivo del modelo / error operativo** | Sin reporte completo o interrupción antes de clasificar | Sube los artifacts disponibles (`if: always()`) y falla el job mediante `scan_exit != '0'` (`exit 2`, política *fail-closed*). | **Activa** (`scan_exit != '0'`). Envía una alerta de fallo preventivo que indica error en la ejecución del modelo de minería de datos, con `continue-on-error: true`. | **Bloqueado preventivamente** para evitar integrar código sin verificación de seguridad válida. |

---

## 4. Validación Progresiva según Rama Destino

| Rama destino del PR | Origen permitido | Jobs ejecutados en `.github/workflows/devsecops.yml` | Alcance del control |
| :--- | :--- | :--- | :--- |
| **`dev`** | `feature/*` | `validate-branch` → `security-scan` (incremental) + `build-and-unit` (6 microservicios) | Seguridad temprana (*Shift-Left*) sobre archivos modificados, compilación y pruebas unitarias. |
| **`test`** | `dev` | `validate-branch` → `security-scan` + `build-and-unit` → `integration-secureshop` & `integration-securechat` | Todo lo anterior más levantamiento real de servicios con Docker Compose, PostgreSQL, llaves RSA y pruebas API/E2E. |
| **`main`** | `test` | `validate-branch` → `security-scan` (incremental) → `final-security-scan` (`microguard scan .` completo) | Verificación integral de todo el repositorio previa a la liberación en producción. |
