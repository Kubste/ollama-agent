import json
import time
from datetime import datetime, timezone
from ollama import chat
from tools import AVAILABLE_TOOLS
from utils import LOGS_DIR
from .vars import ENABLE_REVIEWER, MAX_STEPS, MODEL, REVIEWER_MODEL, REVIEWER_SYSTEM, TEMPERATURE


def _log_telemetry(record: dict) -> None:
    log_file = LOGS_DIR / "agent.json"
    with log_file.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def _review_response(question: str, tool_logs: list[dict], draft_answer: str, reviewer_model: str) -> str:
    tools_dump = "\n".join(f"- {t['name']}({t['args']}) => {t['result']}" for t in tool_logs)

    prompt = (
        f"User question: {question}\n\n"
        f"Raw Python tool outputs:\n{tools_dump}\n\n"
        f"Analyst draft answer:\n{draft_answer}"
    )

    resp = chat(
        model=reviewer_model,
        messages=[
            {"role": "system", "content": REVIEWER_SYSTEM},
            {"role": "user", "content": prompt},
        ],
        options={"temperature": 0.0},
        think=False,
    )
    return (resp.message.content or draft_answer).strip()


def run_agent(
    messages: list[dict],
    model_name: str | None = None,
    use_reviewer: bool | None = None,
    ) -> tuple[str, list[dict]]:

    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    
    active_model = model_name or MODEL
    reviewer_on = ENABLE_REVIEWER if use_reviewer is None else use_reviewer
    t_start = time.perf_counter()
    tool_logs: list[dict] = []

    last_user_q = next((mess["content"] for mess in reversed(messages) if mess.get("role") == "user"), "")

    for step in range(1, MAX_STEPS + 1):
        response = chat(
            model=active_model,
            messages=messages,
            tools=list(AVAILABLE_TOOLS.values()),
            options={"temperature": TEMPERATURE},
            think=False,
        )
        
        messages.append(response.message)
        calls = response.message.tool_calls or []

        if not calls:
            content = (response.message.content or "").strip()
            if not content:
                messages.append({
                    "role": "user",
                    "content": "Continue and call the required tool or provide the final answer.",
                })
                continue

            if reviewer_on and tool_logs:
                content = _review_response(last_user_q, tool_logs, content, REVIEWER_MODEL)

            latency = round(time.perf_counter() - t_start, 3)
            _log_telemetry({
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "model": active_model,
                "reviewer_enabled": reviewer_on,
                "question": last_user_q,
                "steps": step,
                "tool_calls_count": len(tool_logs),
                "tools_used": [t["name"] for t in tool_logs],
                "latency_sec": latency,
                "status": "ok",
            })
            return content, tool_logs

        for call in calls:
            name = call.function.name
            args = dict(call.function.arguments or {})

            if name not in AVAILABLE_TOOLS:
                result = json.dumps({"error": "Tool not allowed"})
            else:
                try:
                    result = AVAILABLE_TOOLS[name](**args)
                except (TypeError, ValueError, KeyError) as e:
                    result = json.dumps({"error": str(e)})

            tool_logs.append({"name": name, "args": args, "result": result})
            messages.append({"role": "tool", "tool_name": name, "content": result})

    latency = round(time.perf_counter() - t_start, 3)

    _log_telemetry({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "model": active_model,
        "reviewer_enabled": reviewer_on,
        "question": last_user_q,
        "steps": MAX_STEPS,
        "tool_calls_count": len(tool_logs),
        "tools_used": [t["name"] for t in tool_logs],
        "latency_sec": latency,
        "status": "max_steps_exceeded",
    })

    return "Responses limit exceeded", tool_logs
