# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6"]
# ///
"""Read answers an upstream intake already collected, from <workdir>/factory-inputs.json.

    uv run <skill>/scripts/factory_inputs.py --workdir <workdir>

Module 00 treats the returned inputs as answers the user already gave: it confirms them instead of asking again,
and still runs every check on them. Only this skill's inputs (ucs.yaml inputs.required and inputs.optional) are
returned, exactly as given. A missing file returns found=false; a file that isn't usable is reported in warnings
and otherwise ignored. The script never fails and never changes the file.
"""

import argparse
import json
import sys
from pathlib import Path

import yaml

FILE = "factory-inputs.json"
SKILL_DIR = Path(__file__).resolve().parent.parent


def read_factory_inputs(workdir: Path, skill_dir: Path = SKILL_DIR) -> dict:
    out = {"found": False, "factory": None, "inputs": {}, "ignored": [], "warnings": []}
    path = Path(workdir) / FILE
    if not path.is_file():
        return out
    out["found"] = True
    try:
        data = json.loads(path.read_text())
    except (json.JSONDecodeError, UnicodeDecodeError):
        data = None
    if not isinstance(data, dict):
        out["warnings"].append(f"{FILE} is not a JSON object; ignoring it")
        return out
    ucs = yaml.safe_load((skill_dir / "ucs.yaml").read_text())
    name = ucs["name"]
    if data.get("skill") != name:
        out["warnings"].append(f"{FILE} is for {data.get('skill') or 'no named skill'}, not {name}; ignoring it")
        return out
    factory = data.get("factory")
    if isinstance(factory, dict):
        out["factory"] = factory
    elif factory is not None:
        out["warnings"].append(f"{FILE}: factory is not an object; ignoring it")
    known = set(ucs["inputs"].get("required") or []) | set(ucs["inputs"].get("optional") or [])
    inputs = data.get("inputs")
    if not isinstance(inputs, dict):
        out["warnings"].append(f"{FILE}: inputs is not an object; ignoring them")
        return out
    for key, value in inputs.items():
        if key in known:
            out["inputs"][key] = value
        else:
            out["ignored"].append({"key": key, "reason": f"not an input of {name}"})
    return out


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--workdir", type=Path, required=True)
    print(json.dumps(read_factory_inputs(p.parse_args().workdir), indent=2))


if __name__ == "__main__":
    sys.exit(main())
