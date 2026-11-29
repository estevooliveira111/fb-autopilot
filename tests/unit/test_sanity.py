import subprocess
import sys

import pytest

import fb_autos
from fb_autos.__main__ import main


def test_import_and_version():
    assert fb_autos.__version__ == "0.1.0"


def test_main_runs_without_args():
    assert main([]) == 0


def test_version_flag(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert "0.1.0" in capsys.readouterr().out


def test_module_entrypoint():
    result = subprocess.run(
        [sys.executable, "-m", "fb_autos", "--version"], capture_output=True, text=True
    )
    assert result.returncode == 0
    assert "fb_autos 0.1.0" in result.stdout
