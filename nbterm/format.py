import json
from pathlib import Path
from typing import Optional

from .cell import Cell


import json
from pathlib import Path
from typing import Optional

from .cell import Cell


class Format:
    nb_path: Path
    save_path: Optional[Path]
    notebook: dict

    def read_nb(self) -> None:
        """Read a notebook from nb_path"""
        with open(self.nb_path, 'r') as f:
            self.notebook = json.load(f)

    def save(self, path: Optional[Path] = None) -> None:
        """Save the notebook to a file"""
        save_to = path if path is not None else self.save_path
        if save_to is None:
            raise ValueError("No save path provided")
        
        with open(save_to, 'w') as f:
            json.dump(self.notebook, f, indent=2)

    def create_nb(self) -> None:
        """Create a new notebook"""
        self.notebook = {
            'cells': [],
            'metadata': {},
            'nbformat': 4,
            'nbformat_minor': 5
        }
