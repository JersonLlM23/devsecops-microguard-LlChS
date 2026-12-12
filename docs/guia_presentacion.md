# Guía y Guion de Presentación — MicroGuard CLI

Este documento te sirve como **hoja de ruta paso a paso** para tu sustentación: incluye los comandos exactos para **CMD de Windows**, qué archivos y reportes abrir, qué decir en cada momento y cómo responder preguntas típicas del docente.

---

## 1. Antes de empezar (Checklist de preparación)

Ten listas **3 cosas** antes de proyectar pantalla:
1. **Una ventana de CMD (Símbolo del sistema)** abierta en la raíz del proyecto y con el entorno virtual ya activado.
2. **El navegador web** (Edge/Chrome) listo para abrir los reportes HTML:
   - `reports\secure-chat\analisis.html` (escenario real)
   - `reports\demo-vuln\analisis.html` (escenario de cobertura OWASP)
3. **VS Code (opcional)** abierto en la carpeta `LAB1P2-mineria-datos-LlChS` por si el docente pide ver el código (`src/microguard/core/engine.py`, `scanner.py`, `src/microguard/ml/features.py`) o los notebooks (`notebooks/01_sample.ipynb` a `05_assess.ipynb`).

> **¿Debes mostrar la carpeta `reports` y los dos reportes?**  
> **Sí, totalmente.** La mejor estrategia es:
> 1. Ejecutar las pruebas y los escaneos en vivo desde **CMD** (toma menos de 10 segundos en total).
> 2. Abrir **ambos reportes HTML** para comparar:
>    - **`reports\secure-chat\analisis.html`**: demuestra cómo se comporta la herramienta frente a un proyecto real con controles de seguridad implementados (93 archivos analizados, solo 15 hallazgos puntuales para verificación).
>    - **`reports\demo-vuln\analisis.html`**: demuestra el cumplimiento de la rúbrica en un proyecto políglota (TypeScript/NestJS + Java/Spring + Dockerfile) cubriendo **5 categorías de OWASP Top 10:2025** y **4 categorías de OWASP API Security Top 10:2023**.

---

## 2. Comandos exactos para CMD (Símbolo del sistema)

Abre **CMD** (`Win + R` → escribe `cmd` → Enter) y ejecuta en orden:

### Paso 1: Ir a la carpeta del proyecto y activar el entorno virtual
```bat
cd /d C:\Users\JERSON\Documents\IngenieriaSW\Programacion\0WorkArea\LAB1P2-mineria-datos-LlChS
.venv\Scripts\activate.bat
```
Sabrás que está activado porque al inicio de la línea en CMD aparecerá `(.venv)`.

*(Nota: si usas PowerShell en lugar de CMD, el comando sería `.\.venv\Scripts\Activate.ps1`, pero en **CMD** usa siempre `.venv\Scripts\activate.bat`).*

### Paso 2: Verificar la CLI y correr las pruebas unitarias
```bat
microguard version
microguard --help
pytest -v
```
- `pytest -v` ejecutará los **5 tests automatizados** (`tests/test_microguard.py`) y debe mostrar `5 passed`.

### Paso 3: Ejecutar `microguard scan` en vivo sobre ambos proyectos
**A) Escaneo del proyecto real (`secure-chat-proyecto-DJF`):**
```bat
microguard scan tests\fixtures\secure-chat-proyecto-DJF --standards owasp2025,api2023 --format json,html --output .\reports\secure-chat
```

**B) Escaneo del proyecto políglota de demostración (`demo-vuln-microservices`):**
```bat
microguard scan tests\fixtures\demo-vuln-microservices --standards owasp2025,api2023 --format json,html --output .\reports\demo-vuln
```

### Paso 4: Abrir los reportes HTML y gráficas directamente desde CMD
Puedes abrirlos en tu navegador o visor de imágenes sin buscarlos a mano:
```bat
start reports\secure-chat\analisis.html
start reports\demo-vuln\analisis.html
start reports\assess\cm_binary_test.png
start reports\assess\f1_by_owasp_category.png
```

*(Si también te piden mostrar los resultados de entrenamiento/evaluación del modelo, puedes abrir `models\model_metadata.json` o ejecutar `python scripts\train_and_assess.py` — tarda solo unos segundos).*

---

## 3. Guion de Exposición (8 a 10 minutos)

### Bloque 1: Problema y Pregunta Orientadora (1 - 2 min)
**Qué mostrar:** Portada del informe o diapositiva/título del `README.md`.

**Qué decir:**
> "Buenos días. Nuestro proyecto se llama **MicroGuard CLI**, una herramienta de análisis estático (SAST) basada en Minería de Datos bajo la metodología **SEMMA**, orientada a arquitecturas de microservicios políglotas —específicamente código TypeScript/NestJS, Java/Spring Boot, Dockerfiles y archivos YAML.
>
> Hoy en día las reglas estáticas puras basadas en expresiones regulares generan demasiados falsos positivos o se rompen con cambios mínimos de sintaxis; y por otro lado, usar LLMs externos vía API compromete la privacidad del código propietario y no garantiza determinismo ni reproducibilidad.
>
> Por eso nuestra **pregunta orientadora** es: *¿En qué medida un modelo de minería de datos desarrollado bajo la metodología SEMMA permite identificar y clasificar posibles vulnerabilidades en microservicios conforme a OWASP Top 10:2025 y OWASP API Security Top 10:2023?*"

---

### Bloque 2: Desarrollo bajo la Metodología SEMMA (2 - 3 min)
**Qué mostrar:** Las gráficas en `reports\eda\` y `reports\assess\`, o los notebooks `01_sample.ipynb` a `05_assess.ipynb`.

**Qué decir (resumiendo las 5 fases):**
1. **Sample:**
   > "Construimos un dataset de **600 fragmentos de código y configuración** (400 vulnerables y 200 seguros) provenientes de 10 fuentes de referencia (SpringBoot Sec Labs, OWASP Benchmark, NestJS Audit, Docker CIS, entre otros). Algo clave es que particionamos por `project_group` (70% entrenamiento = 420, 15% validación = 90, 15% prueba = 90) para evitar fuga de datos (*data leakage*) entre un mismo proyecto."
2. **Explore:**
   > "En el análisis exploratorio (`reports/eda/`) verificamos el balance entre lenguajes (40% TypeScript, 40% Java, 10% Dockerfile, 10% YAML) y comprobamos que las longitudes de fragmentos seguros y vulnerables son homogéneas (~6.4 líneas en promedio), evitando que el modelo haga trampa aprendiendo por tamaño de texto."
3. **Modify:**
   > "Para representar el código creamos un `FeatureUnion` de **314 características**: primero un `CodeNormalizer` que reemplaza cadenas y números literales por `STR_LIT` y `NUM_LIT` para no memorizar nombres de tablas o variables; luego un `TfidfVectorizer` (`max_features=300`, n-gramas 1 y 2) que conserva operadores clave como `@`, `+` o `?`; y finalmente **14 métricas sintácticas de seguridad** estandarizadas (como concatenación SQL, ausencia de `@UseGuards`, `USER root` o uso de `MD5`)."
4. **Model:**
   > "Implementamos una arquitectura jerárquica en dos etapas. En validación comparamos **Random Forest vs. Gradient Boosting** para la detección binaria (eligiendo Random Forest por estabilidad y velocidad), y **Logistic Regression One-Vs-Rest vs. LinearSVC calibrado** para la clasificación multietiqueta OWASP (eligiendo Logistic Regression por sus probabilidades continuas bien calibradas)."
5. **Assess:**
   > *(Abre `reports\assess\cm_binary_test.png` y `reports\assess\f1_by_owasp_category.png`)*  
   > "Al evaluar en el conjunto de prueba independiente ($N=90$), obtuvimos un **F1-Score binario de 0.9836** (Accuracy del 97.8%, Recall del 100% sin falsos negativos y solo 2 falsos positivos en endpoints públicos sin guardias como `/health` o `/ping`) y un **F1-Macro multietiqueta de 0.9736**."

---

### Bloque 3: Arquitectura de MicroGuard CLI (1 - 2 min)
**Qué mostrar:** Estructura de carpetas o `src\microguard\core\engine.py` / `scanner.py`.

**Qué decir:**
> "El modelo entrenado se integra en la herramienta CLI en dos pasos:
> 1. **`scanner.py`** descubre automáticamente los microservicios buscando manifiestos (`package.json`, `pom.xml`, `Dockerfile`) y extrae bloques lógicos de endpoints y métodos con su número de línea, ignorando archivos de test (`.spec.ts`) o bloques de solo imports.
> 2. **`engine.py`** aplica un doble filtro: primero el modelo binario exige una confianza **$\ge 0.80$** para reducir falsos positivos; luego el modelo multietiqueta asigna categorías OWASP 2025 y API 2023 con umbral **$\ge 0.30$**.
>
> Un principio clave de diseño es el **desacoplamiento estricto entre confianza del modelo y severidad técnica**: la confianza ($0.0 - 1.0$) indica qué tan seguro está el algoritmo del patrón, mientras que la severidad (*Crítica, Alta, Media, Baja*) viene determinada únicamente por el impacto técnico del **CWE** mapeado en `mappings/cwe_owasp_map.json`."

---

### Bloque 4: Demo en vivo en CMD y Análisis de Reportes (3 - 4 min)
**Qué hacer en CMD:**
1. Ejecuta `pytest -v` para mostrar que las 5 pruebas unitarias pasan.
2. Ejecuta el escaneo sobre **`secure-chat-proyecto-DJF`** y abre `reports\secure-chat\analisis.html`:
   > "Primero probamos la herramienta contra un proyecto real en NestJS (`secure-chat-proyecto-DJF`) que ya tiene controles reales de seguridad como Argon2id y guardias JWT. Como ven, MicroGuard identifica los 2 microservicios (`ms-auth-nestjs` y `ms-stego-nestjs`), analiza **93 archivos** y reporta solo **15 hallazgos potenciales** para verificación manual (`API2:2023`, `API8:2023`), sin inundar al desarrollador con alertas en módulos complejos como el decodificador de esteganografía."
3. Ejecuta el escaneo sobre **`demo-vuln-microservices`** y abre `reports\demo-vuln\analisis.html`:
   > "Para demostrar cobertura multicategoría de ambos estándares en un entorno políglota controlado, escaneamos `demo-vuln-microservices` (TypeScript/NestJS + Java/Spring + Dockerfile). Aquí detecta los 2 microservicios (`auth-user-service` y `order-billing-service`), **16 hallazgos** y cubre **5 categorías de OWASP Top 10:2025** (`A01`, `A02`, `A04`, `A05`, `A07`) y **4 categorías de OWASP API Security 2023** (`API2`, `API5`, `API7`, `API8`), entregando evidencia del código, CWE, severidad justificada y recomendación."
4. Señala la sección final del reporte HTML (**Categorías no evaluadas**):
   > "Por transparencia técnica, cada reporte declara explícitamente qué categorías quedan fuera del análisis estático por fragmentos (como `A03:2025` que requiere análisis de dependencias SCA, o `API4:2023` que requiere pruebas dinámicas de carga/rate-limiting)."

---

### Bloque 5: Limitaciones y Conclusiones (1 min)
**Qué decir:**
> "Como limitación principal, el análisis por fragmentos no realiza *taint analysis* interprocedural entre múltiples capas o archivos; como trabajo futuro se propone integrar árboles sintácticos AST con `Tree-sitter` y ampliar el dataset con commits reales de CVEs.
>
> En conclusión, respondemos a la pregunta orientadora confirmando que un modelo supervisado desarrollado bajo SEMMA permite detectar y clasificar de forma reproducible, local y determinista patrones reales de vulnerabilidades en microservicios conforme a OWASP 2025 y API 2023."

---

## 4. Preguntas frecuentes que puede hacer el docente (y cómo responder)

1. **¿Por qué no usaron un LLM (como GPT o Gemini) para analizar el código?**  
   *Respuesta:* Porque los LLMs externos no son deterministas (pueden dar resultados distintos ante el mismo código), implican enviar código fuente propietario a terceros (riesgo de confidencialidad) y tienen alta latencia/costo en pipelines CI/CD. Nuestro modelo corre 100% en local en milisegundos y es científicamente reproducible.

2. **¿Por qué hay categorías OWASP que aparecen como "No evaluadas"?**  
   *Respuesta:* Porque el análisis estático de código fuente (SAST) no puede detectar fallos que ocurren en tiempo de ejecución o fuera del código propio, como dependencias de terceros vulnerables (`A03:2025`, que requiere SCA), falta de *rate limiting* (`API4:2023`, que requiere DAST) o integridad de pipelines CI/CD (`A08:2025`). Declararlas explícitamente evita dar una falsa sensación de seguridad.

3. **¿Cómo evitaron que el modelo memorizara nombres de variables o filtrara datos entre train y test?**  
   *Respuesta:* Por dos mecanismos: 1) La partición se hizo agrupando por `project_group` (proyectos completos en test nunca vistos en train), y 2) El transformador `CodeNormalizer` reemplaza strings y números por tokens genéricos (`STR_LIT`, `NUM_LIT`), mientras el `fit_transform` se ejecuta únicamente sobre `train.csv`.

4. **¿Qué significa que un hallazgo diga "Requiere verificación" o tenga confianza 0.82 pero severidad "Crítica"?**  
   *Respuesta:* Porque toda herramienta SAST es un apoyo al auditor y puede tener falsos positivos (como ocurre en endpoints públicos tipo `/health`). Además, desacoplamos la probabilidad estadística del modelo (confianza) de la severidad técnica del CWE: una posible SQL Injection (`CWE-89`) o falta de autenticación crítica (`CWE-306`) siempre es de impacto Crítico, aunque el modelo la reporte con 0.82 de confianza.

5. **¿Por qué en `secure-chat-proyecto-DJF` aparecen hallazgos si el proyecto tiene seguridad?**  
   *Respuesta:* Porque al analizar 93 archivos, métodos auxiliares o servicios internos sin decoradores explícitos de guardias en ese bloque puntual disparan una alerta preventiva de revisión manual (`CWE-306` / `API2:2023` con confianza cercana al umbral, ~0.81), lo cual refleja el comportamiento real de una herramienta SAST conservadora.

---

## 5. Mapa de Rutas Importantes del Proyecto

Si el docente te pide *"muéstrame dónde entrenaste el modelo"*, *"dónde están los datos"* o *"dónde está la lógica del escáner"*, ten este mapa a la mano:

| ¿Qué quieres mostrar? | Ruta exacta en el repositorio | Para qué sirve / Qué explicar ahí |
| :--- | :--- | :--- |
| **1. Construcción del dataset (Sample)** | `scripts/build_dataset.py` | Genera los 600 registros (`400` vulnerables, `200` seguros) y aplica la partición aislada por `project_group` (70/15/15). |
| **2. Datos procesados y particiones** | `data/processed/dataset_microguard.csv`<br>`data/processed/train.csv` (420)<br>`data/processed/val.csv` (90)<br>`data/processed/test.csv` (90) | Los datasets reales con los que se entrenó y evaluó sin fuga de datos (*data leakage*). |
| **3. Metadatos del dataset** | `data/metadata/data_dictionary.json`<br>`data/metadata/sources_registry.json` | Diccionario de las 10 columnas y registro de las 10 fuentes usadas. |
| **4. Análisis Exploratorio (Explore)** | `scripts/run_eda.py`<br>`notebooks/02_explore.ipynb` | Calcula estadísticas descriptivas y genera las 5 gráficas en `reports/eda/`. |
| **5. Ingeniería de características (Modify)** | `src/microguard/ml/features.py`<br>`scripts/run_modify.py`<br>`notebooks/03_modify.ipynb` | Contiene `CodeNormalizer`, `TfidfVectorizer(max_features=300)` y `SecuritySyntacticExtractor` (14 métricas) unidos en un `FeatureUnion` de **314 dimensiones**. |
| **6. Entrenamiento y Evaluación (Model & Assess)** | `scripts/train_and_assess.py`<br>`notebooks/04_model.ipynb`<br>`notebooks/05_assess.ipynb` | **Aquí está el entrenamiento del modelo**: compara RandomForest vs. GradientBoosting y LogisticRegression_OVR vs. CalibratedLinearSVC_OVR, reentrena con Train+Val, evalúa en Test y guarda modelos y gráficas. |
| **7. Modelos entrenados (Artefactos)** | `models/binary_classifier.joblib`<br>`models/multilabel_classifier.joblib`<br>`models/label_binarizer.joblib`<br>`models/model_metadata.json` | Los modelos ya serializados que carga la CLI en producción y el JSON con las métricas exactas de validación y test. |
| **8. Ontología CWE ↔ OWASP** | `mappings/cwe_owasp_map.json` | Mapeo de las 11 debilidades CWE a OWASP 2025, API 2023, severidad técnica fija y texto de remediación. |
| **9. Escáner estático (Motor Online)** | `src/microguard/core/scanner.py` | Descubrimiento automático de microservicios (`package.json`, `pom.xml`, `Dockerfile`) y extracción de bloques (`CodeUnit`) con número de línea. |
| **10. Motor de inferencia ML** | `src/microguard/core/engine.py` | Clasificación en 2 etapas (`threshold >= 0.80` binario, `>= 0.30` multietiqueta), desambiguación CWE (`_resolve_cwe_details`) y generador JSON/HTML. |
| **11. Interfaz CLI** | `src/microguard/cli.py` | Comandos `microguard scan` y `microguard version` con Typer y Rich. |
| **12. Pruebas automatizadas** | `tests/test_microguard.py` | Los 5 tests unitarios y de integración que ejecutas con `pytest -v`. |
| **13. Proyectos de prueba (Fixtures)** | `tests/fixtures/secure-chat-proyecto-DJF`<br>`tests/fixtures/demo-vuln-microservices` | Los dos proyectos de microservicios usados para validar la herramienta. |
| **14. Reportes e Informe Técnico** | `reports/secure-chat/analisis.html`<br>`reports/demo-vuln/analisis.html`<br>`docs/informe_tecnico.md` | Salidas HTML/JSON de los escaneos y documentación técnica base. |

---

## 6. ¿Por qué esto SÍ es Minería de Datos? (Clave para la defensa)

Si el profesor pregunta *"¿En qué se diferencia esto de buscar palabras clave con `grep` o regex, y por qué cuenta como Minería de Datos?"*, responde con estos **4 puntos**:

1. **Seguimiento formal de la metodología SEMMA (de SAS):**  
   No escribimos reglas sueltas a mano; ejecutamos un proceso KDD/SEMMA completo: muestreo estratificado por proyecto (**Sample**), análisis estadístico y detección de sesgos de longitud (**Explore**), transformación matemática a un espacio vectorial (**Modify**), comparación experimental de algoritmos supervisados (**Model**) y validación en un conjunto de prueba aislado nunca visto (**Assess**).
2. **Representación matemática en un espacio vectorial de 314 dimensiones (`Modify`):**  
   El código fuente se convierte en datos numéricos mediante un `FeatureUnion` que combina:
   - **Normalización léxica (`CodeNormalizer`):** reemplaza strings y números por `STR_LIT` y `NUM_LIT` para extraer patrones estructurales independientes de nombres de tablas o variables.
   - **N-gramas TF-IDF (300 dimensiones):** pondera estadísticamente secuencias de 1 y 2 tokens (incluyendo operadores como `@`, `+`, `?`).
   - **14 métricas sintácticas estandarizadas (`StandardScaler`):** capturan señales de riesgo y controles defensivos.
3. **Aprendizaje de fronteras de decisión probabilísticas (`Model`):**  
   Un linter con regex solo responde `True/False` rígido. En cambio:
   - **Etapa 1 (`RandomForestClassifier`, 100 árboles):** aprende combinaciones no lineales de presencia/ausencia de controles (ej. detectar un `@Get` sin `@UseGuards` y sin validación de `ownerId`, distinguiéndolo de un endpoint que sí tiene guardias) y emite una **probabilidad continua** (`confidence` $\in [0, 1]$), filtrada con umbral $\ge 0.80$.
   - **Etapa 2 (`LogisticRegression` One-Vs-Rest):** aprende pesos probabilísticos por cada categoría de **OWASP Top 10:2025** y **OWASP API 2023**, permitiendo clasificación **multietiqueta simultánea** (un mismo código puede activar `A01:2025` y `API5:2023` a la vez con probabilidades calibradas $\ge 0.30$).
4. **Generalización demostrada:**  
   Gracias al agrupamiento por `project_group`, el modelo generaliza a proyectos reales completamente nuevos (`secure-chat-proyecto-DJF` y `demo-vuln-microservices`) sin haber visto ni una sola línea de esos repositorios durante el entrenamiento.

---

## 7. Interpretación de Todas las Gráficas (`reports/eda/` y `reports/assess/`)

Puedes abrir todas las gráficas desde CMD con:
```bat
start reports\eda\fig1_vuln_vs_safe.png
start reports\eda\fig2_owasp_categories.png
start reports\eda\fig3_language_distribution.png
start reports\eda\fig4_pattern_frequencies.png
start reports\eda\fig5_class_imbalance_and_length.png
start reports\assess\cm_binary_test.png
start reports\assess\f1_by_owasp_category.png
```

### A. Gráficas de Fase 2: Explore (`reports/eda/`)

| Gráfica | ¿Qué muestra exactamente? | ¿Cómo interpretarla en la exposición? |
| :--- | :--- | :--- |
| **`fig1_vuln_vs_safe.png`**<br>*(Distribución Binaria)* | Barras comparando las dos clases del corpus ($N=600$): **200 No Vulnerables (33.3%)** y **400 Vulnerables (66.7%)**. | *"Muestra una proporción controlada 2:1 entre código vulnerable y seguro. Mantiene suficientes ejemplos positivos de las 11 debilidades sin dejar desatendida la clase segura, y por eso en entrenamiento usamos `class_weight='balanced'` para no sesgar el clasificador."* |
| **`fig2_owasp_categories.png`**<br>*(Categorías OWASP 2025 y API 2023)* | Dos gráficos horizontales:<br>• **2a (Web 2025):** `A01:2025` (140), `A05:2025` (80), `A04:2025` (60), `A02:2025` (60), `A10:2025` (40), `A07:2025` (20).<br>• **2b (API 2023):** `API8:2023` (100), `API1:2023` (80), `API2:2023` (60), `API5:2023` (40), `API7:2023` (20). | *"Evidencia que las categorías de control de acceso (`A01:2025` / `API1:2023`) y mala configuración (`API8:2023`) tienen mayor presencia, reflejando la realidad de las arquitecturas de microservicios. Además justifica usar F1-Macro en lugar de solo Accuracy, porque categorías minoritarias como `A07:2025` o `API7:2023` tienen menos muestras (20) y requieren igual atención."* |
| **`fig3_language_distribution.png`**<br>*(Lenguaje / Configuración y Clase)* | Conteo agrupado por lenguaje:<br>• `typescript`: 240 (40%)<br>• `java`: 240 (40%)<br>• `dockerfile`: 60 (10%)<br>• `yaml`: 60 (10%)<br>Cada uno dividido en Seguros vs. Vulnerables. | *"Confirma que el corpus es políglota y equilibrado: igual proporción de código backend en TypeScript y Java, complementado con infraestructura Docker y YAML. En todos los lenguajes hay ejemplos tanto seguros como vulnerables, evitando que el modelo asocie un lenguaje entero con ser vulnerable."* |
| **`fig4_pattern_frequencies.png`**<br>*(Frecuencia de Patrones Críticos)* | Ranking horizontal de aparición de 10 patrones en los 600 registros (endpoints `@Get/@Patch/@Delete`, `@UseGuards/@PreAuthorize`, SQL dinámico `+`, `USER root`, `USER appuser`, `MD5`, `printStackTrace`, CORS `'*'`, `exec`, SQL parametrizado `? / :term`). | *"Valida qué señales léxico-sintácticas discriminan el código seguro del vulnerable: mientras los patrones de riesgo (`SQL +`, `USER root`, `MD5`) aparecen en muestras vulnerables, los controles (`@UseGuards`, `? / :term`, `USER appuser`) aparecen en muestras seguras. Esto justifica las 14 características diseñadas en la fase Modify."* |
| **`fig5_class_imbalance_and_length.png`**<br>*(Desbalance CWE y Longitud en Tokens)* | Dos paneles:<br>• **5a:** Frecuencia de cada `cwe_id` (`NONE` 200, `CWE-639` 80, `CWE-89` 60, etc.).<br>• **5b:** Boxplot comparando `token_count` de Seguros vs. Vulnerables (promedio ~20.6 tokens, rango 13–34). | *"El panel 5a muestra la granularidad por CWE y el desbalance natural hacia `CWE-639` (BOLA/IDOR) y `CWE-89` (SQLi). El panel 5b es clave metodológicamente: las cajas de longitud entre código seguro y vulnerable se solapan, demostrando que **no hay sesgo de longitud** (el modelo no puede hacer trampa clasificando por el tamaño del bloque)."* |

### B. Gráficas de Fase 5: Assess (`reports/assess/`)

| Gráfica | ¿Qué muestra exactamente? | ¿Cómo interpretarla en la exposición? |
| :--- | :--- | :--- |
| **`cm_binary_test.png`**<br>*(Matriz de Confusión en Test, N=90)* | Matriz 2×2 del modelo `RandomForest` en `test.csv`:<br>• **TN = 28** (Seguros predichos Seguros)<br>• **FP = 2** (Seguros predichos Vulnerables)<br>• **FN = 0** (Vulnerables dejados escapar)<br>• **TP = 60** (Vulnerables detectados) | *"En 90 muestras independientes nunca vistas en entrenamiento: el modelo detecta el **100% de las vulnerabilidades reales (Recall = 1.00, 0 falsos negativos)** —crítico en seguridad porque no deja pasar huecos reales— y solo genera **2 falsos positivos** (endpoints públicos sin guardias como `/health` o `/ping`), logrando una **Precisión de 0.9677**, **Accuracy de 97.78%** y **F1-Score de 0.9836**."* |
| **`f1_by_owasp_category.png`**<br>*(F1-Score por Categoría OWASP en Test)* | Barras horizontales con el F1-Score de las 11 clases evaluadas (sobre 104 etiquetas en test):<br>• 9 categorías alcanzan **1.00**<br>• `API2:2023` = **0.91** (0.9091)<br>• `A07:2025` = **0.80** | *"Muestra el desempeño desagregado del pipeline completo por estándar OWASP. El **F1-Macro es 0.9736** y el **F1-Micro es 0.9811**. La caída controlada en `A07:2025` (0.80) y `API2:2023` (0.91) se explica directamente por esos 2 falsos positivos en endpoints públicos sin decoración de autenticación, demostrando un comportamiento realista y honesto de análisis estático."* |
