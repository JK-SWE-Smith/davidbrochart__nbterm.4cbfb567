import sys
from pathlib import Path
import asyncio
from typing import Optional

import typer

from nbterm import __version__
from .notebook import Notebook


def version_callback(value: bool):
    if value:
        typer.echo(f"nbterm {__version__}")
        raise typer.Exit()


def find_available_name(directory: Path, prefix: str):
    notebooks = list(directory.glob(f"{prefix}*.ipynb"))
    notebook_path = directory / f"{prefix}.ipynb"
    i = 0
    while True:
        if notebook_path not in notebooks:
            break
        i += 1
        notebook_path = directory / f"{prefix}{i}.ipynb"
    return notebook_path


def main(notebook_path: Optional[Path]=typer.Argument(None, help=
    'Path to the notebook.'), kernel_cwd: Optional[Path]=typer.Option(None,
    help='Working directory of the kernel.'), no_kernel: Optional[bool]=
    typer.Option(None, '--no-kernel', help="Don't launch a kernel."), run:
    Optional[bool]=typer.Option(None, '--run', help='Run the notebook.'),
    save_path: Optional[Path]=typer.Option(None, '--save-path', help=
    'Path to save the notebook.'), version: Optional[bool]=typer.Option(
    None, '--version', callback=version_callback, help=
    'Show the version and exit.'), test: Optional[str]=typer.Option(None,
    '--test', help='N/A (for testing).')):
    """TODO: Implement this function"""
    # If no notebook path is provided, create a new notebook
    if notebook_path is None:
        notebook_path = find_available_name(Path.cwd(), "notebook")
    
    # Create the notebook
    notebook = Notebook(
        notebook_path,
        kernel_cwd=kernel_cwd,
        no_kernel=no_kernel
    )
    
    # Run the notebook if requested
    if run:
        notebook.run()
    
    # Save the notebook
    if save_path:
        notebook.save(save_path)
    else:
        notebook.save()


def cli():
    typer.run(main)


if __name__ == "__main__":
    cli()
