from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from agent import MODEL, SYSTEM, run_agent
from utils import PLOTS_DIR

app = FastAPI()
sessions: dict[str, list[dict]] = {}

class AgentRequest(BaseModel):
    session_id: str
    message: str

class PlotsResponse(BaseModel):
    plots: list[str]

class ServerInfoResponse(BaseModel):
    model: str

@app.get("/info", response_model=ServerInfoResponse)
def info_endpoint():
    return {"model": MODEL}

@app.post("/agent")
def agent_endpoint(req: AgentRequest):
    if req.session_id not in sessions: sessions[req.session_id] = [{"role": "system", "content": SYSTEM}]
    history = sessions[req.session_id]
    history.append({"role": "user", "content": req.message})

    answer, tools_logs = run_agent(history)
    return {"answer": answer, "tools_logs": tools_logs}

@app.get("/plots", response_model=PlotsResponse)
def list_plots_endpoint():
    if not PLOTS_DIR.exists(): return {"plots": []}

    plots = sorted(PLOTS_DIR.glob("*.png"), key=lambda path: path.stat().st_mtime, reverse=True)
    return {"plots": [path.name for path in plots if path.is_file()]}

@app.get("/plots/{filename}")
def get_plot_endpoint(filename: str):
    if Path(filename).name != filename or not filename.endswith(".png"):
        raise HTTPException(status_code=404, detail="Plot not found")

    plot_path = PLOTS_DIR / filename
    if not plot_path.is_file():
        raise HTTPException(status_code=404, detail="Plot not found")

    return FileResponse(plot_path, media_type="image/png")

@app.post("/clear/{session_id}")
def clear_endpoint(session_id: str):
    sessions[session_id] = [{"role": "system", "content": SYSTEM}]
    return {"status": "cleared"}