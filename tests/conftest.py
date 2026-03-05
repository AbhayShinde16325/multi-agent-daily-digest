import importlib.util
from pathlib import Path


def load_module(module_name, relative_path):
    project_root = Path(__file__).resolve().parents[1]
    file_path = project_root / relative_path
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
