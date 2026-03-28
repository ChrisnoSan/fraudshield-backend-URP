# 🛡️ FraudShield AI — Backend API

Agente inteligente de detección de fraude en seguros para el mercado peruano, construido con **LangChain + LangGraph + Flask** y desplegado en **Google Cloud Run**.

## Descripción

FraudShield AI es un agente inteligente que cruza datos con fuentes oficiales peruanas, consulta normativas vía RAG y genera un Fraud Risk Score en segundos, transformando la detección de fraude en seguros de un proceso manual a un análisis automatizado en tiempo real.

## Arquitectura

```
Usuario → Vercel (Frontend) → Cloud Run (Este Backend) → { Elasticsearch (RAG)
                                                            PostgreSQL (Memoria)
                                                            OpenAI GPT-4.1 (LLM)
                                                            LangSmith (Trazabilidad) }
```

## Stack Tecnológico

| Componente | Tecnología |
|-----------|------------|
| API | Flask + Gunicorn (Python 3.9) |
| Agente | LangChain + LangGraph (Patrón ReAct) |
| LLM | GPT-4.1 vía OpenAI API |
| RAG | Elasticsearch 8.19 + text-embedding-3-large |
| Memoria | PostgreSQL (LangGraph Checkpointer) |
| Trazabilidad | LangSmith |
| Contenedor | Docker |
| Despliegue | Google Cloud Run |

## Herramientas del Agente (7 Tools)

| Tool | Fuente | Función |
|------|--------|---------|
| `consulta_dni` | RENIEC vía PeruAPIs | Valida identidad del reclamante |
| `consulta_ruc` | SUNAT vía PeruAPIs | Verifica talleres y proveedores |
| `consulta_placa` | SUNARP vía PeruAPIs | Verifica titularidad vehicular |
| `verifica_soat` | APESEG vía Quertium | Verifica vigencia del SOAT |
| `zona_riesgo` | INEI + PNP | Evalúa criminalidad por distrito |
| `analiza_historial` | Base interna | Busca siniestros previos |
| `consulta_manual_antifraud` | Elasticsearch (RAG) | Consulta manual anti-fraude |

> Las herramientas de APIs peruanas están simuladas con datos ficticios para demo. En producción se reemplazan por llamadas REST reales.

## Endpoints

| Ruta | Método | Descripción |
|------|--------|-------------|
| `/agent` | GET | Endpoint principal del agente. Params: `msg`, `idagente` |
| `/status` | GET | Health check con info de servicios conectados |
| `/dashboard` | GET | Métricas de sesiones desde PostgreSQL |
| `/panel` | GET | Panel de control con métricas de negocio (casos analizados) |
| `/traces` | GET | Traces de ejecución del agente desde LangSmith |
| `/trace/<id>` | GET | Detalle paso a paso de un trace específico |
| `/test-elastic` | GET | Diagnóstico de conexión a Elasticsearch |
| `/test-rag` | GET | Prueba de búsqueda semántica en el RAG |

## Fraud Risk Score

El agente genera un puntaje de 0 a 100 basado en 6 dimensiones, consultando las reglas del manual anti-fraude indexado en Elasticsearch vía RAG:

| Dimensión | Peso |
|-----------|------|
| Consistencia documental | 25% |
| Historial del reclamante | 20% |
| Plausibilidad geográfica | 15% |
| Patrones temporales | 15% |
| Red de relaciones | 15% |
| Coherencia narrativa | 10% |

**Niveles de alerta:** 🟢 Bajo (0-49) · 🟡 Revisión (50-79) · 🔴 Crítico (80-100)

## Despliegue en Cloud Run

### Requisitos previos
- Proyecto en GCP con Cloud Run habilitado
- Repositorio en Artifact Registry (`gcr.io`)
- Elasticsearch con el manual indexado (`indx_fraudshield`)
- PostgreSQL con la tabla `casos_analizados` creada

### Comandos

```bash
# Construir imagen Docker
gcloud builds submit --tag gcr.io/TU_PROJECT_ID/fraudshield-backend:latest

# Desplegar en Cloud Run
gcloud run deploy fraudshieldai-api \
  --image gcr.io/TU_PROJECT_ID/fraudshield-backend:latest \
  --platform managed \
  --region us-west4 \
  --allow-unauthenticated \
  --timeout=120 \
  --memory=1Gi
```

### Crear tabla de casos (ejecutar una vez en PostgreSQL)

```sql
CREATE TABLE IF NOT EXISTS casos_analizados (
    id SERIAL PRIMARY KEY,
    siniestro_id VARCHAR(50),
    fecha_analisis TIMESTAMP DEFAULT NOW(),
    dni_reclamante VARCHAR(20),
    placa VARCHAR(20),
    distrito VARCHAR(100),
    monto DECIMAL(12,2),
    fraud_score INTEGER,
    nivel_alerta VARCHAR(30),
    red_flags_count INTEGER DEFAULT 0,
    red_flags_detalle TEXT,
    thread_id VARCHAR(200),
    duracion_segundos DECIMAL(8,2),
    tokens_usados INTEGER,
    tipo_consulta VARCHAR(20) DEFAULT 'analisis'
);
```

## Ejemplos de Uso

**Analizar un siniestro sospechoso:**
```
/agent?msg=Analiza: Siniestro SIN-2026-04821, DNI 45678912, Placa ABC-123, Robo vehicular S/48500, 12/02/2026 3:15am en Comas. Taller RUC 20601234567.&idagente=investigador-001
```

**Consulta libre del investigador:**
```
/agent?msg=¿Qué protocolo debo seguir si detecto fraude organizado?&idagente=investigador-001
```

**Caso legítimo:**
```
/agent?msg=Analiza: Siniestro SIN-2026-05100, DNI 11223344, Placa DEF-456, Choque S/8200, 10/02/2026 8:30am en Jesús María.&idagente=investigador-001
```

## Estructura del Proyecto

```
FraudShieldAI-Backend/
├── app.py              ← API Flask + Agente ReAct + 7 Tools + RAG
├── Dockerfile          ← Imagen Docker para Cloud Run
└── requirements.txt    ← Dependencias Python
```

## Repositorios Relacionados

| Repo | Descripción |
|------|-------------|
| [fraudshield-frontend-URP](https://github.com/ChrisnoSan/fraudshield-frontend-URP) | Frontend Next.js con chat, dashboard, panel y traces |

## Autor

**Christian Noel Sánchez Huamán**
Universidad Ricardo Palma — Programa de Especialización en Inteligencia Artificial y Generativa (4.ª edición)

---

*FraudShield AI — Proyecto Final Agente IA con LangChain | Perú 2026*
