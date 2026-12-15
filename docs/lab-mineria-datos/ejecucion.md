Paso 1 (Activar entorno y verificar modelo ya entrenado):

PowerShell

.\.venv\Scripts\Activate.ps1

Get-Content models\model_metadata.json -Raw

Paso 2 (Escanear un microservicio y mostrar hallazgos CWE + OWASP en consola):

microguard scan tests\fixtures\SecureShop-JLlM\ms-orders --standards owasp2025,api2023 --format json,html --output .\reports\demo-expo

Paso 3 (Abrir el reporte visual HTML en el navegador):
Start-Process .\reports\demo-expo\analisis.html


Borrar:
Remove-Item -Recurse -Force .\reports\demo-expo


Remove-Item -Recurse -Force .\reports\changed_files.txt

cmd
microguard scan tests\fixtures\secure-chat-proyecto-DJF --standards owasp2025,api2023 --format json,html --output .\reports\secure-chat

microguard scan tests\fixtures\SecureShop-JLlM --standards owasp2025,api2023 --format json,html --output .\reports\secureshop