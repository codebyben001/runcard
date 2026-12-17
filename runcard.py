#!/usr/bin/env python3
"""Check a bounded JSON fixture without executing anything from it."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys

STAGES = ["spec", "handoff", "verify", "review"]
MAX_BYTES = 64 * 1024
IDENT = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}\Z")
PATH = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.\-/]{0,254}\Z")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def strict_pairs(entries):
    out = {}
    for key, value in entries:
        require(key not in out, "duplicate JSON key")
        out[key] = value
    return out


def reject_constant(_):
    raise ValueError("nonfinite JSON value")


def read_json(path):
    require(path.is_file() and not path.is_symlink(), "not a regular input file")
    with path.open("rb") as file:
        raw = file.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES, "input exceeds 64 KiB")
    obj = json.loads(raw, object_pairs_hook=strict_pairs, parse_constant=reject_constant)
    require(isinstance(obj, dict), "expected a JSON object")
    return obj, hashlib.sha256(raw).hexdigest()


def identifier(s):
    return isinstance(s, str) and bool(IDENT.fullmatch(s))


def candidate_path(root, name):
    require(isinstance(name, str) and PATH.fullmatch(name), "invalid candidate path")
    path = PurePosixPath(name)
    require(str(path) == name and not any(p in (".", "..") for p in path.parts)
            and path.suffix == ".json", "only normalized relative JSON paths are supported")
    candidate = root
    for part in path.parts:
        candidate /= part
        require(not candidate.is_symlink(), "symlink in candidate path")
    require(candidate.is_relative_to(root), "candidate path escapes root")
    return candidate


def inspect(recipe_path, root, attempt):
    recipe, recipe_digest = read_json(recipe_path)
    require(set(recipe) == {"version", "id", "spec", "stages", "allowed_paths", "max_attempts", "cases"}, "unsupported recipe keys")
    require(type(recipe["version"]) is int and recipe["version"] == 1, "unsupported recipe version")
    require(identifier(recipe["id"]), "invalid recipe id")
    require(isinstance(recipe["spec"], str) and 0 < len(recipe["spec"].strip()) <= 1024, "invalid spec")
    require(recipe["stages"] == STAGES, "unsupported stages")
    limit = recipe["max_attempts"]
    require(type(limit) is int and 1 <= limit <= 3, "max_attempts must be between 1 and 3")
    require(1 <= attempt <= limit, "attempt exceeds recipe budget")
    paths = recipe["allowed_paths"]
    require(isinstance(paths, list) and 1 <= len(paths) <= 8 and all(isinstance(p, str) for p in paths), "invalid allowed paths")
    require(len(set(paths)) == len(paths), "duplicate allowed path")
    require(root.is_dir(), "candidate root is not a directory")
    root = root.resolve()
    files = {path: candidate_path(root, path) for path in paths}
    cases = recipe["cases"]
    require(isinstance(cases, list) and 1 <= len(cases) <= 24, "invalid cases")
    seen = set()
    for case in cases:
        require(isinstance(case, dict) and set(case) == {"id", "check", "path", "field", "expected"}, "invalid case object")
        require(identifier(case["id"]) and case["id"] not in seen, "invalid or duplicate case id")
        seen.add(case["id"])
        require(case["check"] == "json_field_equals", "unsupported check")
        require(isinstance(case["path"], str) and case["path"] in files, "case outside allowlist")
        require(identifier(case["field"]) and isinstance(case["expected"], str) and len(case["expected"]) <= 256, "invalid field or expectation")
    results = []
    observed = {}
    for case in cases:
        case_path = case["path"]
        if case_path not in observed:
            observed[case_path] = read_json(files[case_path])
        value = observed[case_path][0].get(case["field"])
        match = isinstance(value, str) and value == case["expected"]
        results.append({"id": case["id"], "status": "pass" if match else "fail", "path": case_path, "field": case["field"],
                        "reason": "field_matched" if match else "field_mismatch"})
    failed = any(r["status"] == "fail" for r in results)
    status = "stopped" if failed and attempt == limit else "fail" if failed else "pass"
    artifact = {"schema": 1, "recipe_id": recipe["id"], "recipe_sha256": recipe_digest,
                "candidate_sha256": {name: data[1] for name, data in observed.items()},
                "attempt": attempt, "max_attempts": limit, "status": status, "cases": results,
                "handoff": {"spec": recipe["spec"], "allowed_paths": paths, "case_ids": [r["id"] for r in results]},
                "decision": {"next": {"pass": "human_review", "fail": "rework", "stopped": "stop"}[status],
                             "merge_authorized": False}}
    return artifact, {"pass": 0, "fail": 1, "stopped": 2}[status]


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog=(
        "Workflow cards (v2): init, validate, plan, handoff, verify. "
        "Run runcard.py COMMAND --help for workflow options."))
    parser.add_argument("--recipe", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--attempt", type=int, default=1)
    args = parser.parse_args()
    try:
        artifact, code = inspect(args.recipe, args.root, args.attempt)
    except (OSError, ValueError, UnicodeError, RecursionError):
        artifact = {"schema": 1, "status": "stopped",
                    "reason": "invalid_recipe_or_candidate",
                    "decision": {"next": "stop", "merge_authorized": False}}
        code = 2
    print(json.dumps(artifact, indent=2, sort_keys=True))
    return code


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in {"init", "validate", "plan", "handoff", "verify"}:
        from runcard_workflow import main as workflow_main
        sys.exit(workflow_main(sys.argv[1:]))
    sys.exit(main())
