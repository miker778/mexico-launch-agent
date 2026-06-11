import json
import logging
import os
import re
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse, FileResponse
from google.adk import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types as genai_types
from pydantic import BaseModel

from agents.orchestrator import root_agent
from agents.tools import get_launch_plan, DATA_DIR

load_dotenv()

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

session_service = InMemorySessionService()
conversations: dict[str, list[dict]] = {}
dashboard_context: dict[str, str] = {}

PROGRESS_MAP = {
    "intel_phase": "Lanzando 5 agentes en paralelo...",
    "researcher": "Analizando estructura legal y checklist...",
    "trademark_searcher": "Buscando tu marca en IMPI...",
    "domain_checker": "Verificando disponibilidad de dominio...",
    "brand_agent": "Revisando marca y dominio...",
    "market_agent": "Investigando mercado y requisitos municipales...",
    "funding_agent": "Buscando programas de financiamiento...",
    "sat_agent": "Verificando requisitos actuales del SAT...",
    "validator": "Validando todos los hallazgos...",
    "doc_builder": "Construyendo tu plan de lanzamiento...",
    "launch_pipeline": "Preparando tu dashboard...",
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("Mexico Launch Agent starting on port %s", os.getenv("PORT", 8080))
    yield
    log.info("Mexico Launch Agent shutting down")


app = FastAPI(title="Mexico Business Launch Agent", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "mexico-launch"}


class ChatRequest(BaseModel):
    message: str
    user_id: str = "demo"
    session_id: str = ""
    lang: str = "es"


@app.post("/api/chat_stream")
async def chat_stream(req: ChatRequest):
    sid = req.session_id or f"user-{req.user_id}"
    user_id = req.user_id or "demo"

    if sid not in conversations:
        conversations[sid] = []

    conversations[sid].append({"role": "user", "content": req.message})

    lang_directive = (
        "[SYSTEM: Respond ONLY in English for this entire conversation. "
        "Do not switch to Spanish even if the user writes in Spanish.]\n\n"
        if req.lang == "en"
        else
        "[SISTEMA: Responde ÚNICAMENTE en español en toda esta conversación. "
        "No cambies al inglés aunque el usuario escriba en inglés.]\n\n"
    )
    agent_message = lang_directive + req.message

    session = session_service.get_session_sync(app_name="mexico_launch", user_id=user_id, session_id=sid)
    if not session:
        session_service.create_session_sync(app_name="mexico_launch", user_id=user_id, session_id=sid)

    runner = Runner(
        app_name="mexico_launch",
        agent=root_agent,
        session_service=session_service,
    )

    async def event_generator():
        final_text = ""
        transferred = False
        seen_authors: set[str] = set()
        tracking_id: str = ""

        try:
            async for event in runner.run_async(
                user_id=user_id,
                session_id=sid,
                new_message=genai_types.Content(
                    role="user",
                    parts=[genai_types.Part(text=agent_message)],
                ),
            ):
                author = event.author or "unknown"

                if author in PROGRESS_MAP and author not in seen_authors:
                    seen_authors.add(author)
                    yield json.dumps({"type": "progress", "agent": author, "text": PROGRESS_MAP[author]}) + "\n"
                    transferred = True

                if event.content and event.content.parts:
                    for part in event.content.parts:
                        # Check function_response parts for tracking_id
                        if not tracking_id and hasattr(part, 'function_response') and part.function_response:
                            try:
                                resp = part.function_response.response
                                raw = resp if isinstance(resp, str) else json.dumps(resp)
                                m = re.search(r'launch-[a-f0-9]{8}', raw)
                                if m:
                                    tracking_id = m.group(0)
                            except Exception:
                                pass

                        if part.text and not part.thought:
                            text = part.text

                            # Scan all text from any agent for the tracking_id pattern
                            if not tracking_id:
                                m = re.search(r'launch-[a-f0-9]{8}', text)
                                if m:
                                    tracking_id = m.group(0)

                            if author == "mexico_launch_agent":
                                final_text += text
                                yield json.dumps({"type": "text", "content": text}) + "\n"
                            elif author == "doc_builder":
                                final_text += text

            response_text = final_text.strip()
            if response_text:
                conversations[sid].append({"role": "assistant", "content": response_text})
                if tracking_id:
                    dashboard_context[sid] = tracking_id
                    yield json.dumps({"type": "dashboard", "tracking_id": tracking_id}) + "\n"
                elif transferred:
                    yield json.dumps({"type": "result", "text": response_text}) + "\n"
                else:
                    yield json.dumps({"type": "done"}) + "\n"

        except Exception as e:
            log.error("Agent run error: %s", e)
            yield json.dumps({"type": "error", "text": "Lo siento, ocurrió un error. Intenta de nuevo."}) + "\n"

    return StreamingResponse(event_generator(), media_type="application/x-ndjson")


@app.get("/api/launch/dashboard/{tracking_id}")
async def get_dashboard(tracking_id: str):
    plan_json = get_launch_plan(tracking_id.lower())
    plan = json.loads(plan_json)
    if "error" in plan:
        raise HTTPException(status_code=404, detail=plan["error"])
    return JSONResponse(content=plan)


@app.post("/api/launch/dashboard/{tracking_id}/chat")
async def dashboard_chat(tracking_id: str, req: ChatRequest):
    plan_json = get_launch_plan(tracking_id)
    plan = json.loads(plan_json)
    if "error" in plan:
        raise HTTPException(status_code=404, detail=plan["error"])

    user_id = req.user_id or "demo"
    sid = f"dashboard-{tracking_id}"
    is_cdmx = "cdmx" in plan.get("location", "").lower()

    context_msg = (
        f"[Contexto: El usuario tiene un plan de lanzamiento activo para un negocio de tipo "
        f"'{plan.get('business_type', 'desconocido')}' en {plan.get('location', 'México')}. "
        f"Entidad recomendada: {plan.get('entity_name', 'SAS')}. "
        f"Empleados: {plan.get('employees', 0)}. "
        f"El usuario está viendo su dashboard y puede tener preguntas específicas sobre algún paso. "
        f"Responde directamente a su pregunta, ofreciendo ayuda concreta sobre el trámite que menciona.] "
        f"\n\nUsuario: {req.message}"
    )

    if sid not in conversations:
        conversations[sid] = []

    conversations[sid].append({"role": "user", "content": context_msg})

    session = session_service.get_session_sync(app_name="mexico_launch", user_id=user_id, session_id=sid)
    if not session:
        session_service.create_session_sync(app_name="mexico_launch", user_id=user_id, session_id=sid)

    runner = Runner(
        app_name="mexico_launch",
        agent=root_agent,
        session_service=session_service,
    )

    async def event_generator():
        final_text = ""
        try:
            async for event in runner.run_async(
                user_id=user_id,
                session_id=sid,
                new_message=genai_types.Content(
                    role="user",
                    parts=[genai_types.Part(text=context_msg)],
                ),
            ):
                author = event.author or "unknown"
                if event.content and event.content.parts:
                    for part in event.content.parts:
                        if part.text and not part.thought:
                            if author == "mexico_launch_agent":
                                final_text += part.text
                                yield json.dumps({"type": "text", "content": part.text}) + "\n"

            if final_text.strip():
                conversations[sid].append({"role": "assistant", "content": final_text.strip()})
                yield json.dumps({"type": "done"}) + "\n"

        except Exception as e:
            log.error("Dashboard chat error: %s", e)
            yield json.dumps({"type": "error", "text": "Lo siento, ocurrió un error."}) + "\n"

    return StreamingResponse(event_generator(), media_type="application/x-ndjson")


FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "frontend")


@app.get("/chat")
async def serve_chat():
    return FileResponse(os.path.join(FRONTEND_DIR, "chat.html"))


@app.get("/dashboard/{tracking_id}")
async def serve_dashboard(tracking_id: str):
    return FileResponse(os.path.join(FRONTEND_DIR, "dashboard.html"))


@app.get("/")
async def serve_index():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")
