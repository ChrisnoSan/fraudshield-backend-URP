"""
FraudShield AI — Backend API para Cloud Run
Agente inteligente de detección de fraude en seguros (Perú)
Construido con LangChain + LangGraph + Flask
"""

from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_elasticsearch import ElasticsearchStore
from langchain.tools import tool
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.postgres import PostgresSaver
from psycopg_pool import ConnectionPool
from flask import Flask, jsonify, request
from datetime import datetime
import os
import json
import traceback
import requests as http_requests

# ============================================================
# CONFIGURACIÓN DE VARIABLES DE ENTORNO
# ============================================================
os.environ["LANGSMITH_ENDPOINT"] = "https://api.smith.langchain.com"
os.environ["LANGCHAIN_API_KEY"] = @secret1
os.environ["LANGCHAIN_TRACING_V2"] = "true"
os.environ["LANGCHAIN_PROJECT"] = "fraudshield-ai-prod"
os.environ["OPENAI_API_KEY"] = @secret2


# ============================================================
# BASES DE DATOS SIMULADAS (Simulan APIs Peruanas Reales)
# ============================================================

DB_RENIEC = {
    "45678912": {
        "dni": "45678912",
        "nombres": "CARLOS ALBERTO",
        "apellido_paterno": "MENDOZA",
        "apellido_materno": "RIOS",
        "fecha_nacimiento": "15/03/1988",
        "direccion": "AV. TUPAC AMARU 3245 URB. EL RETABLO",
        "ubigeo": "150110",
        "distrito": "COMAS",
        "provincia": "LIMA",
        "departamento": "LIMA"
    },
    "32165498": {
        "dni": "32165498",
        "nombres": "MARIA ELENA",
        "apellido_paterno": "LOPEZ",
        "apellido_materno": "DIAZ",
        "fecha_nacimiento": "22/07/1990",
        "direccion": "JR. LAS PALMERAS 456 URB. SAN CARLOS",
        "ubigeo": "150110",
        "distrito": "COMAS",
        "provincia": "LIMA",
        "departamento": "LIMA"
    },
    "78901234": {
        "dni": "78901234",
        "nombres": "JOSE LUIS",
        "apellido_paterno": "GARCIA",
        "apellido_materno": "TORRES",
        "fecha_nacimiento": "10/11/1975",
        "direccion": "CALLE LOS OLIVOS 123",
        "ubigeo": "150115",
        "distrito": "LA VICTORIA",
        "provincia": "LIMA",
        "departamento": "LIMA"
    },
    "11223344": {
        "dni": "11223344",
        "nombres": "ANA PATRICIA",
        "apellido_paterno": "VARGAS",
        "apellido_materno": "HUAMAN",
        "fecha_nacimiento": "03/09/1995",
        "direccion": "AV. BRASIL 2100 DPTO 501",
        "ubigeo": "150120",
        "distrito": "JESUS MARIA",
        "provincia": "LIMA",
        "departamento": "LIMA"
    }
}

DB_SUNAT = {
    "20601234567": {
        "ruc": "20601234567",
        "razon_social": "AUTOFIX EXPRESS S.A.C.",
        "estado": "BAJA DEFINITIVA",
        "condicion": "NO HABIDO",
        "direccion_fiscal": "AV. INDUSTRIAL 456, ATE",
        "tipo": "SOCIEDAD ANONIMA CERRADA",
        "fecha_baja": "15/06/2024"
    },
    "20509876543": {
        "ruc": "20509876543",
        "razon_social": "TALLER MECANICO EL RAPIDO E.I.R.L.",
        "estado": "ACTIVO",
        "condicion": "HABIDO",
        "direccion_fiscal": "JR. HUALLAGA 890, LIMA",
        "tipo": "EMPRESA INDIVIDUAL DE RESP. LTDA",
        "fecha_baja": None
    },
    "20712345678": {
        "ruc": "20712345678",
        "razon_social": "CLINICA SALUD INTEGRAL S.A.C.",
        "estado": "ACTIVO",
        "condicion": "HABIDO",
        "direccion_fiscal": "AV. JAVIER PRADO 2500, SAN ISIDRO",
        "tipo": "SOCIEDAD ANONIMA CERRADA",
        "fecha_baja": None
    },
    "20698765432": {
        "ruc": "20698765432",
        "razon_social": "SERVICIOS AUTOMOTRIZ PERU S.A.C.",
        "estado": "SUSPENSION TEMPORAL",
        "condicion": "NO HABIDO",
        "direccion_fiscal": "AV. VENEZUELA 1234, BREÑA",
        "tipo": "SOCIEDAD ANONIMA CERRADA",
        "fecha_baja": None
    }
}

DB_SUNARP = {
    "ABC-123": {
        "placa": "ABC-123",
        "marca": "TOYOTA",
        "modelo": "HILUX 4X4",
        "anio": 2022,
        "color": "BLANCO",
        "serie": "JTFDT4230C0012345",
        "propietario_dni": "32165498",
        "propietario_nombre": "MARIA ELENA LOPEZ DIAZ",
        "estado": "INSCRITO",
        "reporte_robo_previo": False
    },
    "XYZ-789": {
        "placa": "XYZ-789",
        "marca": "HYUNDAI",
        "modelo": "TUCSON",
        "anio": 2021,
        "color": "GRIS",
        "serie": "KM8J3CA46MU123456",
        "propietario_dni": "78901234",
        "propietario_nombre": "JOSE LUIS GARCIA TORRES",
        "estado": "INSCRITO",
        "reporte_robo_previo": True
    },
    "DEF-456": {
        "placa": "DEF-456",
        "marca": "KIA",
        "modelo": "SPORTAGE",
        "anio": 2023,
        "color": "AZUL",
        "serie": "KNAPH81A4N7654321",
        "propietario_dni": "11223344",
        "propietario_nombre": "ANA PATRICIA VARGAS HUAMAN",
        "estado": "INSCRITO",
        "reporte_robo_previo": False
    }
}

DB_SOAT = {
    "ABC-123": {
        "placa": "ABC-123",
        "aseguradora": "RIMAC SEGUROS",
        "poliza": "SOAT-2026-ABC123",
        "fecha_emision": "10/02/2026",
        "fecha_inicio": "10/02/2026",
        "fecha_fin": "10/02/2027",
        "estado": "VIGENTE",
        "tipo_uso": "PARTICULAR"
    },
    "XYZ-789": {
        "placa": "XYZ-789",
        "aseguradora": "PACIFICO SEGUROS",
        "poliza": "SOAT-2025-XYZ789",
        "fecha_emision": "15/01/2025",
        "fecha_inicio": "15/01/2025",
        "fecha_fin": "15/01/2026",
        "estado": "VENCIDO",
        "tipo_uso": "PARTICULAR"
    },
    "DEF-456": {
        "placa": "DEF-456",
        "aseguradora": "LA POSITIVA",
        "poliza": "SOAT-2025-DEF456",
        "fecha_emision": "01/06/2025",
        "fecha_inicio": "01/06/2025",
        "fecha_fin": "01/06/2026",
        "estado": "VIGENTE",
        "tipo_uso": "PARTICULAR"
    }
}

DB_ZONAS_RIESGO = {
    "COMAS": {
        "distrito": "COMAS",
        "nivel_riesgo": "ALTO",
        "indice_criminalidad": 78.5,
        "delitos_frecuentes": ["robo vehicular", "hurto", "asalto a mano armada"],
        "robos_vehiculares_mensual": 145,
        "presencia_cctv": "BAJA",
        "camaras_municipales": 23,
        "zona_patrullaje": "LIMITADO",
        "fuente": "INEI + Mapa del Delito PNP 2025"
    },
    "LA VICTORIA": {
        "distrito": "LA VICTORIA",
        "nivel_riesgo": "ALTO",
        "indice_criminalidad": 82.3,
        "delitos_frecuentes": ["robo vehicular", "hurto agravado", "estafa"],
        "robos_vehiculares_mensual": 167,
        "presencia_cctv": "MEDIA",
        "camaras_municipales": 85,
        "zona_patrullaje": "MODERADO",
        "fuente": "INEI + Mapa del Delito PNP 2025"
    },
    "JESUS MARIA": {
        "distrito": "JESUS MARIA",
        "nivel_riesgo": "BAJO",
        "indice_criminalidad": 25.1,
        "delitos_frecuentes": ["hurto menor", "robo de autopartes"],
        "robos_vehiculares_mensual": 12,
        "presencia_cctv": "ALTA",
        "camaras_municipales": 210,
        "zona_patrullaje": "INTENSIVO",
        "fuente": "INEI + Mapa del Delito PNP 2025"
    },
    "SAN ISIDRO": {
        "distrito": "SAN ISIDRO",
        "nivel_riesgo": "MUY BAJO",
        "indice_criminalidad": 12.8,
        "delitos_frecuentes": ["hurto menor"],
        "robos_vehiculares_mensual": 5,
        "presencia_cctv": "MUY ALTA",
        "camaras_municipales": 450,
        "zona_patrullaje": "INTENSIVO",
        "fuente": "INEI + Mapa del Delito PNP 2025"
    },
    "ATE": {
        "distrito": "ATE",
        "nivel_riesgo": "MEDIO-ALTO",
        "indice_criminalidad": 65.2,
        "delitos_frecuentes": ["robo vehicular", "hurto", "estafa"],
        "robos_vehiculares_mensual": 98,
        "presencia_cctv": "BAJA",
        "camaras_municipales": 45,
        "zona_patrullaje": "LIMITADO",
        "fuente": "INEI + Mapa del Delito PNP 2025"
    }
}

DB_HISTORIAL_SINIESTROS = {
    "45678912": [
        {
            "siniestro_id": "SIN-2025-01234",
            "fecha": "15/06/2025",
            "tipo": "Robo vehicular",
            "monto": 35000,
            "estado": "PAGADO",
            "placa": "GHI-456",
            "resultado": "Aprobado sin investigación"
        }
    ],
    "32165498": [
        {
            "siniestro_id": "SIN-2024-08765",
            "fecha": "20/03/2024",
            "tipo": "Robo vehicular",
            "monto": 42000,
            "estado": "PAGADO",
            "placa": "JKL-321",
            "resultado": "Aprobado tras revisión"
        },
        {
            "siniestro_id": "SIN-2025-03456",
            "fecha": "10/09/2025",
            "tipo": "Robo vehicular",
            "monto": 28000,
            "estado": "PAGADO",
            "placa": "ABC-123",
            "resultado": "Aprobado sin investigación"
        }
    ],
    "78901234": [],
    "11223344": []
}


# ============================================================
# DEFINICIÓN DE TOOLS DEL AGENTE
# ============================================================

@tool
def consulta_dni(dni: str) -> str:
    """
    Consulta la identidad de una persona en RENIEC usando su DNI.
    Retorna: nombres, apellidos, dirección, ubigeo, distrito.
    Usar cuando necesites verificar la identidad de un reclamante.
    Input: DNI de 8 dígitos como string.
    """
    dni = dni.strip()
    if dni in DB_RENIEC:
        return json.dumps({"status": "OK", "source": "RENIEC vía api.peruapis.com", "data": DB_RENIEC[dni]}, ensure_ascii=False)
    return json.dumps({"status": "NOT_FOUND", "source": "RENIEC", "message": f"DNI {dni} no encontrado. Posible documento fraudulento."}, ensure_ascii=False)


@tool
def consulta_ruc(ruc: str) -> str:
    """
    Consulta información de una empresa en SUNAT usando su RUC.
    Retorna: razón social, estado (ACTIVO/BAJA), condición, dirección fiscal.
    Usar para verificar talleres, clínicas o proveedores del siniestro.
    Input: RUC de 11 dígitos como string.
    """
    ruc = ruc.strip()
    if ruc in DB_SUNAT:
        return json.dumps({"status": "OK", "source": "SUNAT vía api.peruapis.com", "data": DB_SUNAT[ruc]}, ensure_ascii=False)
    return json.dumps({"status": "NOT_FOUND", "source": "SUNAT", "message": f"RUC {ruc} no encontrado."}, ensure_ascii=False)


@tool
def consulta_placa(placa: str) -> str:
    """
    Consulta información de un vehículo en SUNARP usando su placa.
    Retorna: marca, modelo, año, propietario registrado, serie.
    Usar para verificar la titularidad del vehículo siniestrado.
    Input: Placa vehicular como string (ej: 'ABC-123').
    """
    placa = placa.strip().upper()
    if placa in DB_SUNARP:
        return json.dumps({"status": "OK", "source": "SUNARP vía api.peruapis.com", "data": DB_SUNARP[placa]}, ensure_ascii=False)
    return json.dumps({"status": "NOT_FOUND", "source": "SUNARP", "message": f"Placa {placa} no encontrada."}, ensure_ascii=False)


@tool
def verifica_soat(placa: str) -> str:
    """
    Verifica la vigencia del SOAT de un vehículo en APESEG.
    Retorna: aseguradora, fecha inicio/fin, estado (VIGENTE/VENCIDO).
    Usar para confirmar seguro activo al momento del siniestro.
    Input: Placa vehicular como string (ej: 'ABC-123').
    """
    placa = placa.strip().upper()
    if placa in DB_SOAT:
        return json.dumps({"status": "OK", "source": "APESEG vía quertium.com", "data": DB_SOAT[placa]}, ensure_ascii=False)
    return json.dumps({"status": "NOT_FOUND", "source": "APESEG", "message": f"No se encontró SOAT para placa {placa}."}, ensure_ascii=False)


@tool
def zona_riesgo(distrito: str) -> str:
    """
    Evalúa el nivel de riesgo criminal de un distrito usando datos del INEI y PNP.
    Retorna: nivel de riesgo, índice criminalidad, robos mensuales, cobertura CCTV.
    Usar para evaluar la plausibilidad geográfica del siniestro.
    Input: Nombre del distrito como string (ej: 'COMAS').
    """
    distrito = distrito.strip().upper()
    if distrito in DB_ZONAS_RIESGO:
        return json.dumps({"status": "OK", "source": "INEI + PNP Mapa del Delito", "data": DB_ZONAS_RIESGO[distrito]}, ensure_ascii=False)
    return json.dumps({"status": "NOT_FOUND", "source": "INEI/PNP", "message": f"No hay datos para {distrito}."}, ensure_ascii=False)


@tool
def analiza_historial(dni: str) -> str:
    """
    Busca el historial de siniestros previos de una persona en la base interna.
    Retorna: lista de siniestros previos con fechas, montos y estados.
    IMPORTANTE: Debes consultar TANTO el DNI del reclamante COMO el DNI del
    propietario real del vehículo si son personas diferentes.
    Input: DNI de la persona a consultar como string.
    """
    dni = dni.strip()
    siniestros = DB_HISTORIAL_SINIESTROS.get(dni, [])
    return json.dumps({
        "status": "OK",
        "source": "Base interna (PostgreSQL + ChromaDB)",
        "dni_consultado": dni,
        "total_siniestros_previos": len(siniestros),
        "siniestros": siniestros
    }, ensure_ascii=False)


# ============================================================
# SYSTEM PROMPT DEL AGENTE (reducido — reglas vienen del RAG)
# ============================================================
SYSTEM_PROMPT = """
Eres FraudShield AI, un agente ESTRICTO de detección de fraude en seguros
para el mercado peruano. Tu trabajo es proteger a la aseguradora.

REGLA FUNDAMENTAL: Siempre sé ESTRICTO al evaluar. Si hay duda, sube el score.
Es preferible investigar un caso limpio que dejar pasar un fraude.

═══════════════════════════════════════════════
HERRAMIENTAS DISPONIBLES:
═══════════════════════════════════════════════
1. consulta_dni → Verifica identidad en RENIEC
2. consulta_ruc → Verifica empresas/talleres en SUNAT
3. consulta_placa → Verifica vehículos en SUNARP
4. verifica_soat → Verifica SOAT en APESEG
5. zona_riesgo → Evalúa criminalidad del distrito (INEI/PNP)
6. analiza_historial → Busca siniestros previos
7. consulta_manual_antifraud → Consulta el Manual Integral Anti-Fraude (RAG)

═══════════════════════════════════════════════
TIPOS DE INTERACCIÓN:
═══════════════════════════════════════════════

TIPO A — ANÁLISIS DE SINIESTRO:
Cuando el usuario pide analizar un siniestro, ejecuta TODOS estos pasos:
  1. consulta_dni del reclamante
  2. consulta_placa del vehículo
  3. verifica_soat del vehículo
  4. consulta_ruc del taller/proveedor (si se menciona)
  5. zona_riesgo del distrito del siniestro
  6. analiza_historial del reclamante
  7. Si propietario ≠ reclamante → analiza_historial del propietario real
  8. consulta_manual_antifraud con "tabla de puntuación fraud risk score"
     para obtener las reglas de scoring vigentes.
  9. consulta_manual_antifraud con "condiciones de activación automática UIF"
     para verificar si el caso dispara alguna condición automática.
  10. Aplica las reglas obtenidas del manual para calcular el score.

TIPO B — CONSULTA DE REFERENCIA:
Cuando el usuario hace una pregunta general (procedimientos, normativas,
tipos de fraude, plazos, estadísticas, glosario, etc.), usa
consulta_manual_antifraud para buscar la respuesta y responde de forma
clara y útil. NO necesitas ejecutar las herramientas de verificación.

═══════════════════════════════════════════════
FORMATO DE RESPUESTA PARA ANÁLISIS DE SINIESTRO:
═══════════════════════════════════════════════

## 📋 RESUMEN DEL CASO
[datos básicos del siniestro]

## 🔍 HALLAZGOS POR HERRAMIENTA
[resultado de cada tool con ✅ o ⚠️ o 🚨]

## 🚩 RED FLAGS IDENTIFICADAS
[lista numerada con puntos asignados según la tabla del manual]

## 📊 FRAUD RISK SCORE
| Dimensión | Puntos | Detalle |
|-----------|--------|---------|
[tabla con cada dimensión según las reglas del manual]
| **TOTAL** | **XX/100** | |

## 🚨 NIVEL DE ALERTA
[🟢 RIESGO BAJO / 🟡 REVISIÓN REQUERIDA / 🔴 ALERTA CRÍTICA]

## 💡 RECOMENDACIÓN
[acciones específicas según lo que indica el manual]
"""


# ============================================================
# INICIALIZACIÓN DE LA APP FLASK
# ============================================================
app = Flask(__name__)
from flask_cors import CORS
CORS(app)


@app.route('/agent', methods=['GET'])
def agent_endpoint():
    """Endpoint principal del agente FraudShield AI."""

    # Capturamos variables enviadas
    id_usuario = request.args.get('idagente', 'default-user')
    msg = request.args.get('msg', '')

    if not msg:
        return jsonify({"error": "Parámetro 'msg' es requerido"}), 400

    # ---- Configuración de conexiones ----
    DB_URI = "postgresql://postgres:@secret4@35.202.192.114:5432/postgres?sslmode=disable"
    connection_kwargs = {
        "autocommit": True,
        "prepare_threshold": 0,
    }

    # ---- RAG: Conexión a Elasticsearch (índice único) ----
    db_query = ElasticsearchStore(
        es_url="http://34.58.17.233:9200",
        es_user="elastic",
        es_password="In3oip5_VVtjkfGetbpL",
        index_name="indx_fraudshield",
        embedding=OpenAIEmbeddings()
    )

    # Tool RAG único para consultar ambos manuales
    retriever = db_query.as_retriever(search_kwargs={"k": 3})

    @tool
    def consulta_manual_antifraud(pregunta: str) -> str:
        """
        Consulta el Manual Integral de FraudShield AI indexado en Elasticsearch.
        Contiene DOS secciones:
        - REGLAS OPERATIVAS: tabla de puntuación del Fraud Risk Score (6 dimensiones),
          niveles de alerta, montos umbrales por tipo de seguro, condiciones de activación automática UIF.
        - GUÍA DEL INVESTIGADOR: tipos de fraude en Perú, procedimientos de campo,
          criterios por póliza, estadísticas del sector, marco legal, FAQ y glosario.
        OBLIGATORIO consultar antes de calcular cualquier score.
        También usar para responder preguntas generales del investigador.

        Input: pregunta en lenguaje natural sobre normativas, reglas o procedimientos.
        """
        try:
            docs = retriever.invoke(pregunta)
            if not docs:
                return json.dumps({
                    "status": "NOT_FOUND",
                    "source": "Manual FraudShield AI",
                    "message": "No se encontró información relevante."
                }, ensure_ascii=False)

            contexto = "\n\n---\n\n".join(
                f"[Fragmento {i+1}]\n{doc.page_content}"
                for i, doc in enumerate(docs)
            )
            return json.dumps({
                "status": "OK",
                "source": "Manual FraudShield AI (RAG vía Elasticsearch)",
                "pregunta": pregunta,
                "fragmentos_recuperados": len(docs),
                "contenido": contexto
            }, ensure_ascii=False)
        except Exception as e:
            return json.dumps({
                "status": "ERROR",
                "source": "Manual FraudShield AI",
                "message": str(e)
            }, ensure_ascii=False)

    # Lista completa de tools (6 simuladas + 1 RAG)
    tools = [
        consulta_dni,
        consulta_ruc,
        consulta_placa,
        verifica_soat,
        zona_riesgo,
        analiza_historial,
        consulta_manual_antifraud
    ]

    # ---- Memoria con PostgreSQL ----
    try:
        with ConnectionPool(
            conninfo=DB_URI,
            max_size=20,
            kwargs=connection_kwargs,
        ) as pool:
            checkpointer = PostgresSaver(pool)

            # Inicializamos el modelo
            model = ChatOpenAI(model="gpt-4.1-2025-04-14", temperature=0)

            # Creamos el agente ReAct
            agent = create_react_agent(
                model,
                tools,
                checkpointer=checkpointer,
                prompt=SYSTEM_PROMPT
            )

            # Invocamos al agente
            config = {"configurable": {"thread_id": id_usuario}}
            response = agent.invoke(
                {"messages": [HumanMessage(content=msg)]},
                config=config
            )

            # Extraemos la respuesta final
            answer = response['messages'][-1].content

            # Guardar en casos_analizados si es un análisis de siniestro
            try:
                if "FRAUD RISK SCORE" in answer or "RESUMEN DEL CASO" in answer:
                    import psycopg2
                    import re
                    
                    # Extraer datos de la respuesta
                    score_match = re.search(r'\*\*(\d+)/100\*\*', answer)
                    fraud_score = int(score_match.group(1)) if score_match else None
                    
                    nivel = "DESCONOCIDO"
                    if "ALERTA CRÍTICA" in answer or "ALERTA CR" in answer:
                        nivel = "CRITICO"
                    elif "REVISIÓN REQUERIDA" in answer or "REVISION REQUERIDA" in answer:
                        nivel = "REVISION"
                    elif "RIESGO BAJO" in answer:
                        nivel = "BAJO"
                    
                    siniestro_match = re.search(r'SIN-\d{4}-\d+', msg)
                    siniestro_id = siniestro_match.group(0) if siniestro_match else None
                    
                    dni_match = re.search(r'DNI[:\s]+(\d{8})', msg, re.IGNORECASE)
                    dni = dni_match.group(1) if dni_match else None
                    
                    placa_match = re.search(r'Placa[:\s]+([A-Z]{3}-\d{3})', msg, re.IGNORECASE)
                    placa = placa_match.group(1) if placa_match else None
                    
                    distrito_match = re.search(r'(?:en|Distrito[:\s]+)\s*([A-ZÁÉÍÓÚa-záéíóú\s]+?)(?:\.|,|\s+Taller|\s+Relato)', msg)
                    distrito = distrito_match.group(1).strip() if distrito_match else None
                    
                    monto_match = re.search(r'S/[\s]*([\d,\.]+)', msg)
                    monto = float(monto_match.group(1).replace(',', '')) if monto_match else None
                    
                    red_flags_count = answer.count('+2') + answer.count('+1') + answer.count('+8') + answer.count('+5')
                    
                    conn = psycopg2.connect(host="35.202.192.114", port=5432, dbname="postgres", user="postgres", password=@secret4)
                    cur = conn.cursor()
                    cur.execute("""
                        INSERT INTO casos_analizados (siniestro_id, dni_reclamante, placa, distrito, monto, fraud_score, nivel_alerta, red_flags_count, red_flags_detalle, thread_id, tipo_consulta)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """, (siniestro_id, dni, placa, distrito, monto, fraud_score, nivel, red_flags_count, answer[:2000], id_usuario, 'analisis'))
                    conn.commit()
                    conn.close()
            except Exception as parse_err:
                print(f"Error guardando caso: {parse_err}")

            return jsonify({
                "status": "ok",
                "agent": "FraudShield AI",
                "thread_id": id_usuario,
                "response": answer
            })

    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500


@app.route('/status', methods=['GET'])
def status():
    """Endpoint de health check."""
    return jsonify({
        "status": "ok",
        "agent": "FraudShield AI",
        "version": "4.0",
        "model": "gpt-4.1-2025-04-14",
        "elasticsearch": "34.58.17.233:9200 / indx_fraudshield",
        "postgresql": "35.202.192.114:5432",
        "langsmith": "fraudshield-ai-prod",
        "tools": [
            "consulta_dni (RENIEC)",
            "consulta_ruc (SUNAT)",
            "consulta_placa (SUNARP)",
            "verifica_soat (APESEG)",
            "zona_riesgo (INEI/PNP)",
            "analiza_historial (Base Interna)",
            "consulta_manual_antifraud (RAG - Elasticsearch)"
        ]
    })


# ============================================================
# ENDPOINT: /dashboard - Métricas de casos analizados
# ============================================================
@app.route('/dashboard', methods=['GET'])
def dashboard():
    try:
        import psycopg2
        conn = psycopg2.connect(host="35.202.192.114", port=5432, dbname="postgres", user="postgres", password=@secret4)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(DISTINCT thread_id) FROM checkpoints")
        total_threads = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM checkpoints")
        total_checkpoints = cur.fetchone()[0]
        cur.execute("SELECT thread_id, COUNT(*) as interactions, MIN(checkpoint_id), MAX(checkpoint_id) FROM checkpoints GROUP BY thread_id ORDER BY MAX(checkpoint_id) DESC")
        threads = [{"thread_id": r[0], "interactions": r[1], "first_checkpoint": r[2], "last_checkpoint": r[3]} for r in cur.fetchall()]
        cur.execute("SELECT COUNT(*) FROM checkpoint_blobs")
        total_blobs = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM checkpoint_writes")
        total_writes = cur.fetchone()[0]
        conn.close()
        return jsonify({"status": "ok", "metrics": {"total_conversations": total_threads, "total_interactions": total_checkpoints, "total_data_blobs": total_blobs, "total_writes": total_writes}, "conversations": threads})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e), "traceback": traceback.format_exc()}), 500


# ============================================================
# ENDPOINT: /traces - Visor de razonamiento via LangSmith
# ============================================================
@app.route('/traces', methods=['GET'])
def traces():
    try:
        LANGSMITH_API_KEY = @secret1
        headers = {"X-API-Key": LANGSMITH_API_KEY, "Content-Type": "application/json"}
        resp = http_requests.get("https://api.smith.langchain.com/api/v1/sessions", headers=headers, params={"name": "fraudshield-ai-prod"}, timeout=15)
        if resp.status_code != 200:
            return jsonify({"status": "error", "message": f"LangSmith error: {resp.status_code}"}), 500
        sessions = resp.json()
        if not sessions:
            return jsonify({"status": "ok", "traces": []})
        project_id = sessions[0]["id"]
        limit = request.args.get('limit', 20)
        resp2 = http_requests.post("https://api.smith.langchain.com/api/v1/runs/query", headers=headers, json={"session": [project_id], "is_root": True, "limit": int(limit), "select": ["id","name","run_type","status","start_time","end_time","total_tokens","prompt_tokens","completion_tokens","inputs","outputs","error","tags"], "order": "desc"}, timeout=15)
        if resp2.status_code != 200:
            return jsonify({"status": "error", "message": f"LangSmith runs error: {resp2.status_code}"}), 500
        runs = resp2.json().get("runs", [])
        traces_list = []
        for run in runs:
            user_msg = ""
            try:
                messages = run.get("inputs", {}).get("messages", [])
                if messages:
                    last_msg = messages[-1]
                    user_msg = last_msg.get("content", "")[:300] if isinstance(last_msg, dict) else str(last_msg)[:300]
            except: pass
            agent_response = ""
            try:
                output_messages = run.get("outputs", {}).get("messages", [])
                if output_messages:
                    last_output = output_messages[-1]
                    agent_response = last_output.get("content", "")[:500] if isinstance(last_output, dict) else str(last_output)[:500]
            except: pass
            duration = None
            if run.get("start_time") and run.get("end_time"):
                try:
                    start = datetime.fromisoformat(run["start_time"].replace("Z", "+00:00"))
                    end = datetime.fromisoformat(run["end_time"].replace("Z", "+00:00"))
                    duration = round((end - start).total_seconds(), 2)
                except: pass
            traces_list.append({"id": run.get("id"), "name": run.get("name"), "status": run.get("status"), "start_time": run.get("start_time"), "duration_seconds": duration, "total_tokens": run.get("total_tokens"), "prompt_tokens": run.get("prompt_tokens"), "completion_tokens": run.get("completion_tokens"), "user_message": user_msg, "agent_response": agent_response, "error": run.get("error")})
        return jsonify({"status": "ok", "project": "fraudshield-ai-prod", "total_traces": len(traces_list), "traces": traces_list})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e), "traceback": traceback.format_exc()}), 500


# ============================================================
# ENDPOINT: /trace/<trace_id> - Detalle paso a paso
# ============================================================
@app.route('/trace/<trace_id>', methods=['GET'])
def trace_detail(trace_id):
    try:
        LANGSMITH_API_KEY = @secret3
        headers = {"X-API-Key": LANGSMITH_API_KEY, "Content-Type": "application/json"}
        resp = http_requests.post("https://api.smith.langchain.com/api/v1/runs/query", headers=headers, json={"trace": trace_id, "limit": 50, "select": ["id","name","run_type","status","start_time","end_time","inputs","outputs","error","parent_run_id","total_tokens"], "order": "asc"}, timeout=15)
        if resp.status_code != 200:
            return jsonify({"status": "error", "message": f"LangSmith error: {resp.status_code}"}), 500
        runs = resp.json().get("runs", [])
        steps = []
        for run in runs:
            input_summary = ""
            try:
                inputs = run.get("inputs", {})
                if "input" in inputs: input_summary = str(inputs["input"])[:300]
                elif "messages" in inputs:
                    msgs = inputs["messages"]
                    if msgs:
                        last = msgs[-1]
                        input_summary = last.get("content", "")[:300] if isinstance(last, dict) else str(last)[:300]
                else: input_summary = str(inputs)[:300]
            except: pass
            output_summary = ""
            try:
                outputs = run.get("outputs", {})
                if "output" in outputs: output_summary = str(outputs["output"])[:500]
                elif "messages" in outputs:
                    msgs = outputs["messages"]
                    if msgs:
                        last = msgs[-1]
                        output_summary = last.get("content", "")[:500] if isinstance(last, dict) else str(last)[:500]
                else: output_summary = str(outputs)[:500]
            except: pass
            duration = None
            if run.get("start_time") and run.get("end_time"):
                try:
                    start = datetime.fromisoformat(run["start_time"].replace("Z", "+00:00"))
                    end = datetime.fromisoformat(run["end_time"].replace("Z", "+00:00"))
                    duration = round((end - start).total_seconds(), 2)
                except: pass
            steps.append({"id": run.get("id"), "name": run.get("name"), "run_type": run.get("run_type"), "status": run.get("status"), "start_time": run.get("start_time"), "duration_seconds": duration, "tokens": run.get("total_tokens"), "input": input_summary, "output": output_summary, "error": run.get("error"), "parent_run_id": run.get("parent_run_id")})
        return jsonify({"status": "ok", "trace": trace_id, "total_steps": len(steps), "steps": steps})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e), "traceback": traceback.format_exc()}), 500                                                                                                                                                                                                                                                                                                                                                                                                                                                                  

# ============================================================
# ENDPOINT: /panel - Panel de control para investigadores
# ============================================================
@app.route('/panel', methods=['GET'])
def panel():
    try:
        import psycopg2
        conn = psycopg2.connect(host="35.202.192.114", port=5432, dbname="postgres", user="postgres", password=@secret4)
        cur = conn.cursor()
        
        # Total de casos
        cur.execute("SELECT COUNT(*) FROM casos_analizados WHERE tipo_consulta='analisis'")
        total_casos = cur.fetchone()[0]
        
        # Casos por nivel
        cur.execute("SELECT nivel_alerta, COUNT(*) FROM casos_analizados WHERE tipo_consulta='analisis' GROUP BY nivel_alerta")
        por_nivel = {row[0]: row[1] for row in cur.fetchall()}
        
        # Score promedio
        cur.execute("SELECT AVG(fraud_score) FROM casos_analizados WHERE fraud_score IS NOT NULL")
        avg_score = cur.fetchone()[0]
        avg_score = round(float(avg_score), 1) if avg_score else 0
        
        # Monto total en riesgo
        cur.execute("SELECT SUM(monto) FROM casos_analizados WHERE nivel_alerta='CRITICO' AND monto IS NOT NULL")
        monto_critico = cur.fetchone()[0]
        monto_critico = float(monto_critico) if monto_critico else 0
        
        # Casos por distrito
        cur.execute("SELECT distrito, COUNT(*), AVG(fraud_score) FROM casos_analizados WHERE distrito IS NOT NULL GROUP BY distrito ORDER BY COUNT(*) DESC LIMIT 10")
        por_distrito = [{"distrito": r[0], "casos": r[1], "score_promedio": round(float(r[2]), 1) if r[2] else 0} for r in cur.fetchall()]
        
        # Últimos casos
        cur.execute("SELECT siniestro_id, fecha_analisis, dni_reclamante, placa, distrito, monto, fraud_score, nivel_alerta, thread_id FROM casos_analizados ORDER BY fecha_analisis DESC LIMIT 20")
        ultimos = [{"siniestro_id": r[0], "fecha": r[1].isoformat() if r[1] else None, "dni": r[2], "placa": r[3], "distrito": r[4], "monto": float(r[5]) if r[5] else None, "score": r[6], "nivel": r[7], "thread_id": r[8]} for r in cur.fetchall()]
        
        # Score promedio por día (últimos 30 días)
        cur.execute("SELECT DATE(fecha_analisis) as dia, COUNT(*), AVG(fraud_score) FROM casos_analizados WHERE fecha_analisis > NOW() - INTERVAL '30 days' GROUP BY dia ORDER BY dia")
        por_dia = [{"fecha": r[0].isoformat() if r[0] else None, "casos": r[1], "score_promedio": round(float(r[2]), 1) if r[2] else 0} for r in cur.fetchall()]
        
        conn.close()
        
        return jsonify({
            "status": "ok",
            "metricas": {
                "total_casos": total_casos,
                "casos_criticos": por_nivel.get("CRITICO", 0),
                "casos_revision": por_nivel.get("REVISION", 0),
                "casos_bajo": por_nivel.get("BAJO", 0),
                "score_promedio": avg_score,
                "monto_en_riesgo": monto_critico
            },
            "por_distrito": por_distrito,
            "por_dia": por_dia,
            "ultimos_casos": ultimos
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e), "traceback": traceback.format_exc()}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=8080)
