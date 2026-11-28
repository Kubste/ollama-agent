import uuid
from typing import Literal
import httpx
from pydantic import BaseModel, ValidationError
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from agent import MODEL
from app import SERVER_URL

class ToolLog(BaseModel):
    name: str
    args: dict[str, object]
    result: str

class AgentResponse(BaseModel):
    answer: str
    tools_logs: list[ToolLog]

class ClearResponse(BaseModel):
    status: Literal["cleared"]

console = Console()
session_id = str(uuid.uuid4())

console.print(
        Panel.fit(
            f"[bold green]● Agent ready[/bold green]  [dim]model:[/dim] [bold cyan]{MODEL}[/bold cyan]\n"
            f"[dim]Type[/dim] [bold yellow]/clear[/bold yellow] [dim]to reset history, or[/dim] "
            f"[bold yellow]/exit[/bold yellow] [dim]/[/dim] [bold yellow]/quit[/bold yellow] [dim]to stop[/dim]",
            border_style="cyan",
        ))

while True:
    user_input = console.input("\n[bold cyan]➜ [/bold cyan]").strip()
    if not user_input: continue
    if user_input.lower() in ["/quit", "/exit"]: break
    if user_input.lower() == "/clear":
        try:
            response = httpx.post(f"{SERVER_URL}/clear/{session_id}")
            response.raise_for_status()
            ClearResponse.model_validate_json(response.content)
        except httpx.HTTPStatusError as exc:
            console.print(f"[red]Server returned HTTP {exc.response.status_code}[/red]")
            continue
        except httpx.RequestError as exc:
            console.print(f"[red]Could not reach the server: {exc}[/red]")
            continue
        except ValidationError as exc:
            console.print(f"[red]Server returned an invalid response: {exc}[/red]")
            continue

        console.print("[dim]History cleared.[/dim]")
        continue

    with console.status("[bold magenta]Thinking...[/bold magenta]", spinner="arc"):
        try:
            response = httpx.post(
                f"{SERVER_URL}/agent",
                json={"session_id": session_id, "message": user_input},
                timeout=180.0,
            )
            response.raise_for_status()
            res = AgentResponse.model_validate_json(response.content)
        except httpx.HTTPStatusError as exc:
            console.print(f"[red]Server returned HTTP {exc.response.status_code}[/red]")
            continue
        except httpx.RequestError as exc:
            console.print(f"[red]Could not reach the server: {exc}[/red]")
            continue
        except ValidationError as exc:
            console.print(f"[red]Server returned an invalid response: {exc}[/red]")
            continue

    for tool in res.tools_logs:
        console.print(f"\n[yellow]⚙ {tool.name}[/yellow][dim]({tool.args})[/dim]")
        console.print(f"[dim]↳ {tool.result}[/dim]\n")

    console.print(Panel(Markdown(res.answer), title="[bold green]Agent[/bold green]", border_style="green"))