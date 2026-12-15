# Guía de Ejecución en Vivo — Escenarios DevSecOps MicroGuard (E01–E12)

Esta guía contiene los comandos exactos en **PowerShell** y las acciones en **GitHub** para demostrar de forma ordenada todos los escenarios de validación del pipeline `DevSecOps MicroGuard`.

---

## Preparación Inicial (Entorno Limpio en `dev`)

Asegúrate de partir desde la rama `dev` actualizada antes de iniciar cualquier escenario:

```powershell
git checkout dev
git pull origin dev
```

---

## Bloque 1: Flujo de Desarrollo, Detección SAST, Remediación y Resiliencia (`feature/*` → `dev`)

### E01 — Integración limpia (`feature/*` → `dev` aprobado)
Crea una rama de trabajo limpia desde `dev` y abre un Pull Request sin vulnerabilidades.

```powershell
git checkout dev
git checkout -b feature/demo-e01
git commit --allow-empty -m "feat(e01): cambio limpio para validacion"
git push -u origin feature/demo-e01
```

* **Acción en GitHub:** Abrir Pull Request **`base: dev`** ← **`compare: feature/demo-e01`**.
* **Resultado esperado:** Aprueban `Validar flujo de ramas`, `MicroGuard - Analisis de cambios` y los 6 builds unitarios en verde. (Se puede hacer **Merge** a `dev` para dejar un commit nuevo listo para el Bloque 2).

---

### E02 — Código vulnerable bloqueado + alerta en Telegram (`feature/*` → `dev` rechazado)
Introduce una consulta SQL dinámica vulnerable en `ms-users` para activar el bloqueo de seguridad y la alerta en tiempo real.

```powershell
git checkout dev
git pull origin dev
git checkout -b feature/demo-e02
Add-Content -Path "tests/fixtures/SecureShop-JLlM/ms-users/src/app.service.ts" -Value "`nconst vulnSql = `"SELECT * FROM users WHERE id = '`" + req.params.id + `"'`";"
git add .
git commit -m "feat(e02): agregar consulta SQL dinamica vulnerable"
git push -u origin feature/demo-e02
```

* **Acción en GitHub:** Abrir Pull Request **`base: dev`** ← **`compare: feature/demo-e02`**.
* **Resultado esperado:** `MicroGuard - Analisis de cambios` detecta la vulnerabilidad (`CWE-89`), falla con `exit code 1`, bloquea el merge y envía la notificación inmediata al chat de **Telegram**. *(No cerrar el PR para continuar con E10)*.

---

### E10 — Remediación verificada en nuevo commit (re-ejecución limpia)
Sobre la misma rama `feature/demo-e02` del escenario anterior, revierte el código vulnerable y sube el commit corregido.

```powershell
git checkout -- tests/fixtures/SecureShop-JLlM/ms-users/src/app.service.ts
git add .
git commit -m "fix(e10): eliminar consulta SQL dinamica vulnerable"
git push origin feature/demo-e02
```

* **Acción en GitHub:** El Pull Request abierto (`feature/demo-e02` → `dev`) re-ejecuta automáticamente el workflow.
* **Resultado esperado:** Todos los checks pasan a **verde** y se habilita el merge hacia `dev`. (Hacer **Merge** y borrar la rama `feature/demo-e02`).

---

### E12 — Tolerancia a fallos de Telegram (bloqueo intacto ante error externo)
Valida que una falla en el servicio externo de notificaciones no comprometa la seguridad del pipeline.

* **Acción en GitHub:**
  1. Ir a **Settings → Secrets and variables → Actions** y modificar temporalmente `TELEGRAM_BOT_TOKEN` (por ejemplo: `000000:TOKEN_INVALIDO`).
  2. Re-ejecutar el job fallido de un PR con código vulnerable (o abrir un PR temporal con una consulta SQL insegura).
* **Resultado esperado:** El step `Notificar por Telegram` muestra advertencia (`continue-on-error: true` ante HTTP 401), pero `Bloquear el PR segun el resultado` mantiene el **bloqueo en rojo (`exit code 1`)**. *(Restaurar el token real al finalizar)*.

---

## Bloque 2: Integración en `test` y Entrega Controlada a `main` (`dev` → `test` → `main`)

> **Nota previa:** Para que GitHub permita abrir el PR `dev → test`, `dev` debe tener al menos un commit nuevo que aún no esté en `test` (como los mergeados en **E01** o **E10**, o creando un commit limpio previo en `dev` vía `feature/*`).

### E03, E04 y E08 — Promoción a `test`, pruebas de integración Docker/PostgreSQL y gates aprobados

```powershell
git checkout dev
git pull origin dev
```

* **Acción en GitHub:** Abrir Pull Request **`base: test`** ← **`compare: dev`**.
* **Resultados esperados en el mismo PR:**
  * **E03:** Valida el flujo permitido `dev → test` y aprueba `MicroGuard - Analisis de cambios`.
  * **E04:** Levanta automáticamente los contenedores Docker de **`Integracion y API (SecureShop)`** y **`Integracion y autenticacion (Secure Chat)`** (PostgreSQL 18 + llaves RSA-2048) y ejecuta sus suites end-to-end en verde (sin levantar Docker manualmente en local).
  * **E08:** Todos los gates obligatorios quedan aprobados y habilitan el botón **Merge pull request** hacia `test`. (Hacer **Merge** a `test`).

---

### E09 — Paso controlado a producción (`test` → `main` con análisis final)
Una vez integrado `test` en **E08**, promueve la versión validada hacia producción (`main`).

* **Acción en GitHub:** Abrir Pull Request **`base: main`** ← **`compare: test`**.
* **Resultado esperado:** Ejecuta y aprueba **`MicroGuard - Analisis final (main)`**, genera el artefacto descargable **`microguard-final-reports`** (JSON + HTML) y habilita el botón **Merge pull request** hacia `main`. (Hacer **Merge** a `main`).

---

## Bloque 3: Gobernanza y Bloqueos de Flujos No Permitidos

### E05 — Bloqueo de `dev` → `main` (saltando `test`)
* **Acción en GitHub:** Abrir Pull Request **`base: main`** ← **`compare: dev`**.
* **Resultado esperado:** Falla inmediatamente en **`Validar flujo de ramas`** (`exit code 1`: solo se permite `test -> main`) y omite el resto de jobs. *(Cerrar PR sin mergear)*.

---

### E06 — Bloqueo de `feature/*` → `test` (saltando `dev`)
Crea una rama `feature/*` e intenta integrarla directamente en `test`.

```powershell
git checkout dev
git checkout -b feature/demo-ramas
git commit --allow-empty -m "test(e06): intento de salto de flujo"
git push -u origin feature/demo-ramas
```

* **Acción en GitHub:** Abrir Pull Request **`base: test`** ← **`compare: feature/demo-ramas`**.
* **Resultado esperado:** Falla en **`Validar flujo de ramas`** (`exit code 1`). *(Cerrar PR sin borrar aún la rama)*.

---

### E07 — Bloqueo de `feature/*` → `main` (saltando `dev` y `test`)
Usando la misma rama `feature/demo-ramas` creada en E06:

* **Acción en GitHub:** Abrir Pull Request **`base: main`** ← **`compare: feature/demo-ramas`**.
* **Resultado esperado:** Falla en **`Validar flujo de ramas`** (`exit code 1`). *(Cerrar PR y pulsar **Delete branch** para limpiar `feature/demo-ramas`)*.

---

### E11 — Bloqueo de push directo a rama protegida (`GH006` en terminal)
Demuestra que las reglas de protección de ramas impiden subir cambios directamente sin pasar por Pull Request.

```powershell
git checkout main
git pull origin main
git commit --allow-empty -m "test(e11): intento de push directo a main"
git push origin main
```

* **Resultado esperado en terminal:** GitHub rechaza la operación con el error:
  `remote: error: GH006: Protected branch update failed for refs/heads/main.`

* **Limpieza local obligatoria tras mostrar el rechazo:**
```powershell
git reset --hard origin/main
git checkout dev
```

---

## Bonus: Ejecución Local Directa del Escáner CLI (Sin GitHub Actions)

Para ejecutar el análisis estático directamente desde la consola local sobre un microservicio y generar los reportes JSON y HTML con sus identificadores CWE:

```powershell
microguard scan tests/fixtures/SecureShop-JLlM/ms-users --output ./reports/demo-local
```


-------------

Subir los .md en una rama feature/* desde dev:

git checkout dev
git pull origin dev
git checkout -b feature/docs-guia-demo
git add .
git commit -m "docs: agregar guia de ejecucion de escenarios E01-E12"
git push -u origin feature/docs-guia-demo



Promover por Pull Requests en GitHub:

PR 1 (feature/docs-guia-demo → dev): Abre PR con base: dev ← compare: feature/docs-guia-demo, espera los checks en verde, haz Merge pull request y borra la rama feature/docs-guia-demo.

PR 2 (dev → test): Abre PR con base: test ← compare: dev, espera a que pasen los checks e integración en verde y haz Merge pull request.

PR 3 (test → main): Abre PR con base: main ← compare: test, verifica que apruebe MicroGuard - Analisis final (main) y haz Merge pull request.


git checkout dev
git pull origin dev
git branch -d feature/docs-guia-demo