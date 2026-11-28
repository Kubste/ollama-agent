from fastapi import FastAPI
from pydantic import BaseModel
from agent import SYSTEM, run_agent

app = FastAPI()
sessions: dict[str, list[dict]] = {}

class AgentRequest(BaseModel):
    session_id: str
    message: str

@app.post("/agent")
def agent_endpoint(req: AgentRequest):
    if req.session_id not in sessions: sessions[req.session_id] = [{"role": "system", "content": SYSTEM}]
    history = sessions[req.session_id]
    history.append({"role": "user", "content": req.message})

    answer, tools_logs = run_agent(history)
    return {"answer": answer, "tools_logs": tools_logs}

@app.post("/clear/{session_id}")
def clear_endpoint(session_id: str):
    sessions[session_id] = [{"role": "system", "content": SYSTEM}]
    return {"status": "cleared"}