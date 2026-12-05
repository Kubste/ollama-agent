import uuid
from typing import Literal
import atexit
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.parse import quote
import httpx
import questionary
import argparse
from pydantic import BaseModel, ValidationError
from prompt_toolkit import PromptSession
from prompt_toolkit.auto_suggest import AutoSuggestFromHistory
from prompt_toolkit.completion import Completer, Completion
from prompt_toolkit.formatted_text import HTML
from rich.console import Console
from rich.console import Group
from rich.highlighter import JSONHighlighter, ReprHighlighter
from rich.markdown import Markdown
from rich.panel import Panel
from rich.text import Text

parser = argparse.ArgumentParser()
parser.add_argument("--address", "-a", type=str, default="127.0.0.1", help="Server address")
parser.add_argument("--port", "-p", type=int, default=8000, help="Server port")
args = parser.parse_args()

SERVER_URL = f"http://{args.address}:{args.port}"
CLIENT_PLOTS_TEMP_DIR = tempfile.TemporaryDirectory()
CLIENT_PLOTS_DIR = Path(CLIENT_PLOTS_TEMP_DIR.name)
atexit.register(CLIENT_PLOTS_TEMP_DIR.cleanup)

class ToolLog(BaseModel):
    name: str
    args: dict[str, object]
    result: str

class AgentResponse(BaseModel):
    answer: str
    tools_logs: list[ToolLog]

class ClearResponse(BaseModel):
    status: Literal["cleared"]

class PlotsResponse(BaseModel):
    plots: list[str]

class ServerInfoResponse(BaseModel):
    model: str

class CommandCompleter(Completer):
    def __init__(self, commands: list[str]):
        self.commands = commands

    def get_completions(self, document, complete_event):
        text = document.text_before_cursor
        if not text.startswith("/"): return

        for cmd in self.commands:
            if cmd.startswith(text.lower()): yield Completion(cmd, start_position=-len(text))

def open_plots(path: Path):
    if sys.platform == "win32": os.startfile(path)
    elif sys.platform == "darwin": subprocess.run(["open", str(path)], check=False)
    else: subprocess.run(["xdg-open", str(path)], check=False)

def browse_images():
    try:
        response = httpx.get(f"{SERVER_URL}/plots")
        response.raise_for_status()
        plots = PlotsResponse.model_validate_json(response.content).plots
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Server returned HTTP {exc.response.status_code}[/red]")
        return
    except httpx.RequestError as exc:
        console.print(f"[red]Could not reach the server: {exc}[/red]")
        return
    except ValidationError as exc:
        console.print(f"[red]Server returned an invalid response: {exc}[/red]")
        return

    if not plots:
        console.print("[dim]No PNG images found.[/dim]")
        return

    selected = questionary.select("Select a plot:", choices=[questionary.Choice(title=plot, value=plot) for plot in plots]).ask()

    sys.stdout.write("\033[1A\033[2K")
    sys.stdout.flush()

    if selected:
        try:
            response = httpx.get(f"{SERVER_URL}/plots/{quote(selected, safe='')}")
            response.raise_for_status()
            CLIENT_PLOTS_DIR.mkdir(parents=True, exist_ok=True)
            plot_path = CLIENT_PLOTS_DIR / selected
            plot_path.write_bytes(response.content)
        except httpx.HTTPStatusError as exc:
            console.print(f"[red]Server returned HTTP {exc.response.status_code}[/red]")
            return
        except httpx.RequestError as exc:
            console.print(f"[red]Could not reach the server: {exc}[/red]")
            return
        except OSError as exc:
            console.print(f"[red]Could not save the selected plot: {exc}[/red]")
            return

        open_plots(plot_path)
        console.print(f"[green]Opened:[/green] {selected}")

def get_server_model():
    try:
        response = httpx.get(f"{SERVER_URL}/info")
        response.raise_for_status()
        return ServerInfoResponse.model_validate_json(response.content).model
    
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Server returned HTTP {exc.response.status_code}[/red]")
    except httpx.RequestError as exc:
        console.print(f"[red]Could not reach the server: {exc}[/red]")
    except ValidationError as exc:
        console.print(f"[red]Server returned an invalid response: {exc}[/red]")

    return "unavailable"

json_hl = JSONHighlighter()
repr_hl = ReprHighlighter()

console = Console()
session_id = str(uuid.uuid4())

commands = CommandCompleter(["/clear", "/exit", "/quit", "/images"])
session = PromptSession(completer=commands, auto_suggest=AutoSuggestFromHistory())
model = get_server_model()

console.print(
        Panel.fit(
            f"[bold green]● Agent ready[/bold green]  [dim]model:[/dim] [bold cyan]{model}[/bold cyan]\n"
            f"[bold green]Server ready[/bold green]: [dim][bold cyan]{SERVER_URL}[/bold cyan][/dim]\n"
            f"[dim]Type[/dim] [bold yellow]/clear[/bold yellow] [dim]to reset history,[/dim] [bold yellow]/images[/bold yellow] [dim]to see the generated plots or[/dim] "
            f"[bold yellow]/exit[/bold yellow] [dim]/[/dim] [bold yellow]/quit[/bold yellow] [dim]to stop[/dim]",
            border_style="cyan",
        ))

while True:
    console.print()

    try:
        user_input = session.prompt(HTML("<ansicyan><b>➜ </b></ansicyan>")).strip()
    except (KeyboardInterrupt, EOFError):
        break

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

    if user_input.lower() == "/images":
        browse_images()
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

    if res.tools_logs:
        lines = []

        for i, tool in enumerate(res.tools_logs):
            if i > 0: lines.append(Text(""))

            args_str = ", ".join(f"{key}={val!r}" for key, val in tool.args.items())
            header = Text.assemble(("⚙ ", "yellow"), (tool.name, "bold yellow"), "(", repr_hl(args_str), ")")
            result = Text.assemble(("↳ ", "dim"), json_hl(tool.result))
            lines.extend([header, result])

        console.print(Panel(Group(*lines), title="[bold yellow]Tools used[/bold yellow]", border_style="yellow"))
    console.print(Panel(Markdown(res.answer), title="[bold green]Agent response[/bold green]", border_style="green"))