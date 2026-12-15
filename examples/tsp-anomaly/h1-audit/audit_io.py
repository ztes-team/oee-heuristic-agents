"""Read frozen repository inputs and report archive check results."""
import argparse
import hashlib
import json
from pathlib import Path


def frozen_bytes(path, expected_hash):
    """Verify the frozen Git bytes, allowing CRLF checkout of the same text."""
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() == expected_hash:
        return data
    canonical = data.replace(b"\r\n", b"\n")
    if canonical == data or hashlib.sha256(canonical).hexdigest() != expected_hash:
        raise ValueError(f"Unexpected frozen input digest: {path}")
    return canonical


def run(audit, reference_name, summary):
    parser = argparse.ArgumentParser(description=f"Verify {reference_name} from the archived main runs.")
    parser.add_argument("source", type=Path, help="original main_runs.jsonl")
    parser.add_argument("--check", action="store_true", help="compare the full report to its saved reference")
    args = parser.parse_args()
    try:
        result = audit(args.source)
        output = json.dumps(result, indent=2)
        if args.check:
            reference = Path(__file__).with_name(reference_name)
            expected = json.loads(reference.read_bytes())
            # The path supplied by the reader may use a different basename.
            if "source_filename" in expected:
                expected["source_filename"] = args.source.name
            if json.loads(output) != expected:
                parser.exit(1, f"FAIL: report differs from {reference_name}\n")
            print(f"PASS: {summary(result)}")
        else:
            print(output)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"FAIL: {exc}\n")
