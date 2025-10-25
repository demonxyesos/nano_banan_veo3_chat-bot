import os
import sys


def _add_project_root_to_syspath() -> None:
    # Ensure 'app' and 'database' packages are importable during pytest collection
    tests_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.abspath(os.path.join(tests_dir, os.pardir))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)


_add_project_root_to_syspath()


