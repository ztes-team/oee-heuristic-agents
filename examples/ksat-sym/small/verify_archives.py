"""Check the three published transfer archives with the Python standard library."""

import hashlib
import json
from pathlib import Path


def verify_archive(study, hash_key):
    expected = json.loads((study / "reproduction.json").read_bytes())[hash_key]
    results = study / "results"
    actual = {path.relative_to(results).as_posix() for path in results.rglob("*") if path.is_file()}
    if actual != expected.keys():
        missing = sorted(expected.keys() - actual)
        extra = sorted(actual - expected.keys())
        raise SystemExit(f"{study.name}: missing {missing}, unexpected {extra}")
    for name, digest in expected.items():
        if hashlib.sha256((results / name).read_bytes()).hexdigest() != digest:
            raise SystemExit(f"{study.name}: SHA-256 mismatch for {name}")
    print(f"{study.name}: matched {len(expected)} files")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    for folder, key in (("schema-transfer", "sha256"),
                        ("language-transfer", "hashes"),
                        ("metarule-transfer", "sha256")):
        verify_archive(root / folder, key)
