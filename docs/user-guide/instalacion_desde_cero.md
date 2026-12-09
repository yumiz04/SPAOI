# Guía: levantar SPAOI desde cero

Esta guía parte de una máquina que solo tiene el repositorio recién clonado. Al terminarla tendrás
la base de datos con AdventureWorks, el backend, el frontend y el asistente funcionando, con datos
de demostración cargados.

Los comandos están en PowerShell (Windows). En macOS o Linux, cambia `Copy-Item` por `cp`; el
resto es igual.

## 1. Requisitos

| Herramienta | Para qué | Obligatorio |
|---|---|---|
| Git | Clonar el repositorio | Sí |
| Docker Desktop con Compose v2 (`docker compose version`) | Base de datos, backend y frontend | Sí |
| Node.js 20 o superior | Solo para las pruebas E2E con Playwright | No |
| GPU NVIDIA con 4 GB o más | Solo para usar el LLM local con Ollama | No |

Reserva al menos 8 GB de RAM para Docker y unos 6 GB de disco: unos 3 GB para imágenes y datos, y
de 3 a 6 GB más si usas Ollama.

No necesitas Python ni instalar dependencias en tu máquina: todo corre dentro de los contenedores.

## 2. Clonar el repositorio

```powershell
git clone https://github.com/yumiz04/SPAOI.git
cd SPAOI
```

El volcado de AdventureWorks (`database/adventureworks/adventureworks.dump`, 18 MB) viene en el
repositorio; no hay que descargarlo aparte.

## 3. Crear el `.env`

```powershell
Copy-Item .env.example .env
```

`.env` está ignorado por Git: ahí van tus claves y nunca se suben. Sin cambiar nada, el sistema
arranca con el asistente simulado (`fake`). Elige cómo quieres que responda el asistente:

### Opción A — Sin LLM (por defecto)

No cambies nada. El chat responde al instante con un texto fijo y no consulta datos. Sirve para
revisar la interfaz y correr las pruebas, sin claves ni costo.

### Opción B — OpenRouter (recomendada para la demo)

Crea una clave en <https://openrouter.ai/keys> y edita en `.env`:

```env
LLM_PROVIDER=openrouter
OPENROUTER_API_KEY=<tu clave>
OPENROUTER_MODEL=anthropic/claude-haiku-5.5
```

- `anthropic/claude-haiku-5.5` necesita créditos en OpenRouter y cuesta menos de 1 centavo de
  dólar por pregunta.
- Sin créditos, usa un modelo gratuito como `nvidia/nemotron-3.5-super-vl:free`. Los modelos
  gratuitos tienen límites diarios y pueden saturarse.
- No uses `openrouter/auto`: elige un modelo distinto en cada petición.

### Opción C — LLM local con Ollama

No necesitas clave, pero tarda de 2 a 5 minutos por respuesta en una GPU de 4 GB. Edita en `.env`:

```env
LLM_PROVIDER=ollama
OLLAMA_MODEL=qwen3:4b
OLLAMA_REASONING=false
AGENT_TIMEOUT_SECONDS=900
```

En el paso 4 tendrás que levantar también el perfil `ollama`.

### Embeddings para los documentos (opcional)

Por defecto, `EMBEDDING_PROVIDER=local` busca en los documentos por palabras, sin red ni
modelos. Para buscar por significado con Ollama (reconoce sinónimos):

```env
EMBEDDING_PROVIDER=ollama
OLLAMA_EMBEDDING_MODEL=nomic-embed-text
RAG_MIN_SIMILARITY=0.66
```

Con `local`, el umbral `RAG_MIN_SIMILARITY` se queda en 0.12. Con Ollama tiene que ser 0.66: con
0.12 el agente citaría políticas incluso en preguntas que no tienen relación.

## 4. Levantar el stack

```powershell
docker compose up -d --build
```

La primera vez tarda varios minutos:

- construye las imágenes del backend y del frontend;
- instala sus dependencias;
- restaura AdventureWorks en la base de datos;
- aplica las migraciones y crea los roles `administrador`, `encargado` y `analista` (el backend
  lo hace solo al arrancar).

Si elegiste Ollama (opción C o embeddings con Ollama), levanta también su perfil y descarga el
modelo de embeddings:

```powershell
docker compose --profile ollama up -d
```

```powershell
docker compose exec ollama ollama pull nomic-embed-text
```

`docker compose --profile ollama up -d` ya descarga el modelo de `OLLAMA_MODEL` en el
contenedor `ollama-model-init`.

### Comprobar que todo está sano

```powershell
docker compose ps
```

`db`, `backend` y `frontend` deben decir `healthy` (y `ollama`, si lo levantaste). Para confirmar
que AdventureWorks se cargó:

```powershell
docker compose exec db psql -U app_user -d inventory -c "SELECT count(*) FROM sales.salesorderheader;"
```

Debe devolver `31465`.

## 5. Crear tu usuario

```powershell
docker compose exec backend python manage.py createsuperuser
```

Los permisos de la aplicación van por rol, así que el superusuario también necesita el rol
`administrador`. Sin él no puede cargar documentos, lotes ni parámetros. Asígnaselo (cambia
`admin` por el usuario que creaste):

```powershell
docker compose exec backend python manage.py shell -c "from django.contrib.auth import get_user_model; from django.contrib.auth.models import Group; get_user_model().objects.get(username='admin').groups.add(Group.objects.get(name='administrador'))"
```

Los demás usuarios (`encargado`, `analista`) se crean en <http://localhost:8000/admin/>, en
*Usuarios* → *Agregar*, asignándoles su grupo.

## 6. Cargar los datos de demostración

AdventureWorks ya trae el catálogo, las existencias, las ventas y las compras. Lo que sigue genera
los datos propios del sistema. Todos los comandos se pueden repetir:

```powershell
docker compose exec backend python manage.py seed_lots
```

```powershell
docker compose exec backend python manage.py evaluate_stockout_risk
```

```powershell
docker compose exec backend python manage.py generate_forecasts
```

```powershell
docker compose exec backend python manage.py load_base_documents
```

| Comando | Qué genera |
|---|---|
| `seed_lots` | Lotes de ejemplo con fechas de caducidad y sus alertas. |
| `evaluate_stockout_risk` | Evaluación de riesgo de desabasto con lógica difusa (pantalla Riesgos). |
| `generate_forecasts` | Pronósticos de demanda por producto (pantalla Pronósticos). |
| `load_base_documents` | Indexa las políticas de inventario, de caducidad y de indicadores para que el asistente las cite. |

Si después cambias `EMBEDDING_PROVIDER`, reindexa los documentos: los vectores de un proveedor no
sirven para el otro. Hazlo desde *Documentos* en la aplicación o con
`load_base_documents --force`.

## 7. Usar la aplicación

| Qué | Dirección |
|---|---|
| Aplicación (SPA) | <http://localhost:5173> |
| API | <http://localhost:8000/api/> |
| Documentación de la API (Swagger) | <http://localhost:8000/api/docs/> |
| Admin de Django | <http://localhost:8000/admin/> |

Inicia sesión con tu usuario y prueba en el *Asistente*:

- «¿Qué productos tienen existencias bajas en el inventario?»
- «Según las políticas, ¿cuántos días antes de caducar se genera la alerta de un lote?»
- «¿Cuál es el riesgo de desabasto del producto 707?»

Con la opción A (`fake`), el asistente devuelve un texto fijo; es lo esperado.

## 8. Verificar con las pruebas (opcional)

Backend: ruff y pytest. Las pruebas no usan ningún LLM real ni dependen de tu `.env`:

```powershell
docker compose exec backend ruff check .
```

```powershell
docker compose exec backend pytest
```

Frontend:

```powershell
docker compose exec frontend sh -c "npm run lint && npm run typecheck && npm test -- --maxWorkers=2 && npm run build"
```

Pruebas E2E con Playwright (requieren Node.js en tu máquina). El flujo determinista necesita el
backend con el agente simulado:

```powershell
$env:LLM_PROVIDER="fake"; $env:FAKE_LLM_TOOLS="true"; docker compose up -d backend; Remove-Item Env:LLM_PROVIDER, Env:FAKE_LLM_TOOLS
```

```powershell
cd e2e; npm install; npm run install-browser; npm test; cd ..
```

```powershell
docker compose up -d backend
```

El último comando devuelve el backend a la configuración de tu `.env`. Con un LLM real, `npm run
test:llm` (dentro de `e2e/`) hace una prueba de humo de dos preguntas; gasta cuota.

## 9. Demostración: ver la salida estructurada del agente

Agrega `AGENT_LOG_STRUCTURED=true` a tu `.env`, aplica el cambio y sigue el log:

```powershell
docker compose up -d backend
```

```powershell
docker compose logs -f backend
```

Por cada pregunta, el log muestra:

- cada herramienta que usó el agente, con sus argumentos y su resultado
  `{ok, data, filtros, fuente, error}`;
- la respuesta estructurada que recibe el frontend.

## 10. Apagar, reiniciar y empezar de cero

| Acción | Comando |
|---|---|
| Detener (conserva los datos) | `docker compose down` |
| Volver a levantar | `docker compose up -d` (agrega `--profile ollama` si lo usas) |
| Aplicar cambios del `.env` | `docker compose up -d backend` |
| Reconstruir tras actualizar dependencias | `docker compose up -d --build` |
| Borrar todo y recargar AdventureWorks | `docker compose down -v`, luego repetir desde el paso 4 |

`down -v` borra la base de datos (usuarios, lotes, documentos, conversaciones) y los modelos de
Ollama.

## Problemas frecuentes

| Síntoma | Causa y solución |
|---|---|
| `port is already allocated` al levantar | Otro programa usa el 5432, 8000 o 5173. Cambia `DB_PORT`, `BACKEND_PORT` o `FRONTEND_PORT` en `.env`. |
| `backend` no llega a `healthy` | Revisa `docker compose logs backend`. Lo más común es que la base aún esté restaurando: espera un minuto. |
| Faltan tablas o el usuario `aw_reader` tras `down -v` en Windows | Docker Desktop a veces no vacía el volumen. Vacíalo con `docker run --rm -v spaoi_db_data:/d alpine sh -c "rm -rf /d/*"` y vuelve a `docker compose up -d db`. |
| El asistente dice «no está disponible en este momento» | Falla el proveedor del LLM. Con OpenRouter: clave vacía, sin créditos o modelo gratuito saturado (error 429 en `docker compose logs backend`); prueba otro modelo. Con Ollama: falta `--profile ollama`. |
| El asistente responde que ya pasó el tiempo límite | Ollama local es lento: sube `AGENT_TIMEOUT_SECONDS` (900) y usa `OLLAMA_REASONING=false`. |
| El asistente no encuentra las políticas | Falta `load_base_documents`, o los documentos están indexados con otro proveedor de embeddings: reindexa (paso 6). |
| No puedo cargar documentos ni lotes | Tu usuario no tiene el rol `administrador` (paso 5). |
