"""Resolve bundled libraries without relying on the process search path."""
from pathlib import Path
import sys

def library_path(name):
    filename = f'lib{name}.dylib' if sys.platform == 'darwin' else f'{name}.dll'
    return Path(__file__).resolve().parent / 'src' / filename
