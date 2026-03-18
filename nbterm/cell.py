import copy
import uuid
from typing import Dict, List, Any, Optional, Union, cast

from prompt_toolkit import ANSI
from prompt_toolkit.buffer import Buffer
from prompt_toolkit.widgets import Frame
from prompt_toolkit.layout.containers import Window, HSplit, VSplit
from prompt_toolkit.layout.controls import BufferControl, FormattedTextControl
from rich.syntax import Syntax
from rich.markdown import Markdown
from rich.console import Console


ONE_COL: Window = Window(width=1)
ONE_ROW: Window = Window(height=1)
CONSOLE: Optional[Console] = None


def set_console(console: Console):
    global CONSOLE
    CONSOLE = console


def rich_print(
    string: str, console: Optional[Console] = None, style: str = "", end: str = ""
):
    console = console or CONSOLE
    assert console is not None
    with console.capture() as capture:
        console.print(string, style=style, end=end)
    return capture.get()


def get_output_text_and_height(outputs: List[Dict[str, Any]]):
    text_list = []
    height = 0
    for output in outputs:
        if output["output_type"] == "stream":
            text = "".join(output["text"])
            height += text.count("\n")
            if output["name"] == "stderr":
                # TODO: take terminal width into account
                lines = text.splitlines()
                lines = [line + " " * (200 - len(line)) for line in lines]
                text = "\n".join(lines)
                text = rich_print(text, style="white on red", end="\n")
        elif output["output_type"] == "error":
            text = "\n".join(output["traceback"])
            height += text.count("\n")
        elif output["output_type"] == "execute_result":
            text = "\n".join(output["data"].get("text/plain", ""))
            height += text.count("\n")
        else:
            continue
        text_list.append(text)
    text_ansi = ANSI("".join(text_list))
    if text_ansi and not height:
        height = 1
    return text_ansi, height


def empty_cell_json():
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "source": [],
        "outputs": [],
    }


class Cell:
    input: Union[Frame, HSplit]
    output: Window
    json: Dict[str, Any]
    input_prefix: Window
    output_prefix: Window
    input_window: Window
    input_buffer: Buffer

    def __init__(self, notebook, cell_json: Optional[Dict[str, Any]]=None):
        """TODO: Implement this function"""
        self.notebook = notebook
        self.json = cell_json if cell_json is not None else empty_cell_json()
        
        # Create input buffer
        self.input_buffer = Buffer()
        source = self.json.get("source", [])
        if isinstance(source, list):
            source = "".join(source)
        self.input_buffer.text = source
        
        # Set up input prefix (e.g., "In [1]:")
        execution_count = self.json.get("execution_count")
        if execution_count:
            prefix_text = f"In [{execution_count}]:"
        else:
            prefix_text = "In [ ]:"
        self.input_prefix = Window(
            width=len(prefix_text) + 1,
            char=" ",
            style="class:cell.prefix",
            content=FormattedTextControl(text=ANSI(rich_print(prefix_text, style="green")))
        )
        
        # Input window
        self.input_window = Window(
            width=None,
            char=" ",
            style="class:cell.input",
            content=BufferControl(buffer=self.input_buffer)
        )
        
        # Output prefix
        self.output_prefix = Window(
            width=1,
            char=" ",
            style="class:cell.output",
            content=FormattedTextControl(text="")
        )
        
        # Output window
        self.output = Window(
            width=None,
            height=1,
            char=" ",
            style="class:cell.output",
            content=FormattedTextControl(text="")
        )
        
        # Full input (prefix + input area)
        self.input = HSplit([
            HSplit([self.input_prefix, self.input_window]),
            HSplit([self.output_prefix, self.output])
        ])
        
        # Set up text change handler
        self.input_buffer.on_text_changed += self.input_text_changed

    def get_height(self) ->int:
        """TODO: Implement this function"""
        height = 1  # Minimum height
        
        # Count lines in input
        input_text = self.input_buffer.text
        height += input_text.count("\n")
        
        # Count lines in output
        output_text = self.output.content.text
        if isinstance(output_text, list):
            output_text = "".join(str(t) for t in output_text)
        height += output_text.count("\n")
        
        # Add extra for cell type indicators
        if self.json.get("cell_type") == "code":
            height += 1  # For execution count prefix
        else:
            height += 1  # For cell type indicator
            
        return max(height, 1)

    def copy(self):
        """TODO: Implement this function"""
        import copy
        new_json = copy.deepcopy(self.json)
        new_cell = Cell(self.notebook, new_json)
        new_cell.input_buffer.text = self.input_buffer.text
        return new_cell

    def input_text_changed(self, _=None):
        """TODO: Implement this function"""
        self.notebook.dirty = True
        self.update_json()

    def set_as_markdown(self):
        """TODO: Implement this function"""
        self.json["cell_type"] = "markdown"
        self.json["execution_count"] = None
        self.set_input_editable()

    def set_as_code(self):
        """TODO: Implement this function"""
        self.json["cell_type"] = "code"
        execution_count = self.json.get("execution_count")
        if execution_count:
            prefix_text = f"In [{execution_count}]:"
        else:
            prefix_text = "In [ ]:"
        self.input_prefix.content = FormattedTextControl(
            text=ANSI(rich_print(prefix_text, style="green"))
        )
        self.set_input_editable()

    def set_as_raw(self):
        """TODO: Implement this function"""
        self.json["cell_type"] = "raw"
        self.json["execution_count"] = None
        self.set_input_editable()

    def set_input_readonly(self):
        """TODO: Implement this function"""
        self.input_buffer.read_only = True

    def set_input_editable(self):
        """TODO: Implement this function"""
        self.input_buffer.read_only = False

    def clear_output(self):
        """TODO: Implement this function"""
        self.output.content = FormattedTextControl(text="")
        self.json["outputs"] = []

    def update_json(self):
        """TODO: Implement this function"""
        self.json["source"] = self.input_buffer.text.splitlines(keepends=True)
        self.json["cell_type"] = self.json.get("cell_type", "code")
        self.json["execution_count"] = self.json.get("execution_count")

    async def run(self):
        self.clear_output()
        if self.json['cell_type'] == 'code':
            code = self.input_buffer.text.strip()
            if code:
                if self not in self.notebook.executing_cells.values():
                    self.notebook.dirty = True
                    executing_text = rich_print('\nIn [*]:', style='green')
                    self.input_prefix.content = FormattedTextControl(text=
                        ANSI(executing_text))
                    self.notebook.execution_count += 1
                    execution_count = self.notebook.execution_count
                    msg_id = uuid.uuid4().hex
                    self.notebook.msg_id_2_execution_count[msg_id
                        ] = execution_count
                    self.notebook.executing_cells[execution_count] = self
                    await self.notebook.kd.execute(self.input_buffer.text,
                        msg_id=msg_id)
                    del self.notebook.executing_cells[execution_count]
                    text = rich_print(f'\nIn [{execution_count}]:', style=
                        'green')
                    self.input_prefix.content = FormattedTextControl(text=
                        ANSI(text))
                    self.json['execution_count'] = execution_count
                    if self.notebook.app:
                        self.notebook.app.invalidate()
            else:
                self.clear_output()
        else:
            self.clear_output()
