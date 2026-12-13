"""Inspect project candidates using the detect-secrets Python library."""

import subprocess
from pathlib import Path

from detect_secrets import SecretsCollection
from detect_secrets.settings import default_settings


def scan():
    files = (
        subprocess.check_output(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"]
        )
        .decode()
        .strip("\0")
        .split("\0")
    )
    with default_settings() as settings:
        for name in ["HexHighEntropyString", "Base64HighEntropyString"]:
            settings.plugins.pop(name, None)
        secrets = SecretsCollection()
        for path in files:
            assert not path.endswith((".env", ".db", ".joblib")) and not path.startswith(
                "artifacts/real/"
            )
            if not path.endswith(".png"):
                assert b"c:\\users\\" not in Path(path).read_bytes().lower(), path
                secrets.scan_file(path)
        findings = [(s.filename, s.line_number, s.type) for _, s in secrets]
        if findings:
            raise RuntimeError(findings)
        print("Scanned", len(files), "project files")


if __name__ == "__main__":
    scan()
