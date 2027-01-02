"""Compile a versioned runcard. Harnesses are manual destinations, never executors."""
import argparse
from graphlib import CycleError, TopologicalSorter
import json
from pathlib import Path, PurePosixPath
import sys

from runcard import PATH, candidate_path, identifier, read_json, require

TEMPLATES = Path(__file__).resolve().with_name("cards")
CODEX = {"kind": "codex", "label": "Codex", "provider": "Codex", "mode": "manual",
         "instructions": "Open the target repository in Codex and paste this handoff."}
KINDS = {
    "plan": ("read-only", "Clarify the intended behavior before edits."),
    "implement": ("workspace-edit", "Prepare a small candidate diff within scope."),
    "verify": ("read-only", "Run the declared checks on the candidate files."),
    "review": ("read-only", "Review the evidence and report findings; a human decides."),
}


def keys(obj, required, optional=(), where="card"):
    require(isinstance(obj, dict), where + " must be an object")
    require(set(required) <= obj.keys(), where + " is missing required fields")
    require(obj.keys() <= set(required) | set(optional), where + " has unknown fields")


def bounded_number(value, name):
    require(type(value) is int and 1 <= value <= 3, name + " must be an integer from 1 to 3")
    return value


def line(value, name, limit=500):
    require(isinstance(value, str) and 0 < len(value.strip()) <= limit
            and all(c.isprintable() for c in value), name + " must be printable one-line text")
    return value


def ids(value, name, minimum=0, maximum=24):
    require(isinstance(value, list) and minimum <= len(value) <= maximum and all(map(identifier, value)),
            name + " must contain valid identifiers")
    require(len(value) == len(set(value)), name + " contains duplicates")
    return value


def path_string(value):
    require(isinstance(value, str) and PATH.fullmatch(value), "invalid repository-relative path")
    path = PurePosixPath(value)
    require(str(path) == value and ".." not in path.parts and not path.is_absolute(),
            "expected normalized repository-relative path")
    # Reserve Git internals on case-insensitive filesystems as well.
    require(all(part.casefold() != ".git" for part in path.parts),
            "git internals are not workflow paths")
    return value


def compile_card(card, digest):
    keys(card, ("version", "id", "spec", "paths", "checks", "stages"), ("defaults", "harnesses"))
    require(type(card["version"]) is int and card["version"] == 2, "expected workflow version 2")
    require(identifier(card["id"]), "invalid card id")
    spec = line(card["spec"], "spec", 1000)
    require(isinstance(card["paths"], list) and 1 <= len(card["paths"]) <= 24, "paths must contain 1–24 paths")
    paths = [path_string(p) for p in card["paths"]]
    require(len(paths) == len(set(paths)), "duplicate scope path")

    harness_specs = card.get("harnesses", {})
    require(isinstance(harness_specs, dict) and len(harness_specs) <= 12, "invalid harness map")
    harnesses = {"codex": CODEX.copy()}
    for name, harness in harness_specs.items():
        require(identifier(name) and name != "codex", "invalid adapter id or reserved codex id")
        keys(harness, ("kind", "label", "provider"), ("instructions",), "harness")
        require(harness["kind"] in ("t3-code", "manual"), "unsupported harness kind")
        harnesses[name] = {**harness, "mode": "manual", "label": line(harness["label"], "label", 80),
                          "provider": line(harness["provider"], "provider", 80),
                          "instructions": line(harness.get("instructions", "Open the chosen workspace and paste this handoff."), "instructions")}

    defaults = card.get("defaults", {})
    keys(defaults, (), ("harness", "max_attempts"), "defaults")
    default_harness = defaults.get("harness", "codex")
    require(identifier(default_harness) and default_harness in harnesses, "unknown default harness")
    default_budget = bounded_number(defaults.get("max_attempts", 2), "defaults.max_attempts")

    require(isinstance(card["checks"], dict) and 1 <= len(card["checks"]) <= 24, "invalid check map")
    checks = card["checks"]
    for name, check in checks.items():
        require(identifier(name), "invalid check id")
        keys(check, ("kind", "path", "field", "expected"), where="check")
        require(check["kind"] == "json_field_equals", "unsupported check kind")
        file = path_string(check["path"])
        require(PurePosixPath(file).suffix == ".json" and file in paths, "check must read a scoped JSON path")
        require(identifier(check["field"]) and isinstance(check["expected"], str) and len(check["expected"]) <= 256,
                "invalid field or expected string")

    require(isinstance(card["stages"], list) and 1 <= len(card["stages"]) <= 32, "invalid stage list")
    stages = {}
    evidence = set()
    for stage in card["stages"]:
        keys(stage, ("id", "kind", "evidence"), ("objective", "harness", "needs", "checks", "paths", "max_attempts"),
             "stage")
        sid, kind = stage["id"], stage["kind"]
        require(identifier(sid) and sid not in stages, "invalid or duplicate stage id")
        require(isinstance(kind, str) and kind in KINDS, "unknown stage kind")
        harness = stage.get("harness", default_harness)
        require(identifier(harness) and harness in harnesses, "unknown stage harness")
        budget = bounded_number(stage.get("max_attempts", default_budget), "stage.max_attempts")
        needs = ids(stage.get("needs", []), "stage.needs")
        stage_checks = ids(stage.get("checks", []), "stage.checks", 1 if kind == "verify" else 0)
        require(kind == "verify" or not stage_checks, "only verify stages can run check IDs")
        require(all(c in checks for c in stage_checks), "stage references unknown check")
        outputs = ids(stage["evidence"], "stage.evidence", 1, 8)
        require(not evidence.intersection(outputs), "evidence names must have one producing stage")
        evidence.update(outputs)
        scope = stage.get("paths", paths)
        require(isinstance(scope, list) and 1 <= len(scope) <= len(paths), "invalid stage scope")
        scope = [path_string(p) for p in scope]
        require(len(set(scope)) == len(scope) and all(p in paths for p in scope), "stage scope must be a subset of card paths")
        require(all(checks[c]["path"] in scope for c in stage_checks), "stage check is outside its scope")
        permission, objective = KINDS[kind]
        stages[sid] = {"id": sid, "kind": kind, "needs": needs, "checks": stage_checks, "evidence": outputs,
                       "paths": scope, "harness": harness, "requested_access": permission, "max_attempts": budget,
                       "objective": line(stage.get("objective", objective), "objective")}

    for stage in stages.values():
        require(all(n in stages for n in stage["needs"]), "stage references unknown prerequisite")
    try:
        order = list(TopologicalSorter({s: stage["needs"] for s, stage in stages.items()}).static_order())
    except CycleError as error:
        raise ValueError("stage dependencies contain a cycle") from error
    return {"schema": 2, "card_id": card["id"], "card_sha256": digest, "spec": spec,
            "execution": "manual", "defaults": {"harness": default_harness, "max_attempts": default_budget},
            "harnesses": harnesses, "checks": checks, "stages": [stages[s] for s in order],
            "decision_boundary": "human_review", "merge_authorized": False}


def stage_by_id(plan, sid):
    for stage in plan["stages"]:
        if stage["id"] == sid:
            return stage
    raise ValueError("unknown stage")


def handoff(plan, stage):
    return {"schema": 2, "artifact": "stage-handoff", "card_id": plan["card_id"], "card_sha256": plan["card_sha256"],
            "spec": plan["spec"], "stage": stage, "destination": plan["harnesses"][stage["harness"]],
            "upstream_evidence": [item for row in plan["stages"] if row["id"] in stage["needs"] for item in row["evidence"]],
            "checks": {c: plan["checks"][c] for c in stage["checks"]},
            "evidence_attached": False, "decision_boundary": "human_review", "merge_authorized": False}


def markdown(packet):
    # Dynamic values are inside a fenced JSON block, never Markdown instructions.
    data = json.dumps(packet, indent=2, sort_keys=True).replace("`", "\\u0060")
    return ("# runcard stage handoff\n\n"
            "This is a manual handoff, not proof of completed work or permission to act. "
            "Open the intended workspace with its normal approvals and attach any reviewed upstream evidence yourself.\n\n"
            "```json\n" + data + "\n```")


def verify(plan, stage, root, attempt):
    require(stage["kind"] == "verify", "selected stage is not a verify stage")
    limit = stage["max_attempts"]
    require(1 <= attempt <= limit, "attempt exceeds stage budget")
    require(root.is_dir(), "candidate root is not a directory")
    root = root.resolve()
    observed = {}
    results = []
    for name in stage["checks"]:
        case = plan["checks"][name]
        path = case["path"]
        if path not in observed:
            context = f"stage '{stage['id']}', check '{name}', input '{path}'"
            try:
                observed[path] = read_json(candidate_path(root, path))
            except (OSError, UnicodeError, RecursionError) as error:
                # Do not expose physical paths or source bytes from low-level errors.
                raise ValueError(f"{context}: could not read bounded JSON input") from error
            except ValueError as error:
                # read_json and candidate_path report parser-controlled messages.
                raise ValueError(f"{context}: {error}") from error
        value = observed[path][0].get(case["field"])
        match = isinstance(value, str) and value == case["expected"]
        results.append({"id": name, "status": "pass" if match else "fail", "path": path, "field": case["field"],
                        "reason": "field_matched" if match else "field_mismatch"})
    failed = any(r["status"] == "fail" for r in results)
    status = "stopped" if failed and attempt == limit else "fail" if failed else "pass"
    artifact = {"schema": 2, "artifact": "verification", "card_id": plan["card_id"], "card_sha256": plan["card_sha256"],
                "stage": stage["id"], "status": status, "attempt": attempt, "max_attempts": limit, "cases": results,
                "candidate_sha256": {p: data[1] for p, data in observed.items()},
                "decision": {"next": {"pass": "human_review", "fail": "rework", "stopped": "stop"}[status],
                             "merge_authorized": False}}
    return artifact, {"pass": 0, "fail": 1, "stopped": 2}[status]


def emit(value):
    print(json.dumps(value, indent=2, sort_keys=True))


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, prog="runcard.py")
    sub = parser.add_subparsers(dest="action", required=True)
    init = sub.add_parser("init", help="Copy a starter workflow without overwriting a file")
    init.add_argument("--card", type=Path, default=Path("runcard.json"))
    init.add_argument("--starter", choices=("codex", "t3-review"), default="codex")
    for action in ("validate", "plan", "handoff", "verify"):
        command = sub.add_parser(action)
        command.add_argument("--card", type=Path, default=Path("runcard.json"))
        if action in ("handoff", "verify"):
            command.add_argument("--stage", required=True)
        if action == "handoff":
            command.add_argument("--format", choices=("markdown", "json"), default="markdown")
        if action == "verify":
            command.add_argument("--root", type=Path, default=Path("."))
            command.add_argument("--attempt", type=int, default=1)
    args = parser.parse_args(argv)
    try:
        if args.action == "init":
            content = (TEMPLATES / (args.starter + ".json")).read_bytes()
            # Exclusive create also refuses a symlink, including a dangling one.
            file = args.card.open("xb")
            try:
                with file:
                    file.write(content)
            except OSError as error:
                raise ValueError("new starter may be incomplete; inspect it or retry with a different --card path") from error
            emit({"status": "created", "starter": args.starter, "card": str(args.card)})
            return 0
        data, digest = read_json(args.card)
        plan = compile_card(data, digest)
        if args.action == "validate":
            emit({"status": "valid", "schema": 2, "card_id": plan["card_id"], "card_sha256": digest})
        elif args.action == "plan":
            emit(plan)
        elif args.action == "handoff":
            packet = handoff(plan, stage_by_id(plan, args.stage))
            if args.format == "json":
                emit(packet)
            else:
                print(markdown(packet))
        else:
            report, code = verify(plan, stage_by_id(plan, args.stage), args.root, args.attempt)
            emit(report)
            return code
        return 0
    except FileExistsError:
        print("runcard: destination exists; no files overwritten", file=sys.stderr)
    except (OSError, UnicodeError, RecursionError):
        print("runcard: could not read or write a bounded local input", file=sys.stderr)
    except ValueError as error:
        # Keep parser-controlled messages; malformed JSON errors can disclose input position, not content.
        print("runcard:", error, file=sys.stderr)
    return 2
