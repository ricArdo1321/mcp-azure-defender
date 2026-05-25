from pathlib import Path
import tomllib


def test_wheel_selection_includes_console_entrypoint_modules():
    pyproject = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
    wheel_config = pyproject["tool"]["hatch"]["build"]["targets"]["wheel"]

    selected_files = set(wheel_config["only-include"])

    assert {"main.py", "config.py"} <= selected_files
