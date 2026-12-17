import os
from pathlib import Path
import shutil
import subprocess

import pytest


@pytest.mark.parametrize("leaked", [False, True])
def test_secret_scan_handles_nested_app_paths_without_echoing_values(tmp_path, leaked):
    app = tmp_path / "cet-agent"
    scripts = app / "scripts"
    scripts.mkdir(parents=True)
    source = Path(__file__).resolve().parents[1] / "scripts" / "check_secrets.py"
    shutil.copyfile(source, scripts / "check_secrets.py")

    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)

    git("init", "-q")
    (tmp_path / ".gitignore").write_text(".env\n", encoding="utf-8")
    git("add", ".gitignore", "cet-agent/scripts/check_secrets.py")
    git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "baseline")
    git("update-ref", "refs/remotes/origin/main", "HEAD")
    secret = "fixture-private-value-for-scan"
    (app / ".env").write_text("WRITING_API_KEY=" + secret, encoding="utf-8")
    (app / "settings.txt").write_text(secret if leaked else "safe example", encoding="utf-8")
    git("add", "cet-agent/settings.txt")
    result = subprocess.run(
        [os.sys.executable, "scripts/check_secrets.py"], cwd=app, capture_output=True, text=True
    )
    assert result.returncode == (1 if leaked else 0)
    assert secret not in result.stdout + result.stderr
    assert ("BLOCKED" if leaked else "PASS") in result.stdout
