"""Kaggle script kernel for AEGIS Blue-policy training."""

from __future__ import annotations

import os
import sys
import tarfile
import zipfile
from pathlib import Path

os.environ.setdefault("AEGIS_PLATFORM", "kaggle")
os.environ.setdefault("AEGIS_DATA", "/kaggle/working")
os.environ.setdefault("AEGIS_EPISODES", "4000")

incoming = Path("/kaggle/input/aegis-src")
dest = Path("/kaggle/working/src")
dest.mkdir(parents=True, exist_ok=True)
print("dataset files", sorted(p.name for p in incoming.glob("*")) if incoming.exists() else "MISSING")

if incoming.exists():
    for archive in incoming.iterdir():
        if archive.suffix == ".zip":
            with zipfile.ZipFile(archive) as zf:
                for member in zf.namelist():
                    if member.startswith("/") or ".." in member:
                        raise ValueError(f"Unsafe archive member: {member}")
                zf.extractall(dest)
        elif archive.suffix in {".tar", ".tgz"} or archive.name.endswith(".tar.gz"):
            with tarfile.open(archive) as tf:
                for member in tf.getmembers():
                    if member.name.startswith("/") or ".." in member.name:
                        raise ValueError(f"Unsafe archive member: {member.name}")
                    if member.islnk() or member.issym():
                        raise ValueError(f"Unsafe archive member (symlink): {member.name}")
                tf.extractall(dest, filter="data")

hits = list(Path("/kaggle").rglob("train_job.py"))
print("train_job hits", [str(h) for h in hits])
if not hits:
    raise SystemExit("Could not find app/train_job.py in aegis-src. Re-attach the dataset and rerun.")

pkg_root = hits[0].resolve().parent.parent
sys.path.insert(0, str(pkg_root))
from app.train_job import run  # noqa: E402

run(int(os.environ["AEGIS_EPISODES"]))
