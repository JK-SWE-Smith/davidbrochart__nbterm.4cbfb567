import os
from pathlib import Path
import itertools
import asyncio
from typing import List, Dict, Tuple, Any, Optional, cast

from prompt_toolkit import ANSI
from prompt_toolkit.key_binding import KeyBindings as PtKeyBindings
from prompt_toolkit.layout import ScrollablePane
from prompt_toolkit.layout.containers import HSplit, VSplit
from prompt_toolkit.layout.layout import Layout
from prompt_toolkit.layout.controls import FormattedTextControl
from prompt_toolkit.lexers import PygmentsLexer
from prompt_toolkit.widgets.toolbars import FormattedTextToolbar
from pygments.lexers.python import PythonLexer  # type: ignore
from pygments.lexers.c_cpp import CppLexer  # type: ignore
from prompt_toolkit import Application
from rich.console import Console
import kernel_driver  # type: ignore
from kernel_driver import KernelDriver

from .cell import (
    Cell,
    ONE_COL,
    set_console,
    rich_print,
    get_output_text_and_height,
)
from .help import Help
from .format import Format
from .key_bindings import KeyBindings


class Notebook(Help, Format, KeyBindings):
    app: Optional[Application]
    layout: Layout
    copied_cell: Optional[Cell]
    console: Console
    _run_notebook_nb_path: str
    cells: List[Cell]
    executing_cells: Dict[int, Cell]
    json: Dict[str, Any]
    kd: Optional[KernelDriver]
    execution_count: int
    msg_id_2_execution_count: Dict[str, int]
    current_cell_idx: int
    top_cell_idx: int
    bottom_cell_idx: int
    lexer: Optional[PygmentsLexer] = PygmentsLexer(PythonLexer)
    language: str
    kernel_name: str
    no_kernel: bool
    dirty: bool
    quitting: bool
    kernel_cwd: Path

    def __init__(self, nb_path: Path, kernel_cwd: Path=Path('.'), no_kernel:
        bool=False, save_path: Optional[Path]=None):
        """TODO: Implement this function"""
        self._run_notebook_nb_path = str(nb_path)
        self.kernel_cwd = kernel_cwd
        self.no_kernel = no_kernel
        
        # Load notebook JSON
        import json
        with open(nb_path) as f:
            self.json = json.load(f)
        
        # Initialize attributes
        self.cells = []
        self.executing_cells = {}
        self.msg_id_2_execution_count = {}
        self.execution_count = 0
        self.current_cell_idx = 0
        self.top_cell_idx = 0
        self.bottom_cell_idx = 0
        self.copied_cell = None
        self.dirty = False
        self.quitting = False
        
        # Set up console
        self.console = Console()
        set_console(self.console)
        
        # Set language and kernel
        self.set_language()
        
        # Initialize kernel driver if not disabled
        if not no_kernel:
            self.kd = KernelDriver(
                kernel_name=self.kernel_name,
                kernel_cwd=str(kernel_cwd),
            )
            self.kd.set_parent(self)
        else:
            self.kd = None
        
        # Create cells from notebook JSON
        for cell_json in self.json.get('cells', []):
            cell = Cell(notebook=self, cell_json=cell_json)
            self.cells.append(cell)
        
        # If no cells, create an empty code cell
        if not self.cells:
            cell = Cell(notebook=self, cell_json={'cell_type': 'code', 'source': '', 'outputs': [], 'metadata': {}})
            self.cells.append(cell)
        
        # Create the layout
        self.create_layout()
        
        # Create the application
        self.app = Application(
            layout=self.layout,
            key_bindings=PtKeyBindings(),
            full_screen=True,
            mouse_support=True,
        )

    def set_language(self):
        """TODO: Implement this function"""
        # Get language from notebook metadata
        metadata = self.json.get('metadata', {})
        kernelspec = metadata.get('kernelspec', {})
        
        self.kernel_name = kernelspec.get('name', 'python')
        self.language = kernelspec.get('language', 'python')
        
        # Update lexer based on language
        if self.language.lower() == 'c++' or self.language.lower() == 'cpp':
            self.lexer = PygmentsLexer(CppLexer)
        else:
            self.lexer = PygmentsLexer(PythonLexer)

    @property
    def current_cell(self):
        """TODO: Implement this function"""
        if 0 <= self.current_cell_idx < len(self.cells):
            return self.cells[self.current_cell_idx]
        return None

    async def run_cell(self, idx: Optional[int]=None):
        if idx is None:
            idx = self.current_cell_idx
        self.focus(idx)
        await self.current_cell.run()

    async def run_all(self):
        await self.kd.start()
        for i in range(len(self.cells)):
            await self.run_cell(i)

    def show(self):
        """TODO: Implement this function"""
        asyncio.get_event_loop().run_until_complete(self._show())

    def update_layout(self):
        """TODO: Implement this function"""
        self.create_layout()
        if self.app:
            self.app.layout = self.layout

    def create_layout(self):
        """TODO: Implement this function"""
        # Create vertical split of cells
        cellContainers = []
        for cell in self.cells:
            cellContainers.append(cell.container)
        
        if cellContainers:
            vsplit = VSplit(cellContainers)
            self.layout = Layout(vsplit)
        else:
            self.layout = Layout(HSplit([]))

    def focus(self, idx: int, update_layout: bool=False, no_change: bool=False
        ):
        """
        Focus on a cell.

        Parameters
        ----------
        idx : int
            Index of the cell to focus on.
        update_layout : bool, optional
            If True, force the update of the layout. Default is False.
        no_change : bool optional
            If True, the cells didn't change. Default is False.
        """
        """TODO: Implement this function"""
        if idx < 0:
            idx = 0
        if idx >= len(self.cells):
            idx = len(self.cells) - 1
        
        self.current_cell_idx = idx
        
        # Update visible cells
        if not no_change:
            self.update_visible_cells(idx, no_change)
        
        # Focus the current cell's text area
        if self.current_cell:
            self.current_cell.focus()
        
        if update_layout:
            self.update_layout()

    def update_visible_cells(self, idx: int, no_change: bool) ->bool:
        """TODO: Implement this function"""
        if no_change:
            return False
        
        # Get available height (this would need terminal dimensions)
        # For now, just update top/bottom indices
        self.top_cell_idx = max(0, idx - 2)
        self.bottom_cell_idx = min(len(self.cells) - 1, idx + 2)
        
        return True

    def get_visible_cell_idx_from_top(self, idx: int, available_height: int
        ) ->Tuple[int, int]:
        """TODO: Implement this function"""
        start_idx = idx
        end_idx = idx
        current_height = 0
        
        # Go upwards from idx
        while start_idx > 0 and current_height < available_height:
            cell = self.cells[start_idx]
            height = cell.get_height()
            if current_height + height > available_height:
                break
            current_height += height
            start_idx -= 1
        
        # Go downwards from idx
        while end_idx < len(self.cells) - 1 and current_height < available_height:
            cell = self.cells[end_idx]
            height = cell.get_height()
            if current_height + height > available_height:
                break
            current_height += height
            end_idx += 1
        
        return start_idx, end_idx

    def get_visible_cell_idx_from_bottom(self, idx: int, available_height: int
        ) ->Tuple[int, int]:
        """TODO: Implement this function"""
        return self.get_visible_cell_idx_from_top(idx, available_height)

    def exit_cell(self):
        """TODO: Implement this function"""
        # Move focus to next cell if possible
        if self.current_cell_idx < len(self.cells) - 1:
            self.focus(self.current_cell_idx + 1)

    def enter_cell(self):
        """TODO: Implement this function"""
        # Enter the current cell for editing
        if self.current_cell:
            self.current_cell.focus()

    def move_up(self):
        """TODO: Implement this function"""
        if self.current_cell_idx > 0:
            self.focus(self.current_cell_idx - 1)

    def move_down(self):
        """TODO: Implement this function"""
        if self.current_cell_idx < len(self.cells) - 1:
            self.focus(self.current_cell_idx + 1)

    def clear_output(self):
        """TODO: Implement this function"""
        if self.current_cell:
            self.current_cell.clear_output()
            self.dirty = True

    def markdown_cell(self):
        """TODO: Implement this function"""
        if self.current_cell:
            self.current_cell.cell_json['cell_type'] = 'markdown'
            self.current_cell.update()
            self.dirty = True

    def code_cell(self):
        """TODO: Implement this function"""
        if self.current_cell:
            self.current_cell.cell_json['cell_type'] = 'code'
            self.current_cell.update()
            self.dirty = True

    def raw_cell(self):
        """TODO: Implement this function"""
        if self.current_cell:
            self.current_cell.cell_json['cell_type'] = 'raw'
            self.current_cell.update()
            self.dirty = True

    async def queue_run_cell(self, and_select_below: bool=False):
        if self.kd:
            cell = self.current_cell
            if and_select_below:
                if self.current_cell_idx == len(self.cells) - 1:
                    self.insert_cell(self.current_cell_idx + 1)
                self.focus(self.current_cell_idx + 1)
            await cell.run()

    def cut_cell(self, idx: Optional[int]=None):
        """TODO: Implement this function"""
        if idx is None:
            idx = self.current_cell_idx
        
        if 0 <= idx < len(self.cells):
            self.copied_cell = self.cells[idx]
            del self.cells[idx]
            
            # Adjust current cell index
            if self.current_cell_idx >= len(self.cells):
                self.current_cell_idx = max(0, len(self.cells) - 1)
            
            self.dirty = True
            self.update_layout()

    def copy_cell(self, idx: Optional[int]=None):
        """TODO: Implement this function"""
        if idx is None:
            idx = self.current_cell_idx
        
        if 0 <= idx < len(self.cells):
            # Deep copy the cell
            import copy
            self.copied_cell = copy.deepcopy(self.cells[idx])

    def paste_cell(self, idx: Optional[int]=None, below=False):
        """TODO: Implement this function"""
        if self.copied_cell is None:
            return
        
        if idx is None:
            idx = self.current_cell_idx
        
        # Create a new cell with copied content
        import copy
        new_cell_json = copy.deepcopy(self.copied_cell.cell_json)
        new_cell = Cell(notebook=self, cell_json=new_cell_json)
        
        if below:
            idx += 1
        
        self.cells.insert(idx, new_cell)
        self.dirty = True
        self.focus(idx)
        self.update_layout()

    def insert_cell(self, idx: Optional[int]=None, below=False):
        """TODO: Implement this function"""
        if idx is None:
            idx = self.current_cell_idx
        
        if below:
            idx += 1
        
        # Create a new empty code cell
        new_cell_json = {
            'cell_type': 'code',
            'source': '',
            'outputs': [],
            'metadata': {}
        }
        new_cell = Cell(notebook=self, cell_json=new_cell_json)
        
        self.cells.insert(idx, new_cell)
        self.dirty = True
        self.focus(idx)
        self.update_layout()

    def output_hook(self, msg: Dict[str, Any]):
        """TODO: Implement this function"""
        # Handle kernel messages
        msg_type = msg.get('msg_type', '')
        
        if msg_type == 'execute_result':
            content = msg.get('content', {})
            data = content.get('data', {})
            if self.current_cell:
                self.current_cell.append_output(data)
                self.dirty = True
        
        elif msg_type == 'stream':
            content = msg.get('content', {})
            name = content.get('name', 'stdout')
            text = content.get('text', '')
            if self.current_cell:
                self.current_cell.append_stream_output(name, text)
                self.dirty = True
        
        elif msg_type == 'error':
            content = msg.get('content', {})
            ename = content.get('ename', 'Error')
            evalue = content.get('evalue', '')
            traceback = content.get('traceback', [])
            if self.current_cell:
                self.current_cell.append_error(ename, evalue, traceback)
                self.dirty = True

    async def _show(self):
        if self.kd:
            asyncio.create_task(self.kd.start())
        await self.app.run_async()

    async def exit(self):
        if self.dirty and not self.quitting:
            self.quitting = True
            return
        if self.kd:
            await self.kd.stop()
        self.app.exit()

    def go_up(self):
        """TODO: Implement this function"""
        self.move_up()

    def go_down(self):
        """TODO: Implement this function"""
        self.move_down()
