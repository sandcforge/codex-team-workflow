#!/usr/bin/env python3
"""Check distributable Skills/templates, not an adopting project's live state.

Standard-library only. The host skill-creator validator remains the authoritative
frontmatter check; this script checks this bundle's scalar metadata and links.
"""

import argparse
import json
import re
from pathlib import Path, PurePosixPath


class InvalidBundle(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise InvalidBundle(message)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def inside(base, relative, *, exists=False):
    require(isinstance(relative, str) and bool(relative), "Empty or non-string path")
    path = PurePosixPath(relative)
    require(not path.is_absolute() and ".." not in path.parts
            and "\\" not in relative and ":" not in relative,
            f"Unsafe relative path: {relative}")
    resolved = (base / relative).resolve()
    require(resolved.is_relative_to(base.resolve()), f"Path escapes root: {relative}")
    if exists:
        require(resolved.is_file(), f"Missing file: {resolved}")
    return resolved


def exact_keys(value, keys, label):
    require(isinstance(value, dict) and set(value) == set(keys),
            f"Unexpected or missing fields in {label}")


def validate(root):
    root = root.resolve()
    version = (root / "VERSION").read_text(encoding="utf-8").strip()
    require(re.fullmatch(r"\d+\.\d+\.\d+", version), "Invalid bundle version")
    core = root / "skills/team-workflow"
    template = core / "assets/project-template"
    config = read_json(template / "coordination/TEAM_CONFIG.json")
    exact_keys(config, ["schema_version", "template_version", "workflow_version",
                       "project", "preferences", "roles", "rules", "records"], "config")
    require(type(config["schema_version"]) is int and config["schema_version"] == 1,
            "Unsupported template schema")
    require(config["template_version"] == config["workflow_version"] == version,
            "Template/bundle version mismatch")

    project = config["project"]
    exact_keys(project, ["name", "goal", "repository", "task_prefix", "output_language"], "project")
    require(all(project[key] is None for key in ("name", "goal", "output_language")),
            "Public project template must not contain project-specific defaults")
    inside(template, project["repository"])
    require(isinstance(project["task_prefix"], str) and project["task_prefix"], "Missing task prefix")
    preferences = config["preferences"]
    exact_keys(preferences, ["conversation_language", "report_detail"], "preferences")
    require(preferences["report_detail"] in ("concise", "normal", "detailed"), "Invalid report detail")
    require(isinstance(preferences["conversation_language"], str), "Invalid conversation language")

    skill_dirs = sorted((root / "skills").iterdir())
    require(skill_dirs, "No Skills found")
    names = set()
    for folder in skill_dirs:
        require(folder.is_dir() and not folder.is_symlink(), f"Invalid Skill directory: {folder}")
        text = (folder / "SKILL.md").read_text(encoding="utf-8")
        match = re.match(r"\A---\n(.*?)\n---\n", text, re.S)
        require(match is not None, f"Missing frontmatter: {folder.name}")
        header = match.group(1)
        name = re.search(r"^name: ([a-z0-9]+(?:-[a-z0-9]+)*)$", header, re.M)
        require(name is not None and name.group(1) == folder.name, f"Skill name mismatch: {folder.name}")
        require(re.search(r"^description: \S.+$", header, re.M), f"Missing scalar description: {folder.name}")
        require(re.search(r"^  version: " + re.escape(version) + r"$", header, re.M),
                f"Skill version mismatch: {folder.name}")
        names.add(folder.name)
    require("team-workflow" in names, "Missing shared workflow Skill")

    roles = config["roles"]
    require(isinstance(roles, dict) and bool(roles), "No roles configured")
    for role_id, role in roles.items():
        require(re.fullmatch(r"[a-z][a-z0-9-]*", role_id), f"Invalid role ID: {role_id}")
        exact_keys(role, ["enabled", "profile", "skill", "methods"], f"role {role_id}")
        require(type(role["enabled"]) is bool, f"Invalid enabled flag: {role_id}")
        inside(template, role["profile"], exists=True)
        require(role["skill"] is None or role["skill"] in names, f"Missing role Skill: {role_id}")
        require(isinstance(role["methods"], list), f"Invalid methods: {role_id}")
        for method in role["methods"]:
            require(isinstance(method, str) and re.fullmatch(r"[a-z][a-z0-9-]*", method), "Invalid method ID")
            inside(core / "references/methods", method + ".md", exists=True)

    records = config["records"]
    exact_keys(records, ["registry", "authorization", "task_index", "task_root"], "records")
    for key, field in (("registry", "sessions"), ("authorization", "grants"), ("task_index", "tasks")):
        record = read_json(inside(template, records[key], exists=True))
        require(record == {"schema_version": 1, field: []}, f"Nonempty or invalid public {key} template")
    inside(template, records["task_root"])
    exact_keys(config["rules"], ["project", "development", "release"], "rules")
    for group in config["rules"].values():
        require(isinstance(group, list), "Rule paths must be lists")
        for relative in group:
            if relative == "AGENTS.md":
                require((core / "assets/entrypoints/AGENTS.fragment.md").is_file(), "Missing project entry fragment")
            else:
                inside(template, relative, exists=True)

    task = read_json(core / "assets/task-template.json")
    require(task["schema_version"] == 1 and task["revision"] == 1 and task["status"] == "planned",
            "Invalid initial task state")
    for field in ("task_id", "parent_task_id", "owner_role", "objective", "updated_at"):
        require(task[field] is None, f"Task template contains actual {field}")
    for field in ("depends_on", "acceptance", "completed", "remaining", "blockers", "deliverables",
                  "evidence", "authorization_refs", "reports", "history"):
        require(task[field] == [], f"Task template contains actual {field}")
    require(task["scope"] == {"in": [], "out": []}, "Task scope must be empty")

    link_count = 0
    for path in root.rglob("*"):
        if ".git" in path.relative_to(root).parts:
            continue
        require(not path.is_symlink(), f"Symlink in distribution: {path}")
        if path.suffix == ".json" and path.is_file():
            read_json(path)
        if path.suffix != ".md" or not path.is_file():
            continue
        for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
            if target.startswith(("https://", "http://", "#", "mailto:")):
                continue
            target = target.split("#", 1)[0]
            resolved = (path.parent / target).resolve()
            require(resolved.is_relative_to(root) and resolved.exists(),
                    f"Broken/local-outside link in {path.relative_to(root)}: {target}")
            link_count += 1
    return {"version": version, "skills": len(names), "roles": len(roles), "local_links": link_count}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        result = validate(args.root)
    except (InvalidBundle, OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"Bundle validation failed: {exc}\n")
    print("Bundle validation passed: " + json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
