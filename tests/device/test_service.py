"""📱 Fase 6: o serviço instalado está rodando e volta sozinho se cair."""

import subprocess
import sys
import time
from pathlib import Path

import pytest

pytestmark = pytest.mark.device

ROOT = Path(__file__).parents[2]
LOG = ROOT / "logs" / "fb_autos.log"


def _status() -> tuple[bool, int | None]:
    """(rodando?, pid) do serviço no sistema atual."""
    if sys.platform == "darwin":
        import os

        out = subprocess.run(
            ["launchctl", "print", f"gui/{os.getuid()}/com.fbautos"],
            capture_output=True,
            text=True,
        )
        if out.returncode != 0:
            pytest.skip("Serviço não instalado: rode scripts/install_service.sh")
        pid = next(
            (
                int(line.split("=")[1])
                for line in out.stdout.splitlines()
                if line.strip().startswith("pid =")
            ),
            None,
        )
        return pid is not None, pid
    out = subprocess.run(
        ["systemctl", "--user", "show", "fb-autos.service", "-p", "ActiveState,MainPID"],
        capture_output=True,
        text=True,
    )
    values = dict(line.split("=", 1) for line in out.stdout.splitlines() if "=" in line)
    if values.get("ActiveState") in (None, "inactive") and values.get("MainPID") == "0":
        pytest.skip("Serviço não instalado ou parado: rode scripts/install_service.sh")
    pid = int(values.get("MainPID", "0")) or None
    return values.get("ActiveState") == "active", pid


def test_running():  # 6.3
    running, _ = _status()
    assert running
    before = LOG.stat().st_size if LOG.exists() else 0
    time.sleep(60)
    assert LOG.exists() and LOG.stat().st_size > before, "O log não recebeu linhas novas"


def test_keepalive():  # 6.4
    _, pid = _status()
    assert pid
    subprocess.run(["kill", str(pid)], check=True)
    for _ in range(12):
        time.sleep(5)
        running, new_pid = _status()
        if running and new_pid and new_pid != pid:
            return
    pytest.fail("O serviço não voltou sozinho em 60s")
