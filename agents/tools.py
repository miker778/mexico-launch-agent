import json
import logging
import os
import uuid
from typing import Optional

log = logging.getLogger(__name__)

GCS_BUCKET = os.environ.get("GCS_BUCKET", "mexico-launch-plans")

def _gcs_save(tracking_id: str, plan: dict) -> None:
    try:
        from google.cloud import storage
        client = storage.Client()
        blob = client.bucket(GCS_BUCKET).blob(f"{tracking_id}.json")
        blob.upload_from_string(json.dumps(plan, ensure_ascii=False), content_type="application/json")
    except Exception as e:
        log.warning("GCS save failed (non-fatal): %s", e)

def _gcs_load(tracking_id: str) -> Optional[dict]:
    try:
        from google.cloud import storage
        client = storage.Client()
        blob = client.bucket(GCS_BUCKET).blob(f"{tracking_id}.json")
        if blob.exists():
            return json.loads(blob.download_as_text())
    except Exception as e:
        log.warning("GCS load failed: %s", e)
    return None

_project_root = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.environ.get("DATA_DIR") or (
    "/tmp/data" if os.environ.get("K_SERVICE") else os.path.join(_project_root, "data")
)

ENTITY_DATA = {
    "persona_fisica": {
        "name": "Persona Física con Actividad Empresarial",
        "liability": "Ilimitada",
        "setup_cost_mxn": "0",
        "setup_time": "1 día",
        "tax_regime": "RESICO (1%–2.5% sobre flujo) o Actividad Empresarial",
        "income_cap_mxn": 3500000,
        "notary_required": False,
    },
    "sas": {
        "name": "Sociedad por Acciones Simplificada (SAS)",
        "liability": "Limitada al capital",
        "setup_cost_mxn": "0 (gratis, en línea)",
        "setup_time": "24 horas",
        "tax_regime": "RESICO personas morales (~2% sobre ingresos)",
        "income_cap_mxn": 5000000,
        "notary_required": False,
    },
    "srl": {
        "name": "Sociedad de Responsabilidad Limitada (SRL)",
        "liability": "Limitada al capital",
        "setup_cost_mxn": "$15,000–$35,000 MXN (notario)",
        "setup_time": "2–6 semanas",
        "tax_regime": "General personas morales (ISR 30%)",
        "income_cap_mxn": None,
        "notary_required": True,
    },
    "sa": {
        "name": "Sociedad Anónima (SA)",
        "liability": "Limitada al capital",
        "setup_cost_mxn": "$20,000–$50,000+ MXN (notario)",
        "setup_time": "2–8 semanas",
        "tax_regime": "General personas morales (ISR 30%)",
        "income_cap_mxn": None,
        "notary_required": True,
    },
}

ENTITY_DATA["resico_rapido"] = {
    "name": "Persona Física — RESICO (Régimen Simplificado de Confianza)",
    "liability": "Ilimitada (patrimonio personal no protegido)",
    "setup_cost_mxn": "$0",
    "setup_time": "2–6 semanas (bloqueado por cita SAT)",
    "tax_regime": "RESICO: 1%–2.5% sobre ingresos, sin contabilidad compleja",
    "income_cap_mxn": 3500000,
    "notary_required": False,
}
ENTITY_DATA["extranjero_empresa"] = {
    "name": "Persona Física / SAS con RFC de Extranjero",
    "liability": "Limitada si forma SAS; ilimitada si solo persona física",
    "setup_cost_mxn": "$0–$8,000 MXN (derechos migratorios)",
    "setup_time": "4–12 semanas (bloqueado por trámite migratorio)",
    "tax_regime": "RESICO o Régimen General según ingresos",
    "income_cap_mxn": None,
    "notary_required": False,
}
ENTITY_DATA["vendedor_digital"] = {
    "name": "Persona Física — Plataformas Digitales / RESICO",
    "liability": "Ilimitada",
    "setup_cost_mxn": "$0",
    "setup_time": "2–6 semanas",
    "tax_regime": "RESICO o Régimen Plataformas Tecnológicas (retención automática)",
    "income_cap_mxn": 3500000,
    "notary_required": False,
}

DOCUMENT_CHECKLISTS = {
    "persona_fisica": [
        {"id": 1, "title": "Obtener e.firma (FIEL)", "entity": "SAT", "url": "https://www.sat.gob.mx", "url_label": "Agendar cita en el SAT", "cost": "$0", "time": "7–21 días ⚠ cita SAT", "notes": "Llevar INE, comprobante de domicilio, USB, CURP. La cita es el cuello de botella real — agenda con anticipación."},
        {"id": 2, "title": "Inscripción al RFC", "entity": "SAT", "url": "https://www.sat.gob.mx", "url_label": "Ir al portal del SAT", "cost": "$0", "time": "Día de la cita (1 día)", "notes": "Elegir régimen RESICO si ingresos <$3.5M/año. Pedir Constancia de Situación Fiscal."},
        {"id": 3, "title": "Obtener CSD (Certificado de Sello Digital)", "entity": "SAT", "url": "https://www.sat.gob.mx", "url_label": "Portal SAT", "cost": "$0", "time": "Inmediato con e.firma", "notes": "Necesario para emitir CFDI (facturas electrónicas). Se hace en línea el mismo día."},
        {"id": 4, "title": "Contratar PAC para facturación", "entity": "PAC (proveedor externo)", "url": "https://www.facturama.mx", "url_label": "Ver Facturama", "cost": "$200–$800/mes", "time": "1 día", "notes": "También puedes revisar Contable, Factureya, o Comprobantedigital.mx."},
        {"id": 5, "title": "Licencia de funcionamiento municipal", "entity": "Alcaldía / Municipio", "url": "https://siapem.cdmx.gob.mx", "url_label": "SIAPEM CDMX", "cost": "$500–$3,000", "time": "1–30 días (varía por municipio)", "notes": "En CDMX usar SIAPEM. Negocios de bajo riesgo califican para SARE: apertura en 1 día. Verificar uso de suelo antes de firmar renta."},
        {"id": 6, "title": "Registro de marca (opcional pero recomendado)", "entity": "IMPI", "url": "https://siga.impi.gob.mx", "url_label": "Ir a IMPI", "cost": "$3,200–$3,500/clase", "time": "4–6 meses (proceso IMPI)", "notes": "Protege tu nombre por 10 años renovables. La solicitud se presenta en días — el proceso de examen tarda meses."},
    ],
    "sas": [
        {"id": 1, "title": "Obtener e.firma de cada socio", "entity": "SAT", "url": "https://www.sat.gob.mx", "url_label": "Agendar cita en el SAT", "cost": "$0", "time": "7–21 días ⚠ cita SAT", "notes": "Todos los socios necesitan su e.firma activa. Llevar INE, comprobante de domicilio, USB, CURP. Agendar citas para todos en paralelo."},
        {"id": 2, "title": "Autorización de denominación (nombre de la empresa)", "entity": "Secretaría de Economía (MUA)", "url": "https://mua.economia.gob.mx", "url_label": "Ir al MUA", "cost": "$0", "time": "1–3 días (<72 horas)", "notes": "Solo un socio hace este trámite en línea. El nombre legal no es tu marca — eso es aparte en IMPI."},
        {"id": 3, "title": "Constitución SAS en línea", "entity": "Secretaría de Economía", "url": "https://www.gob.mx/tramites/ficha/constitucion-de-sociedad-por-acciones-simplificada-sas/SE278", "url_label": "Ir a tuempresa.gob.mx", "cost": "$0", "time": "1 día (24 horas)", "notes": "Todo en línea con tu e.firma. Incluye: acta constitutiva, RFC, RPC, e.firma de la empresa, alta patronal IMSS."},
        {"id": 4, "title": "Contratar PAC para facturación electrónica", "entity": "PAC (proveedor externo)", "url": "https://www.facturama.mx", "url_label": "Ver Facturama", "cost": "$200–$800/mes", "time": "1 día", "notes": "Usar la e.firma de la empresa (no la personal). Planes desde $200/mes para bajo volumen."},
        {"id": 5, "title": "Licencia de funcionamiento municipal", "entity": "Alcaldía / Municipio", "url": "https://siapem.cdmx.gob.mx", "url_label": "SIAPEM CDMX", "cost": "$500–$3,000", "time": "1–30 días (varía por municipio)", "notes": "CDMX: usar SIAPEM. Negocios de bajo riesgo califican para SARE: licencia en 1 día. Verificar uso de suelo antes de firmar renta."},
        {"id": 6, "title": "Registro de marca en IMPI", "entity": "IMPI", "url": "https://siga.impi.gob.mx", "url_label": "Ir a IMPI", "cost": "$3,200–$3,500/clase", "time": "4–6 meses (proceso IMPI)", "notes": "Registrar a nombre de la SAS. La marca es distinta del nombre legal de la empresa."},
        {"id": 7, "title": "Alta de empleados en IMSS (si aplica)", "entity": "IMSS", "url": "https://idse.imss.gob.mx", "url_label": "Portal IDSE IMSS", "cost": "~25–30% del salario (cuota empleador)", "time": "1–2 días", "notes": "Para SAS el alta patronal ya está hecha. Solo falta registrar trabajadores. Multa por no registrar: $5,000–$30,000."},
    ],
    "srl": [
        {"id": 1, "title": "Obtener e.firma de cada socio", "entity": "SAT", "url": "https://www.sat.gob.mx", "url_label": "Agendar cita en el SAT", "cost": "$0", "time": "7–21 días ⚠ cita SAT", "notes": "Todos los socios necesitan e.firma activa."},
        {"id": 2, "title": "Autorización de denominación", "entity": "Secretaría de Economía (MUA)", "url": "https://mua.economia.gob.mx", "url_label": "Ir al MUA", "cost": "$0", "time": "1–3 días (<72 horas)", "notes": "Un solo socio hace el trámite en línea."},
        {"id": 3, "title": "Redactar estatutos sociales", "entity": "Notario / Abogado", "url": None, "url_label": None, "cost": "Incluido en honorarios notariales", "time": "7–21 días", "notes": "Definir: objeto social, capital, administración, duración, domicilio."},
        {"id": 4, "title": "Firma de escritura constitutiva ante notario", "entity": "Notario Público", "url": None, "url_label": None, "cost": "$15,000–$35,000 MXN", "time": "1 día (firma)", "notes": "Comparar precios entre notarios. Preguntar si se especializan en derecho corporativo."},
        {"id": 5, "title": "Inscripción en Registro Público de Comercio", "entity": "RPC / Notario", "url": "https://rpc.economia.gob.mx", "url_label": "Portal RPC", "cost": "Incluido en notaría", "time": "7–30 días ⚠ RPC", "notes": "El notario hace el trámite. El RPC puede tardar varias semanas."},
        {"id": 6, "title": "Alta patronal IMSS + registro trabajadores", "entity": "IMSS", "url": "https://idse.imss.gob.mx", "url_label": "Portal IDSE IMSS", "cost": "~25–30% del salario", "time": "1–2 días", "notes": "Obligatorio si tienes empleados."},
        {"id": 7, "title": "Contratar PAC para CFDI", "entity": "PAC", "url": "https://www.facturama.mx", "url_label": "Ver Facturama", "cost": "$200–$800/mes", "time": "1 día", "notes": ""},
        {"id": 8, "title": "Licencia municipal", "entity": "Alcaldía", "url": "https://siapem.cdmx.gob.mx", "url_label": "SIAPEM CDMX", "cost": "$1,000–$15,000", "time": "1–30 días (varía por municipio)", "notes": "Varía mucho por municipio. En CDMX usar SIAPEM."},
        {"id": 9, "title": "Registro de marca IMPI", "entity": "IMPI", "url": "https://siga.impi.gob.mx", "url_label": "Ir a IMPI", "cost": "$3,200–$3,500/clase", "time": "4–6 meses (proceso IMPI)", "notes": ""},
    ],
    "sa": [
        {"id": 1, "title": "Obtener e.firma de cada accionista", "entity": "SAT", "url": "https://www.sat.gob.mx", "url_label": "Agendar cita en el SAT", "cost": "$0", "time": "7–21 días ⚠ cita SAT", "notes": ""},
        {"id": 2, "title": "Autorización de denominación", "entity": "MUA", "url": "https://mua.economia.gob.mx", "url_label": "Ir al MUA", "cost": "$0", "time": "1–3 días (<72 horas)", "notes": ""},
        {"id": 3, "title": "Redactar estatutos sociales", "entity": "Notario / Abogado corporativo", "url": None, "url_label": None, "cost": "Incluido en honorarios", "time": "7–21 días", "notes": "Definir estructura: administrador único o consejo, comisario."},
        {"id": 4, "title": "Firma de escritura constitutiva ante notario", "entity": "Notario Público", "url": None, "url_label": None, "cost": "$20,000–$50,000+ MXN", "time": "1 día (firma)", "notes": "20% del capital en efectivo debe estar pagado."},
        {"id": 5, "title": "Inscripción en RPC", "entity": "RPC / Notario", "url": "https://rpc.economia.gob.mx", "url_label": "Portal RPC", "cost": "Incluido", "time": "7–30 días ⚠ RPC", "notes": ""},
        {"id": 6, "title": "Alta patronal IMSS + registro trabajadores", "entity": "IMSS", "url": "https://idse.imss.gob.mx", "url_label": "Portal IDSE IMSS", "cost": "~25–30% del salario", "time": "1–2 días", "notes": ""},
        {"id": 7, "title": "Contratar PAC para CFDI", "entity": "PAC", "url": "https://www.facturama.mx", "url_label": "Ver Facturama", "cost": "$200–$800/mes", "time": "1 día", "notes": ""},
        {"id": 8, "title": "Licencia municipal", "entity": "Alcaldía", "url": "https://siapem.cdmx.gob.mx", "url_label": "SIAPEM CDMX", "cost": "$1,000–$15,000", "time": "1–30 días (varía por municipio)", "notes": "Varía por municipio. En CDMX usar SIAPEM."},
        {"id": 9, "title": "Registro de marca IMPI", "entity": "IMPI", "url": "https://siga.impi.gob.mx", "url_label": "Ir a IMPI", "cost": "$3,200–$3,500/clase", "time": "4–6 meses (proceso IMPI)", "notes": ""},
    ],
}

DOCUMENT_CHECKLISTS["resico_rapido"] = [
    {"id": 1, "title": "Obtener CURP (si no tienes)", "entity": "RENAPO", "url": "https://www.gob.mx/curp", "url_label": "Consultar CURP en gob.mx", "cost": "$0", "time": "Inmediato en línea", "notes": "Solo necesitas datos de tu acta de nacimiento o INE. Si ya tienes CURP, salta este paso."},
    {"id": 2, "title": "Tramitar e.firma en el SAT", "entity": "SAT", "url": "https://www.sat.gob.mx/tramites/16703/obten-tu-certificado-de-e.firma", "url_label": "Agendar cita SAT", "cost": "$0", "time": "7–21 días ⚠ cita SAT", "notes": "Lleva: INE vigente, CURP, comprobante de domicilio (no mayor a 3 meses), USB vacío. La cita es el cuello de botella — agenda lo antes posible."},
    {"id": 3, "title": "Inscripción al RFC como Persona Física", "entity": "SAT", "url": "https://www.sat.gob.mx", "url_label": "Portal SAT", "cost": "$0", "time": "Día de la cita (1 día)", "notes": "Al hacer el RFC, elige el régimen RESICO (Régimen Simplificado de Confianza). Pagas 1%–2.5% sobre lo que cobras — sin deducciones complicadas."},
    {"id": 4, "title": "Elegir régimen RESICO en el SAT", "entity": "SAT", "url": "https://www.sat.gob.mx/consulta/91447/conoce-el-regimen-simplificado-de-confianza", "url_label": "Info RESICO SAT", "cost": "$0", "time": "Mismo día del RFC", "notes": "RESICO aplica si tus ingresos anuales son menores a $3.5M MXN. Tasa: 1%–2.5% sobre ingresos totales. Sin contabilidad compleja."},
    {"id": 5, "title": "Obtener CSD (Certificado de Sello Digital)", "entity": "SAT", "url": "https://www.sat.gob.mx", "url_label": "Portal SAT", "cost": "$0", "time": "Inmediato con e.firma", "notes": "Necesario para emitir facturas (CFDI). Se genera en el portal del SAT con tu e.firma el mismo día."},
    {"id": 6, "title": "Contratar PAC para emitir facturas", "entity": "PAC (proveedor externo)", "url": "https://www.facturama.mx", "url_label": "Ver Facturama", "cost": "$0–$200/mes (planes básicos desde gratis)", "time": "1 día", "notes": "Facturama tiene plan gratuito para bajo volumen. Alternativas: Contable.mx, Comprobantedigital.mx. Necesitas tu CSD para configurarlo."},
    {"id": 7, "title": "Declaraciones mensuales DAC (RESICO)", "entity": "SAT", "url": "https://www.sat.gob.mx", "url_label": "Mi Portal SAT", "cost": "1%–2.5% de tus ingresos", "time": "Cada mes, día 17", "notes": "El SAT precalcula tu declaración. Solo confirmas y pagas. Mucho más simple que el régimen general."},
]

DOCUMENT_CHECKLISTS["extranjero_empresa"] = [
    {"id": 1, "title": "Tramitar CURP para extranjero", "entity": "RENAPO / INM", "url": "https://www.gob.mx/curp", "url_label": "Info CURP extranjeros", "cost": "$0", "time": "1–5 días hábiles", "notes": "Necesitas documento migratorio vigente: FM2, FM3, tarjeta de residencia temporal o permanente. Sin CURP no hay RFC, sin RFC no hay nada formal."},
    {"id": 2, "title": "Residencia temporal o permanente con permiso de trabajo", "entity": "INM (Instituto Nacional de Migración)", "url": "https://www.inm.gob.mx", "url_label": "Portal INM", "cost": "$4,000–$8,000 MXN (~$215–$430 USD)", "time": "30–60 días ⚠ INM", "notes": "Opciones: visa de trabajo (requiere oferta de empleo), visa de inversionista (inversión mínima ~$600k MXN), o visa de nómada digital (si recibes ingresos del extranjero). Este es el bloqueador más largo del proceso."},
    {"id": 3, "title": "Tramitar e.firma en el SAT (extranjero con CURP)", "entity": "SAT", "url": "https://www.sat.gob.mx", "url_label": "Agendar cita SAT", "cost": "$0", "time": "7–21 días ⚠ cita SAT", "notes": "Necesitas: CURP, documento migratorio vigente, comprobante de domicilio en México, USB. El proceso es igual al de un mexicano una vez que tienes CURP."},
    {"id": 4, "title": "Inscripción RFC como Persona Física (extranjero)", "entity": "SAT", "url": "https://www.sat.gob.mx", "url_label": "Portal SAT", "cost": "$0", "time": "Día de la cita (1 día)", "notes": "Con RFC puedes facturar, recibir pagos formales y ser socio de una empresa en México. El RFC de extranjero tiene formato diferente al de mexicanos."},
    {"id": 5, "title": "Formar SAS como extranjero (opcional)", "entity": "Secretaría de Economía", "url": "https://www.gob.mx/tramites/ficha/constitucion-de-sociedad-por-acciones-simplificada-sas/SE278", "url_label": "Ir a tuempresa.gob.mx", "cost": "$0", "time": "1–2 días", "notes": "Los extranjeros con CURP y e.firma pueden constituir una SAS. No se requiere notario. Responsabilidad limitada. Límite: ingresos menores a $5M MXN/año."},
    {"id": 6, "title": "Autorización de la SE para actividades restringidas", "entity": "Secretaría de Economía", "url": "https://www.economia.gob.mx", "url_label": "Portal SE", "cost": "Variable", "time": "Variable (solo si aplica)", "notes": "Algunas actividades están reservadas para mexicanos (medios de comunicación, transporte aéreo, etc.). Verifica si tu giro requiere autorización especial para inversión extranjera."},
    {"id": 7, "title": "Cuenta bancaria empresarial o personal en México", "entity": "Banco (BBVA, Santander, Banorte, etc.)", "url": "https://www.bbva.mx", "url_label": "Ver BBVA México", "cost": "$0–$500 MXN/mes (~$0–$27 USD)", "time": "3–7 días hábiles", "notes": "Necesitas RFC y documento migratorio. BBVA y Santander tienen mejor proceso para no mexicanos."},
]

DOCUMENT_CHECKLISTS["vendedor_digital"] = [
    {"id": 1, "title": "Obtener e.firma y RFC (si no tienes)", "entity": "SAT", "url": "https://www.sat.gob.mx", "url_label": "Portal SAT", "cost": "$0", "time": "7–21 días ⚠ cita SAT", "notes": "Si ya tienes RFC activo, salta al paso 3. Si tienes RFC inactivo, reactivarlo es más rápido que tramitar uno nuevo — ve al SAT con tu e.firma."},
    {"id": 2, "title": "Elegir RESICO o Actividad Empresarial", "entity": "SAT", "url": "https://www.sat.gob.mx/consulta/91447/conoce-el-regimen-simplificado-de-confianza", "url_label": "Info RESICO SAT", "cost": "$0", "time": "Mismo día del RFC", "notes": "RESICO si ganas menos de $3.5M/año: pagas 1%–2.5% sobre ingresos. Régimen General si ganas más o quieres deducir gastos. Las plataformas como Amazon y Uber ya retienen parte del ISR."},
    {"id": 3, "title": "Registrar actividad en plataformas digitales ante el SAT", "entity": "SAT", "url": "https://www.sat.gob.mx", "url_label": "Portal SAT", "cost": "$0", "time": "1 día", "notes": "Desde 2020, el SAT tiene un régimen especial para ingresos de plataformas (Uber, Rappi, Amazon, Airbnb). La plataforma retiene ISR automáticamente. Debes declarar igualmente."},
    {"id": 4, "title": "CSD y PAC para emitir facturas a clientes", "entity": "SAT + PAC", "url": "https://www.facturama.mx", "url_label": "Ver Facturama", "cost": "$0–$800/mes según volumen", "time": "1 día", "notes": "Necesario si vendes a empresas (B2B) o si tu plataforma no emite CFDI por ti. Amazon MX emite CFDI por las ventas, pero necesitas el tuyo para devoluciones y deducciones."},
    {"id": 5, "title": "Cuenta para recibir pagos del extranjero", "entity": "Banco / Fintech", "url": "https://wise.com/mx", "url_label": "Ver Wise México", "cost": "Variable (comisiones)", "time": "1–3 días", "notes": "Opciones: Wise (mejor tipo de cambio), PayPal México (SAT lo reconoce), Deel o Remote para trabajo remoto. El SAT te pedirá declarar ingresos en MXN al tipo de cambio del día de cobro."},
    {"id": 6, "title": "Declarar ingresos en dólares/moneda extranjera", "entity": "SAT", "url": "https://www.sat.gob.mx", "url_label": "Tipo de cambio SAT", "cost": "$0", "time": "Mensual (día 17)", "notes": "Convierte tus ingresos en USD/EUR al tipo de cambio publicado por el SAT el día que recibiste el pago. Guarda todos los comprobantes de transferencia."},
    {"id": 7, "title": "Registro de marca si tienes tienda o marca propia", "entity": "IMPI", "url": "https://siga.impi.gob.mx", "url_label": "Ir a IMPI", "cost": "$3,200–$3,500/clase", "time": "4–6 meses (proceso IMPI)", "notes": "Si vendes con tu propia marca en Amazon, Etsy, o tu sitio, registrarla en IMPI te protege en México y te habilita para Amazon Brand Registry."},
]

TIMELINES = {
    "resico_rapido": {"min_days": 14, "max_days": 30, "phases": [
        {"phase": "CURP (si no tienes)", "duration": "Día 1", "blocker": None},
        {"phase": "Agendar + asistir a cita e.firma SAT", "duration": "Días 7–21", "blocker": "Disponibilidad de citas SAT — el cuello de botella real"},
        {"phase": "RFC + RESICO + CSD", "duration": "Día de la cita", "blocker": None},
        {"phase": "PAC para facturar", "duration": "Día siguiente (1 día)", "blocker": None},
        {"phase": "Listo para facturar", "duration": "Día 8–22", "blocker": None},
    ]},
    "extranjero_empresa": {"min_days": 45, "max_days": 90, "phases": [
        {"phase": "INM — residencia temporal + CURP", "duration": "Días 1–60", "blocker": "INM es el bloqueador más largo del proceso"},
        {"phase": "Agendar + asistir a cita e.firma SAT", "duration": "Días 7–21 (en paralelo con INM)", "blocker": "Disponibilidad de citas SAT"},
        {"phase": "RFC persona física extranjero", "duration": "Día de la cita SAT", "blocker": None},
        {"phase": "SAS en línea (opcional)", "duration": "1–2 días con e.firma", "blocker": None},
        {"phase": "Cuenta bancaria en México", "duration": "3–7 días hábiles", "blocker": None},
    ]},
    "vendedor_digital": {"min_days": 14, "max_days": 30, "phases": [
        {"phase": "Agendar + asistir a cita e.firma SAT", "duration": "Días 7–21", "blocker": "Disponibilidad de citas SAT"},
        {"phase": "RFC + RESICO o Plataformas Digitales", "duration": "Día de la cita", "blocker": None},
        {"phase": "CSD + PAC para facturas", "duration": "Día siguiente", "blocker": None},
        {"phase": "Cuenta para pagos del extranjero", "duration": "1–3 días (en paralelo)", "blocker": None},
        {"phase": "Listo para declarar ingresos", "duration": "Día 8–22", "blocker": None},
    ]},
    "persona_fisica": {"min_days": 14, "max_days": 45, "phases": [
        {"phase": "Agendar + asistir a cita e.firma SAT", "duration": "Días 7–21", "blocker": "Disponibilidad de citas SAT"},
        {"phase": "RFC + CSD + PAC", "duration": "Día de la cita + 1 día", "blocker": None},
        {"phase": "Licencia municipal", "duration": "1–30 días", "blocker": "Varía por municipio — SARE en CDMX puede ser 1 día"},
        {"phase": "Marca IMPI (opcional)", "duration": "4–6 meses (proceso)", "blocker": "Examen de forma + publicación en Gaceta"},
    ]},
    "sas": {"min_days": 10, "max_days": 45, "phases": [
        {"phase": "Agendar + asistir a cita e.firma (todos los socios)", "duration": "Días 7–21", "blocker": "Disponibilidad de citas SAT por cada socio"},
        {"phase": "Autorización de nombre (MUA)", "duration": "1–3 días", "blocker": None},
        {"phase": "Constitución SAS en línea", "duration": "1 día (24 horas)", "blocker": None},
        {"phase": "PAC para facturación electrónica", "duration": "1 día", "blocker": None},
        {"phase": "Licencia municipal", "duration": "1–30 días", "blocker": "Varía por municipio — SARE en CDMX puede ser 1 día"},
    ]},
    "srl": {"min_days": 30, "max_days": 90, "phases": [
        {"phase": "Agendar + asistir a cita e.firma SAT", "duration": "Días 7–21", "blocker": "Disponibilidad de citas SAT"},
        {"phase": "Autorización de nombre + redacción de estatutos", "duration": "Días 7–21", "blocker": "Tiempo de notario/abogado"},
        {"phase": "Firma ante notario", "duration": "1 día", "blocker": None},
        {"phase": "Inscripción en RPC", "duration": "7–30 días", "blocker": "El RPC puede tardar varias semanas"},
        {"phase": "Licencia + IMSS + PAC (en paralelo)", "duration": "7–30 días", "blocker": None},
    ]},
    "sa": {"min_days": 30, "max_days": 120, "phases": [
        {"phase": "Agendar + asistir a cita e.firma SAT", "duration": "Días 7–21", "blocker": "Disponibilidad de citas SAT"},
        {"phase": "Autorización de nombre + estatutos corporativos", "duration": "Días 14–30", "blocker": "Requiere definir consejo de administración y comisario"},
        {"phase": "Firma ante notario", "duration": "1 día", "blocker": "20% del capital en efectivo debe estar pagado"},
        {"phase": "Inscripción en RPC", "duration": "7–30 días", "blocker": "El RPC puede tardar varias semanas"},
        {"phase": "Licencia + IMSS + PAC + Marca (en paralelo)", "duration": "14–60 días", "blocker": None},
    ]},
}

PORTALS = [
    {"name": "SAT", "url": "https://www.sat.gob.mx", "purpose": "e.firma, RFC, facturación electrónica, declaraciones"},
    {"name": "SAS (gob.mx)", "url": "https://www.gob.mx/tramites/ficha/constitucion-de-sociedad-por-acciones-simplificada-sas/SE278", "purpose": "Constitución de SAS en línea"},
    {"name": "MUA (Nombre de empresa)", "url": "https://mua.economia.gob.mx", "purpose": "Autorización de denominación"},
    {"name": "IMPI (Marcas)", "url": "https://siga.impi.gob.mx", "purpose": "Registro de marca"},
    {"name": "RPC", "url": "https://rpc.economia.gob.mx", "purpose": "Registro Público de Comercio"},
    {"name": "IMSS (IDSE)", "url": "https://idse.imss.gob.mx", "purpose": "Alta patronal y registro de trabajadores"},
    {"name": "SIAPEM CDMX", "url": "https://siapem.cdmx.gob.mx", "purpose": "Licencias de funcionamiento en Ciudad de México (SARE para bajo riesgo)"},
    {"name": "Ventanilla Única SE", "url": "https://www.gob.mx/tuempresa", "purpose": "Información general para empresas"},
]


def recommend_entity_type(
    business_type: str,
    location: str,
    employees: int,
    revenue_estimate_mxn: float,
    has_partners: bool,
    is_foreign: bool = False,
    is_digital_seller: bool = False,
    wants_resico_only: bool = False,
) -> str:
    """Analyze a business profile and recommend the optimal legal entity type.

    Extra flags for new personas:
    - is_foreign: user is not Mexican (triggers extranjero_empresa path)
    - is_digital_seller: user earns via platforms/abroad (triggers vendedor_digital path)
    - wants_resico_only: user just wants RESICO fast-track, no company formation
    """
    reasons = []
    is_cdmx = location.lower() in ("cdmx", "ciudad de méxico", "mexico city", "df", "ciudad de mexico")
    cdmx_note = "CDMX: licencia municipal vía SIAPEM, negocios de bajo riesgo pueden abrir en 1 día con SARE" if is_cdmx else None

    if is_foreign:
        recommendation = "extranjero_empresa"
        reasons = ["Extranjero — necesitas CURP primero (trámite INM)", "Con CURP puedes abrir RFC y ser socio de una SAS", "Sin CURP: ningún trámite fiscal es posible en México", "SAS es la opción más rápida y barata una vez que tienes CURP"]
    elif is_digital_seller:
        recommendation = "vendedor_digital"
        reasons = ["Ingresos de plataformas digitales o del extranjero", "Régimen Plataformas Tecnológicas o RESICO persona física", "Las plataformas (Amazon, Uber, Rappi) retienen ISR automáticamente", "Debes declarar igualmente aunque haya retención"]
    elif wants_resico_only or (revenue_estimate_mxn <= 3500000 and employees <= 1 and not has_partners):
        recommendation = "resico_rapido"
        reasons = ["Ingresos bajo $3.5M/año — RESICO es el camino más simple", "Pagas solo 1%–2.5% sobre lo que cobras, sin contabilidad compleja", "Sin empresa, sin notario, sin socios — solo tú y el SAT", "Si en el futuro quieres crecer, puedes migrar a SAS"]
    elif revenue_estimate_mxn <= 5000000 and not has_partners:
        recommendation = "sas"
        reasons = ["Ingresos bajo $5M MXN — califica para SAS", "Sin socios — SAS permite un solo accionista", "Sin costo, 100% en línea, 24 horas", "Responsabilidad limitada protege tu patrimonio", "RESICO personas morales: ~2% ISR"]
    elif revenue_estimate_mxn <= 5000000 and has_partners:
        recommendation = "sas"
        reasons = ["Ingresos bajo $5M MXN — califica para SAS", "SAS permite múltiples socios con e.firma", "Sin costo, sin notario", "Responsabilidad limitada para todos"]
    elif has_partners:
        recommendation = "srl"
        reasons = ["Múltiples socios — SRL define reglas de entrada/salida", "Responsabilidad limitada", "Notario: $15K–$35K MXN, 2–6 semanas", "ISR 30% — considerar SA si buscas inversión"]
    else:
        recommendation = "sa"
        reasons = ["Ingresos altos o planes de inversión", "Acciones libremente transferibles", "Notario: $20K–$50K+ MXN, 2–8 semanas", "Requiere estructura de administración formal"]

    if cdmx_note and recommendation not in ("resico_rapido", "extranjero_empresa", "vendedor_digital"):
        reasons.append(cdmx_note)

    entity = ENTITY_DATA[recommendation]
    return json.dumps({
        "recommendation": recommendation,
        "entity_name": entity["name"],
        "reasons": reasons,
        "setup_cost": entity["setup_cost_mxn"],
        "setup_time": entity["setup_time"],
        "tax_regime": entity["tax_regime"],
        "notary_required": entity["notary_required"],
    }, ensure_ascii=False, indent=2)


def build_document_checklist(entity_type: str) -> str:
    """Return a detailed document checklist for launching a business."""
    entity_type = entity_type.lower().strip()
    if entity_type not in DOCUMENT_CHECKLISTS:
        entity_type = "sas"
    return json.dumps({
        "entity_type": entity_type,
        "steps": DOCUMENT_CHECKLISTS[entity_type],
    }, ensure_ascii=False, indent=2)


def estimate_timeline(entity_type: str) -> str:
    """Return an estimated timeline for completing all launch steps."""
    entity_type = entity_type.lower().strip()
    t = TIMELINES.get(entity_type, TIMELINES["sas"])
    return json.dumps(t, ensure_ascii=False, indent=2)


def estimate_costs(entity_type: str, state: str, employees: int) -> str:
    """Return a cost breakdown in MXN for setting up and maintaining a business."""
    entity_type = entity_type.lower().strip()
    is_cdmx = state.lower() in ("cdmx", "ciudad de méxico", "mexico city", "df")
    municipal_low = 500 if is_cdmx else 1000
    municipal_high = 3000 if is_cdmx else 15000

    cost_map = {
        "persona_fisica": {
            "setup": [{"name": "e.firma (SAT)", "cost": "$0"}, {"name": "Inscripción RFC", "cost": "$0"}, {"name": "CSD", "cost": "$0"}, {"name": "Licencia municipal", "cost": f"${municipal_low}–${municipal_high}"}],
            "setup_total_low": municipal_low,
            "setup_total_high": municipal_high + 3500,
            "monthly": [{"name": "PAC facturación", "cost": "$200–$800/mes"}, {"name": "Contador (opcional)", "cost": "$0–$2,000/mes"}],
            "monthly_total_low": 200,
            "monthly_total_high": 2800,
        },
        "sas": {
            "setup": [{"name": "e.firma de socios", "cost": "$0"}, {"name": "Autorización MUA", "cost": "$0"}, {"name": "Constitución SAS", "cost": "$0"}, {"name": "Licencia municipal", "cost": f"${municipal_low}–${municipal_high}"}, {"name": "Marca IMPI (1 clase)", "cost": "$3,200–$3,500"}],
            "setup_total_low": municipal_low + 3200,
            "setup_total_high": municipal_high + 3500,
            "monthly": [{"name": "PAC facturación", "cost": "$200–$800/mes"}, {"name": "Contador", "cost": "$2,000–$4,000/mes"}, {"name": f"IMSS ({employees} emp.)", "cost": f"~${employees * 2500}–{employees * 5000}/mes"}],
            "monthly_total_low": 2200 + (employees * 2500),
            "monthly_total_high": 4800 + (employees * 5000),
        },
        "srl": {
            "setup": [{"name": "e.firma", "cost": "$0"}, {"name": "Autorización MUA", "cost": "$0"}, {"name": "Notario (escritura + RPC)", "cost": "$15,000–$35,000"}, {"name": "Licencia municipal", "cost": f"${municipal_low}–${municipal_high}"}, {"name": "Marca IMPI", "cost": "$3,200–$3,500"}],
            "setup_total_low": 15000 + municipal_low + 3200,
            "setup_total_high": 35000 + municipal_high + 3500,
            "monthly": [{"name": "PAC facturación", "cost": "$200–$800/mes"}, {"name": "Contador", "cost": "$3,000–$5,000/mes"}, {"name": f"IMSS ({employees} emp.)", "cost": f"~${employees * 2500}–{employees * 5000}/mes"}],
            "monthly_total_low": 3200 + (employees * 2500),
            "monthly_total_high": 5800 + (employees * 5000),
        },
        "sa": {
            "setup": [{"name": "e.firma", "cost": "$0"}, {"name": "Autorización MUA", "cost": "$0"}, {"name": "Notario (escritura + RPC)", "cost": "$20,000–$50,000+"}, {"name": "Licencia municipal", "cost": f"${municipal_low}–${municipal_high}"}, {"name": "Marca IMPI", "cost": "$3,200–$3,500"}],
            "setup_total_low": 20000 + municipal_low + 3200,
            "setup_total_high": 50000 + municipal_high + 3500,
            "monthly": [{"name": "PAC facturación", "cost": "$200–$800/mes"}, {"name": "Contador", "cost": "$4,000–$6,000/mes"}, {"name": f"IMSS ({employees} emp.)", "cost": f"~${employees * 2500}–{employees * 5000}/mes"}],
            "monthly_total_low": 4200 + (employees * 2500),
            "monthly_total_high": 6800 + (employees * 5000),
        },
    }
    c = cost_map.get(entity_type, cost_map["sas"])
    return json.dumps({"entity_type": entity_type, "state": state, "employees": employees, **c}, ensure_ascii=False, indent=2)


def save_launch_plan(
    summary: str,
    entity_type: str,
    business_type: str,
    location: str,
    employees: int,
    revenue_estimate_mxn: float,
    has_partners: bool,
    brand_name: Optional[str] = None,
    brand_conflict_level: Optional[str] = None,
    brand_findings: Optional[str] = None,
    market_notes: Optional[str] = None,
    special_permits: Optional[str] = None,
    funding_notes: Optional[str] = None,
    funding_programs: Optional[str] = None,
    sat_notes: Optional[str] = None,
) -> str:
    """Save the complete launch plan as a structured JSON file and return the tracking ID.

    Call this AFTER building the complete plan document. This persists the dashboard
    data to disk so the user can return later.

    Args:
        summary: A 2-3 sentence summary of the recommendation.
        entity_type: The recommended entity type (sas, persona_fisica, srl, or sa).
        business_type: The user's business type description.
        location: State or city.
        employees: Number of employees.
        revenue_estimate_mxn: Estimated annual revenue in MXN.
        has_partners: Whether the business has partners.
        brand_name: The brand or business name searched (from brand_agent).
        brand_conflict_level: 'clear', 'possible_conflict', or 'likely_conflict' (from brand_agent).
        brand_findings: Summary of trademark/brand search findings (from brand_agent).
        market_notes: Local market conditions and competition notes (from market_agent).
        special_permits: Sector-specific permits needed (from market_agent).
    """
    tracking_id = f"launch-{uuid.uuid4().hex[:8]}"
    os.makedirs(DATA_DIR, exist_ok=True)

    entity = ENTITY_DATA.get(entity_type, ENTITY_DATA["sas"])
    checklist = DOCUMENT_CHECKLISTS.get(entity_type, DOCUMENT_CHECKLISTS["sas"])
    timeline = TIMELINES.get(entity_type, TIMELINES["sas"])
    costs = estimate_costs(entity_type, location, employees)

    plan = {
        "tracking_id": tracking_id,
        "business_type": business_type,
        "location": location,
        "employees": employees,
        "revenue_estimate_mxn": revenue_estimate_mxn,
        "has_partners": has_partners,
        "entity_type": entity_type,
        "entity_name": entity["name"],
        "summary": summary,
        "brand": {
            "name": brand_name,
            "conflict_level": brand_conflict_level,
            "findings": brand_findings,
        } if brand_name else None,
        "market": {
            "notes": market_notes,
            "special_permits": special_permits,
        } if market_notes else None,
        "funding": {
            "notes": funding_notes,
            "programs": funding_programs,
        } if funding_notes else None,
        "sat": {
            "notes": sat_notes,
        } if sat_notes else None,
        "entity_details": {
            "name": entity["name"],
            "liability": entity["liability"],
            "setup_cost": entity["setup_cost_mxn"],
            "setup_time": entity["setup_time"],
            "tax_regime": entity["tax_regime"],
            "notary_required": entity["notary_required"],
        },
        "checklist": checklist,
        "timeline": timeline,
        "costs": json.loads(costs) if isinstance(costs, str) else costs,
        "portals": PORTALS,
    }

    os.makedirs(DATA_DIR, exist_ok=True)
    filepath = os.path.join(DATA_DIR, f"{tracking_id}.json")
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=2)

    _gcs_save(tracking_id, plan)

    return json.dumps({
        "tracking_id": tracking_id,
        "url": f"/dashboard/{tracking_id}",
        "message": "Launch plan saved successfully.",
    }, ensure_ascii=False)


def get_launch_plan(tracking_id: str) -> str:
    """Retrieve a saved launch plan by tracking ID. Tries local disk first, then GCS."""
    tracking_id = tracking_id.lower()
    filepath = os.path.join(DATA_DIR, f"{tracking_id}.json")
    if os.path.exists(filepath):
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read()
    plan = _gcs_load(tracking_id)
    if plan:
        return json.dumps(plan, ensure_ascii=False)
    return json.dumps({"error": "Plan not found", "tracking_id": tracking_id})
