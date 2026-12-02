#!/usr/bin/env python3
"""Project-scoped context, tasks, recoverable state and reviewed memory (POSIX).

This CLI does not spawn agents, authorize external actions or sandbox processes.
"""
import argparse
from contextlib import contextmanager
import copy
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import tempfile
import uuid

VERSION = "0.2.1"
SUPPORTED_PROJECT_VERSIONS = ("0.2.0", "0.2.1")
SCHEMA = 2
CORE = Path(__file__).resolve().parents[1]
CONFIG = "coordination/TEAM_CONFIG.json"
META = "coordination/PROJECT_STATE.json"
JOURNAL = "coordination/.transaction.json"
LOCK = "coordination/.write.lock"
MAX_CONTEXT = 250_000
MAX_FILE = 80_000


class TeamError(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise TeamError(message)


def now():
    return datetime.now(timezone.utc).isoformat()


def encoded(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def identifier(value):
    require(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", value),
            "Invalid identifier")
    return value


def safe(root, relative):
    require(isinstance(relative, str) and relative and "\\" not in relative and ":" not in relative,
            "Expected a project-relative path")
    rel = PurePosixPath(relative)
    require(not rel.is_absolute() and ".." not in rel.parts, "Path leaves project")
    current = root
    for part in rel.parts:
        current = current / part
        require(not current.is_symlink(), "Symlinks are not accepted in managed paths")
    require(current.resolve().is_relative_to(root.resolve()), "Path leaves project")
    return current


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def hash_file(path):
    return digest(path.read_bytes()) if path.is_file() else None


def atomic(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".team-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        parent_fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(parent_fd)
        finally:
            os.close(parent_fd)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def within(path, prefix):
    return path == prefix or path.startswith(prefix.rstrip("/") + "/")


class Project:
    def __init__(self, root):
        self.root = Path(root).absolute()
        require(not self.root.is_symlink(), "Project root cannot be a symlink")
        require(self.root.resolve() == self.root, "Use the canonical project root")

    def path(self, rel):
        return safe(self.root, rel)

    @contextmanager
    def locked(self, *, create=False):
        require(create or self.path(CONFIG).is_file() or self.path(JOURNAL).is_file(),
                "Project not initialized")
        lock_path = self.path(LOCK)
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        with lock_path.open("a+") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise TeamError("Project writer busy; reread before retrying") from exc
            try:
                self.recover()
                yield
            finally:
                fcntl.flock(lock, fcntl.LOCK_UN)

    def recover(self):
        journal = self.path(JOURNAL)
        if not journal.exists():
            return
        data = read_json(journal)
        require(data.get("root") == str(self.root), "Transaction belongs to another root")
        for entry in data["writes"]:
            path = self.path(entry["path"])
            require(hash_file(path) in (entry["before"], digest(entry["text"].encode())),
                    "Interrupted transaction conflicts with newer file; preserve journal for review")
        for entry in data["writes"]:
            path = self.path(entry["path"])
            if hash_file(path) != digest(entry["text"].encode()):
                atomic(path, entry["text"])
        journal.unlink()

    def transaction(self, writes):
        entries = []
        for rel, text in writes.items():
            path = self.path(rel)
            require(not path.exists() or path.is_file(), "Output path is not a file")
            entries.append({"path": rel, "before": hash_file(path), "text": text})
        atomic(self.path(JOURNAL), encoded({"root": str(self.root), "writes": entries}))
        self.recover()

    def config(self):
        c = read_json(self.path(CONFIG))
        require(set(c) == {"schema_version", "template_version", "workflow_version", "project",
                           "preferences", "roles", "rules", "runtime"}, "Unknown/missing config fields")
        require(c["schema_version"] == SCHEMA and c["workflow_version"] in SUPPORTED_PROJECT_VERSIONS,
                "Unsupported project version; no automatic migration")
        require(set(c["project"]) == {"id", "name", "goal", "repository", "task_prefix", "output_language"},
                "Invalid project fields")
        for key in ("id", "name", "goal", "output_language"):
            require(isinstance(c["project"][key], str) and c["project"][key].strip(), "Project setup incomplete")
        self.path(c["project"]["repository"])
        require(c["runtime"] == {"mode": "subagents", "inherit_history": False,
                                  "memory": "disabled", "state_writer": "gm"}, "Unsupported runtime policy")
        require(isinstance(c["roles"], dict) and c["roles"], "No roles")
        for role_id, role in c["roles"].items():
            require(re.fullmatch(r"[a-z][a-z0-9-]*", role_id), "Invalid role ID")
            require(set(role) == {"enabled", "profile", "context", "skill", "methods"}, "Invalid role fields")
            require(type(role["enabled"]) is bool, "Invalid role enabled flag")
            for field in ("profile", "context"):
                require(self.path(role[field]).is_file(), "Missing role " + field)
            require(role["skill"] is None or re.fullmatch(r"[a-z][a-z0-9-]*", role["skill"]), "Invalid Skill name")
            if role["skill"]:
                require((CORE.parent / role["skill"] / "SKILL.md").is_file(), "Missing sibling Skill")
            require(isinstance(role["methods"], list), "Methods must be a list")
            for method in role["methods"]:
                require(isinstance(method, str) and re.fullmatch(r"[a-z][a-z0-9-]*", method), "Invalid method")
                require((CORE / "references/methods" / (method + ".md")).is_file(), "Missing method")
        require(set(c["rules"]) == {"project", "development", "release"}, "Invalid rule groups")
        for group in c["rules"].values():
            require(isinstance(group, list), "Rules must be lists")
            for rel in group:
                require(self.path(rel).is_file(), "Missing rule file")
        user = self.path("coordination/TEAM_CONFIG.user.json")
        if user.exists():
            overrides = read_json(user)
            require(set(overrides) == {"preferences"} and isinstance(overrides["preferences"], dict),
                    "Personal configuration may only contain preferences")
            require(set(overrides["preferences"]) <= {"conversation_language", "report_detail"},
                    "Personal configuration cannot change permissions or identity")
            c["preferences"].update(overrides["preferences"])
        require(set(c["preferences"]) == {"conversation_language", "report_detail"}, "Invalid preferences")
        require(isinstance(c["preferences"]["conversation_language"], str) and
                c["preferences"]["report_detail"] in ("concise", "normal", "detailed"), "Invalid preferences")
        meta = read_json(self.path(META))
        require(meta["project_id"] == c["project"]["id"], "Project identity mismatch")
        return c

    def meta(self):
        return read_json(self.path(META))

    def task_rel(self, task):
        return "coordination/tasks/" + identifier(task) + "/CURRENT_STATE.json"

    def task(self, task):
        t = read_json(self.path(self.task_rel(task)))
        require(t["project_id"] == self.config()["project"]["id"] and t["task_id"] == task,
                "Task belongs to another project or ID")
        return t

    def save_task(self, t, action, extra=None):
        t["revision"] += 1
        t["updated_at"] = now()
        t["history"].append({"revision": t["revision"], "at": t["updated_at"], "action": action})
        writes = dict(extra or {})
        writes[self.task_rel(t["task_id"])] = encoded(t)
        self.transaction(writes)
        return t

    def expected(self, task, revision):
        require(task["revision"] == revision, "Task revision conflict; reread state")

    def validate_write_paths(self, paths, config):
        protected = ["team/PROJECT.md", "team/DECISIONS.md", CONFIG, META, "AGENTS.md"]
        for role in config["roles"].values():
            protected.extend([role["profile"], role["context"]])
        for group in config["rules"].values():
            protected.extend(group)
        for rel in paths:
            self.path(rel)
            first = PurePosixPath(rel).parts[0] if PurePosixPath(rel).parts else ""
            require(first not in ("", "team", "coordination", ".codex", ".git", "AGENTS.md"),
                    "Workers cannot own shared instructions/state")
            require(not any(within(p, rel) or within(rel, p) for p in protected),
                    "Write scope overlaps configured shared context or rules")

    def init(self, name, goal, language, apply=False):
        require(name.strip() and goal.strip() and language.strip(), "Name, goal and language are required")
        if self.path(JOURNAL).exists():
            require(apply, "Interrupted initialization; use --apply to reconcile its saved transaction")
            with self.locked(create=True):
                pass
            return self.init(name, goal, language, apply)
        if self.path(CONFIG).exists() and not self.path(JOURNAL).exists():
            c = self.config()
            require((c["project"]["name"], c["project"]["goal"], c["project"]["output_language"]) ==
                    (name, goal, language), "Existing project differs; refusing to reset")
            return {"status": "already_initialized", "project_id": c["project"]["id"]}
        template = CORE / "assets/project-template"
        writes = {str(p.relative_to(template)): p.read_text(encoding="utf-8")
                  for p in template.rglob("*") if p.is_file()}
        c = json.loads(writes[CONFIG])
        c["project"].update(id=str(uuid.uuid4()), name=name, goal=goal, output_language=language)
        writes[CONFIG] = encoded(c)
        writes[META] = encoded({"schema_version": SCHEMA, "project_id": c["project"]["id"],
                               "context_revision": 1, "applied_memory": [], "updated_at": now()})
        writes["team/PROJECT.md"] = "# " + name + "\n\n目标：" + goal + "\n\n输出语言：" + language + "\n"
        for target, fragment, marker in [
            ("AGENTS.md", "AGENTS.fragment.md", "<!-- team-workflow:v0.2 -->"),
            (".gitignore", "gitignore.fragment", "# team-workflow:v0.2")]:
            path = self.path(target)
            before = path.read_text(encoding="utf-8") if path.is_file() else ""
            require(marker not in before, "Existing incomplete team entry; review before initializing")
            writes[target] = before.rstrip() + "\n\n" + marker + "\n" + (CORE / "assets/entrypoints" / fragment).read_text()
        for rel in writes:
            if rel not in ("AGENTS.md", ".gitignore"):
                require(not self.path(rel).exists(), "Initialization would overwrite " + rel)
        if not apply:
            return {"status": "preview", "files": sorted(writes)}
        with self.locked(create=True):
            if self.path(CONFIG).exists():
                c = self.config()
                require((c["project"]["name"], c["project"]["goal"], c["project"]["output_language"]) ==
                        (name, goal, language), "Existing project differs")
                return {"status": "already_initialized", "project_id": c["project"]["id"]}
            # Recheck collisions while holding the lock.
            for rel in writes:
                if rel not in ("AGENTS.md", ".gitignore"):
                    require(not self.path(rel).exists(), "Initialization collision: " + rel)
            self.transaction(writes)
            self.config()
            return {"status": "initialized", "project_id": c["project"]["id"]}

    def create(self, task, role, objective, acceptance, inputs=(), write_paths=(), dependencies=()):
        with self.locked():
            c = self.config()
            require(role in c["roles"] and c["roles"][role]["enabled"], "Role is not enabled")
            require(objective.strip() and acceptance and all(x.strip() for x in acceptance), "Task needs objective and acceptance")
            require(not self.path(self.task_rel(task)).exists(), "Task already exists")
            for dep in dependencies:
                require(dep != task, "Task cannot depend on itself")
                self.task(dep)
            for rel in inputs:
                require(self.path(rel).is_file(), "Missing task input")
            self.validate_write_paths(write_paths, c)
            t = {"schema_version": SCHEMA, "project_id": c["project"]["id"], "task_id": task,
                 "owner_role": role, "objective": objective, "acceptance": list(acceptance),
                 "inputs": list(inputs), "write_paths": list(write_paths), "depends_on": list(dependencies),
                 "revision": 1, "status": "planned", "active_run": None, "runs": [], "history": [], "updated_at": now()}
            brief = "# " + task + "\n\n" + objective + "\n\n## Acceptance\n" + "\n".join("- " + x for x in acceptance) + "\n"
            self.transaction({self.task_rel(task): encoded(t),
                              "coordination/tasks/" + task + "/BRIEF.md": brief})
            return t

    def updates(self, t):
        records = []
        for entry in t.get("updates", []):
            expected_path = "coordination/tasks/" + t["task_id"] + "/updates/" + identifier(entry["update_id"]) + ".json"
            require(entry["path"] == expected_path, "Task update path mismatch")
            path = self.path(entry["path"])
            require(path.is_file() and hash_file(path) == entry["sha256"], "Task update was changed or removed")
            record = read_json(path)
            require(record["project_id"] == t["project_id"] and record["task_id"] == t["task_id"] and
                    record["update_id"] == entry["update_id"], "Task update identity mismatch")
            records.append(record)
        return records

    def update_task(self, task, revision, message, inputs=(), acceptance=()):
        require(isinstance(message, str) and message.strip(), "Task update needs the user's message")
        require(all(isinstance(x, str) and x.strip() for x in acceptance), "Empty additional acceptance")
        with self.locked():
            t = self.task(task)
            self.expected(t, revision)
            require(t["status"] not in ("completed", "cancelled"),
                    "Closed task: create a linked follow-up task and add the information there; preserve the original acceptance")
            pack = self.context(t["owner_role"], t)
            new_inputs = list(dict.fromkeys(inputs))
            total = sum(len(f["content"].encode()) for f in pack["files"])
            existing = {f["path"] for f in pack["files"]}
            for rel in new_inputs:
                path = self.path(rel)
                require(path.is_file(), "Missing task update input")
                data = path.read_bytes()
                require(len(data) <= MAX_FILE, "Task update input too large")
                data.decode("utf-8")
                if rel not in existing:
                    total += len(data)
            update_id = "U" + str(len(t.get("updates", [])) + 1).zfill(4)
            record = {"project_id": t["project_id"], "task_id": task, "update_id": update_id,
                      "at": now(), "task_revision": revision + 1, "message": message,
                      "inputs": new_inputs, "acceptance": list(acceptance)}
            content = encoded(record)
            require(len(content.encode()) <= MAX_FILE, "Task update too large; use a smaller message or input")
            require(total + len(content.encode()) <= MAX_CONTEXT, "Task update exceeds context budget")
            rel = "coordination/tasks/" + task + "/updates/" + update_id + ".json"
            require(not self.path(rel).exists(), "Task update already exists; do not overwrite")
            t.setdefault("updates", []).append({"update_id": update_id, "path": rel,
                                                 "sha256": digest(content.encode())})
            self.save_task(t, "user information added " + update_id, {rel: content})
            return {"task_id": task, "revision": t["revision"], "update": t["updates"][-1],
                    "active_run": t["active_run"],
                    "next_action": "reconcile_task_update" if t["active_run"] else "start_with_updates"}

    def check_updates(self, t, pack):
        self.updates(t)
        require(pack.get("updates", []) == t.get("updates", []),
                "Task has new information; retain checkpoint, reconcile the worker and start with updated input")

    def context(self, role, task=None):
        c = self.config()
        require(role in c["roles"] and c["roles"][role]["enabled"], "Role is not enabled")
        r = c["roles"][role]
        paths = [CONFIG, "team/PROJECT.md", "team/DECISIONS.md", r["profile"], r["context"],
                 "coordination/TEAM_AUTHORIZATION.json"] + c["rules"]["project"]
        if role == "cto":
            paths += c["rules"]["development"] + c["rules"]["release"]
        if task:
            paths += ["coordination/tasks/" + task["task_id"] + "/BRIEF.md"] + task["inputs"]
            for entry, record in zip(task.get("updates", []), self.updates(task)):
                paths += [entry["path"]] + record["inputs"]
            for previous in task["runs"]:
                for filename in ("CHECKPOINT.md", "RESULT.json"):
                    rel = previous["directory"] + "/" + filename
                    if self.path(rel).is_file():
                        paths.append(rel)
        files, total = [], 0
        for rel in dict.fromkeys(paths):
            data = self.path(rel).read_bytes()
            require(len(data) <= MAX_FILE, "Context file too large; select a smaller source: " + rel)
            total += len(data)
            require(total <= MAX_CONTEXT, "Context too large; narrow task inputs")
            files.append({"path": rel, "sha256": digest(data), "content": data.decode("utf-8"),
                          "mutable": bool(task and any(within(rel, p) for p in task["write_paths"]))})
        return {"schema_version": SCHEMA, "project_id": c["project"]["id"], "project_root": str(self.root),
                "role": role, "context_revision": self.meta()["context_revision"], "files": files,
                "preferences": c["preferences"], "skill": str(CORE.parent / (r["skill"] or "team-workflow") / "SKILL.md"),
                "history_policy": "fresh; no parent transcript", "memory_policy": "disabled; verify in host"}

    def start(self, task, revision):
        with self.locked():
            t = self.task(task)
            self.expected(t, revision)
            require(t["active_run"] is None and t["status"] in ("planned", "interrupted", "blocked"),
                    "Task cannot be started; inspect existing run/results")
            for dep in t["depends_on"]:
                require(self.task(dep)["status"] == "completed", "Dependency not completed")
            self.validate_write_paths(t["write_paths"], self.config())
            pack = self.context(t["owner_role"], t)
            updates = self.updates(t)
            run = "run-" + uuid.uuid4().hex[:16]
            directory = "coordination/tasks/" + task + "/runs/" + run
            pack.update(task_id=task, run_id=run, task_revision=revision + 1, objective=t["objective"],
                        acceptance=t["acceptance"] + [a for u in updates for a in u["acceptance"]],
                        task_inputs=list(dict.fromkeys(t["inputs"] + [p for u in updates for p in u["inputs"]])),
                        updates=copy.deepcopy(t.get("updates", [])), output_dir=directory,
                        write_paths=[directory] + t["write_paths"])
            pack["task_contract"] = {k: t[k] for k in
                                     ("owner_role", "objective", "acceptance", "inputs", "write_paths", "depends_on")}
            pack["previous_runs"] = copy.deepcopy(t["runs"])
            r = {"run_id": run, "directory": directory, "dispatch": "prepared", "agent_id": None,
                 "input_sha256": digest(encoded(pack).encode()), "accepted": False}
            t["runs"].append(r)
            t["active_run"] = run
            t["status"] = "in_progress"
            intro = ("# Fresh task input\n\nRead the Skill at `" + pack["skill"] + "` and sibling workflow references.\n"
                     "Use only this project's context. Do not load parent chat history or another project's files.\n"
                     "Check the run before work and at checkpoints/before external actions. Read INPUT.json for identity, versions, allowed writes, user updates and source snapshots.\n"
                     "If new user information is reported, retain your checkpoint and contact GM; do not silently continue using the old input.\n"
                     "Directly author deliverables and CHECKPOINT.md only in assigned paths. Submit via the local CLI, whose receipt/lock/transaction metadata is allowed.\n"
                     "Do not update shared context/state or spawn more agents. External actions require actual authorization.\n\n")
            markdown = intro + encoded(pack)
            r["input_markdown_sha256"] = digest(markdown.encode())
            self.save_task(t, "prepared " + run, {directory + "/INPUT.json": encoded(pack),
                                                  directory + "/INPUT.md": markdown})
            return {"task": t, "run": r, "input": str(self.path(directory + "/INPUT.md"))}

    def run(self, task, run):
        t = self.task(task)
        matches = [r for r in t["runs"] if r["run_id"] == run]
        require(len(matches) == 1, "Unknown run")
        r = matches[0]
        path = self.path(r["directory"] + "/INPUT.json")
        require(hash_file(path) == r["input_sha256"], "Task input snapshot was modified")
        require(hash_file(self.path(r["directory"] + "/INPUT.md")) == r["input_markdown_sha256"],
                "Task Markdown input snapshot was modified")
        pack = read_json(path)
        require(pack["project_id"] == t["project_id"] and pack["project_root"] == str(self.root), "Run identity mismatch")
        require(pack["task_contract"] == {k: t[k] for k in pack["task_contract"]},
                "Task contract changed during execution; reconcile its scope explicitly")
        return t, r, pack

    def check_snapshot(self, pack):
        require(pack["context_revision"] == self.meta()["context_revision"], "Context changed; reconcile before continuing")
        for f in pack["files"]:
            if not f["mutable"]:
                require(hash_file(self.path(f["path"])) == f["sha256"], "Input changed: " + f["path"])

    def check_run(self, task, run):
        with self.locked():
            t, r, pack = self.run(task, run)
            require(t["active_run"] == run and not r["accepted"], "Run is no longer active")
            self.check_updates(t, pack)
            self.check_snapshot(pack)
            return {"status": "valid", "project_id": t["project_id"], "run_id": run, "write_paths": pack["write_paths"]}

    def dispatch(self, task, run, phase, revision, agent_id=None):
        with self.locked():
            t, r, pack = self.run(task, run)
            self.expected(t, revision)
            require(t["active_run"] == run, "Run is no longer active")
            if phase == "begin":
                self.check_updates(t, pack)
                self.check_snapshot(pack)
                require(r["dispatch"] == "prepared", "Dispatch already attempted; reconcile instead of retrying")
                r["dispatch"] = "unknown"
            else:
                require(r["dispatch"] == "unknown" and agent_id, "Attach needs a verified dispatch and agent ID")
                r["dispatch"] = "attached"
                r["agent_id"] = agent_id
            return self.save_task(t, "dispatch " + phase)

    def submit(self, task, run, result_file):
        with self.locked():
            t, r, pack = self.run(task, run)
            require(t["active_run"] == run, "Cannot submit to an inactive run")
            require(within(result_file, r["directory"]), "Result draft must be in its own run directory")
            result = read_json(self.path(result_file))
            for key in ("project_id", "task_id", "run_id", "task_revision", "context_revision"):
                require(result.get(key) == pack[key], "Result identity/version mismatch: " + key)
            require(result.get("outcome") in ("completed", "blocked"), "Invalid result outcome")
            require(isinstance(result.get("summary"), str) and result["summary"].strip(), "Missing result summary")
            require(isinstance(result.get("evidence"), list) and result["evidence"], "Result requires file evidence")
            for e in result["evidence"]:
                require(isinstance(e, dict) and isinstance(e.get("path"), str), "Invalid evidence")
                require(any(within(e["path"], p) for p in pack["write_paths"]) or
                        e["path"] in pack.get("task_inputs", pack["task_contract"]["inputs"]),
                        "Evidence outside assigned scope")
                require(not e["path"].endswith(("/RESULT.json", "/result-draft.json")) and e["path"] != result_file,
                        "Result cannot be its own evidence")
                require(self.path(e["path"]).is_file(), "Evidence file missing")
                e["sha256"] = hash_file(self.path(e["path"]))
            proposals = result.setdefault("memory_proposals", [])
            require(isinstance(proposals, list), "Invalid memory proposals")
            role = self.config()["roles"][pack["role"]]
            for p in proposals:
                require(p.get("target") in (role["context"], "team/DECISIONS.md"), "Invalid memory target")
                require(isinstance(p.get("content"), str) and p["content"].strip(), "Empty memory proposal")
                require(p.get("sources") and all(s in [e["path"] for e in result["evidence"]] for s in p["sources"]),
                        "Memory proposal needs submitted evidence sources")
            target = r["directory"] + "/RESULT.json"
            content = encoded(result)
            require(len(content.encode()) <= MAX_FILE, "Result too large; keep detailed materials in evidence files")
            receipt = "coordination/tasks/" + task + "/submissions/" + run + ".json"
            receipt_data = {"project_id": t["project_id"], "task_id": task, "run_id": run,
                            "sha256": digest(content.encode())}
            if self.path(target).exists():
                require(self.path(target).read_text() == content, "Result already submitted; do not overwrite")
                require(self.path(receipt).is_file() and read_json(self.path(receipt)) == receipt_data,
                        "Submission receipt missing or changed")
            else:
                require(not self.path(receipt).exists(), "Submission receipt already exists")
                self.transaction({target: content, receipt: encoded(receipt_data)})
            return {"status": "submitted", "result": target, "sha256": digest(content.encode())}

    def result(self, r, pack):
        path = self.path(r["directory"] + "/RESULT.json")
        receipt = read_json(self.path("coordination/tasks/" + pack["task_id"] + "/submissions/" + pack["run_id"] + ".json"))
        require(receipt == {"project_id": pack["project_id"], "task_id": pack["task_id"],
                            "run_id": pack["run_id"], "sha256": hash_file(path)},
                "Submitted result changed or receipt mismatched")
        result = read_json(path)
        for key in ("project_id", "task_id", "run_id", "task_revision", "context_revision"):
            require(result.get(key) == pack[key], "Stored result identity mismatch")
        require(result.get("outcome") in ("completed", "blocked") and result.get("evidence"), "Invalid stored result")
        for e in result["evidence"]:
            require(any(within(e["path"], p) for p in pack["write_paths"]) or
                    e["path"] in pack.get("task_inputs", pack["task_contract"]["inputs"]),
                    "Evidence outside assigned scope")
            require(hash_file(self.path(e["path"])) == e["sha256"], "Evidence changed after submission")
        return result, hash_file(path)

    def accept(self, task, run, revision, review_note):
        require(review_note.strip(), "GM review note required")
        with self.locked():
            t, r, pack = self.run(task, run)
            self.expected(t, revision)
            require(t["active_run"] == run and not r["accepted"], "Run already closed")
            self.check_updates(t, pack)
            self.check_snapshot(pack)
            result, result_hash = self.result(r, pack)
            r.update(accepted=True, result_sha256=result_hash, review_note=review_note)
            t["active_run"] = None
            t["status"] = result["outcome"]
            return self.save_task(t, "accepted " + run)

    def reconcile(self, task, run, revision, note):
        require(note.strip(), "Evidence that the worker is stopped/not started is required")
        with self.locked():
            t, r, _ = self.run(task, run)
            self.expected(t, revision)
            require(t["active_run"] == run, "Run is not active")
            require(not self.path(r["directory"] + "/RESULT.json").exists(), "Review existing result before restarting")
            r.update(dispatch="stopped", reconciliation=note)
            t["active_run"] = None
            t["status"] = "interrupted"
            return self.save_task(t, "worker reconciled " + run)

    def reject_result(self, task, run, revision, note, stopped_evidence):
        require(note.strip() and stopped_evidence.strip(), "Review reason and stopped-worker evidence are required")
        with self.locked():
            t, r, _ = self.run(task, run)
            self.expected(t, revision)
            require(t["active_run"] == run and self.path(r["directory"] + "/RESULT.json").is_file(),
                    "Reject-result needs an active run with a saved result")
            r.update(dispatch="stopped", rejected=note, reconciliation=stopped_evidence,
                     rejected_result_sha256=hash_file(self.path(r["directory"] + "/RESULT.json")))
            t["active_run"] = None
            t["status"] = "interrupted"
            return self.save_task(t, "result rejected; artifacts retained " + run)

    def apply_memory(self, task, run, indices, revision, review_note):
        require(review_note.strip() and indices, "Select proposals and provide a GM review note")
        with self.locked():
            t, r, pack = self.run(task, run)
            require(r["accepted"], "Accept result before applying memory")
            self.check_updates(t, pack)
            result, result_hash = self.result(r, pack)
            require(result_hash == r["result_sha256"], "Accepted result was changed")
            m = self.meta()
            require(m["context_revision"] == revision == pack["context_revision"], "Memory revision conflict; re-evaluate proposal")
            self.check_snapshot(pack)
            writes = {}
            role = self.config()["roles"][pack["role"]]
            for index in sorted(set(indices)):
                require(0 <= index < len(result["memory_proposals"]), "Invalid proposal index")
                key = task + "/" + run + "/" + str(index)
                require(key not in m["applied_memory"], "Memory already applied")
                p = result["memory_proposals"][index]
                require(p["target"] in (role["context"], "team/DECISIONS.md"), "Memory target changed")
                require(p["target"] not in writes, "Apply at most one proposal per target in a transaction")
                text = p["content"].rstrip() + "\n"
                provenance = "\n<!-- accepted " + key + "; evidence: " + ", ".join(p["sources"]) + " -->\n"
                if p["target"] == "team/DECISIONS.md":
                    text = self.path(p["target"]).read_text().rstrip() + "\n\n" + text
                writes[p["target"]] = text + provenance
                m["applied_memory"].append(key)
            for text in writes.values():
                require(len(text.encode()) <= MAX_FILE, "Reviewed memory exceeds file limit; compact it before applying")
            for role_id, role in self.config()["roles"].items():
                if role["enabled"]:
                    context = self.context(role_id)
                    total = sum(len(writes.get(f["path"], f["content"]).encode()) for f in context["files"])
                    require(total <= MAX_CONTEXT, "Reviewed memory would exceed context budget")
            m["context_revision"] += 1
            m["updated_at"] = now()
            m["last_review"] = review_note
            writes[META] = encoded(m)
            self.transaction(writes)
            return m

    def resume(self):
        with self.locked():
            c = self.config()
            tasks = []
            directory = self.path("coordination/tasks")
            if directory.exists():
                for item in sorted(directory.iterdir()):
                    require(not item.is_symlink(), "Task directory is a symlink")
                    if not item.is_dir():
                        continue
                    require(self.path(self.task_rel(item.name)).is_file(), "Incomplete task directory")
                    t = self.task(item.name)
                    updates = self.updates(t)
                    action = "none" if t["status"] in ("completed", "cancelled") else "plan_next_step"
                    active = None
                    if t["active_run"]:
                        _, r, pack = self.run(t["task_id"], t["active_run"])
                        active = copy.deepcopy(r)
                        has_result = self.path(r["directory"] + "/RESULT.json").exists()
                        action = "review_existing_result" if has_result else (
                            "dispatch_prepared_run" if r["dispatch"] == "prepared" else "reconcile_worker_do_not_restart")
                        active["checkpoint"] = r["directory"] + "/CHECKPOINT.md" if self.path(r["directory"] + "/CHECKPOINT.md").is_file() else None
                        try:
                            self.check_snapshot(pack)
                        except TeamError as error:
                            action = "reconcile_changed_context"
                            active["input_warning"] = str(error)
                        if pack.get("updates", []) != t.get("updates", []):
                            action = "reconcile_task_update"
                            active["input_warning"] = "User information was added after this run's input; reconcile before accepting or restarting"
                    summary = {"task_id": t["task_id"], "role": t["owner_role"], "objective": t["objective"],
                               "status": t["status"], "revision": t["revision"], "next_action": action,
                               "active_run": active, "depends_on": t["depends_on"],
                               "updates": [{**entry, "at": record["at"], "message": record["message"],
                                            "inputs": record["inputs"], "acceptance": record["acceptance"]}
                                           for entry, record in zip(t.get("updates", []), updates)]}
                    if t["runs"]:
                        previous = t["runs"][-1]
                        result_path = previous["directory"] + "/RESULT.json"
                        if self.path(result_path).is_file():
                            summary["result_path"] = result_path
                            summary["result_summary"] = read_json(self.path(result_path)).get("summary")
                    tasks.append(summary)
            return {"project_id": c["project"]["id"], "project_root": str(self.root),
                    "context": self.context("gm"), "tasks": tasks,
                    "warning": "File recovery only. Check live worker status before retries; no external actions were run."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, type=Path)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("init")
    for field in ("name", "goal", "language"):
        p.add_argument("--" + field, required=True)
    p.add_argument("--apply", action="store_true")
    sub.add_parser("resume")
    sub.add_parser("inspect")
    p = sub.add_parser("context-pack")
    p.add_argument("--role", required=True)
    p = sub.add_parser("task-create")
    for field in ("task", "role", "objective"):
        p.add_argument("--" + field, required=True)
    for field in ("acceptance", "input", "write-path", "depends-on"):
        p.add_argument("--" + field, action="append", default=[])
    p = sub.add_parser("task-update")
    p.add_argument("--task", required=True)
    p.add_argument("--expected-revision", required=True, type=int)
    p.add_argument("--message", required=True)
    for field in ("input", "acceptance"):
        p.add_argument("--" + field, action="append", default=[])
    for command in ("start", "dispatch-begin", "attach", "check-run", "submit", "accept", "reconcile", "reject-result", "memory-apply"):
        p = sub.add_parser(command)
        p.add_argument("--task", required=True)
        if command != "start":
            p.add_argument("--run", required=True)
        if command in ("start", "dispatch-begin", "attach", "accept", "reconcile", "reject-result"):
            p.add_argument("--expected-revision", required=True, type=int)
        if command == "attach":
            p.add_argument("--agent-id", required=True)
        if command == "submit":
            p.add_argument("--result", required=True)
        if command in ("accept", "reconcile", "reject-result", "memory-apply"):
            p.add_argument("--note", required=True)
        if command == "reject-result":
            p.add_argument("--stopped-evidence", required=True)
        if command == "memory-apply":
            p.add_argument("--proposal", type=int, action="append", required=True)
            p.add_argument("--expected-context-revision", type=int, required=True)
    args = parser.parse_args()
    try:
        project = Project(args.project)
        if args.command == "init":
            result = project.init(args.name, args.goal, args.language, args.apply)
        elif args.command in ("resume", "inspect"):
            result = project.resume()
        elif args.command == "context-pack":
            with project.locked():
                result = project.context(args.role)
        elif args.command == "task-create":
            result = project.create(args.task, args.role, args.objective, args.acceptance, args.input, args.write_path, args.depends_on)
        elif args.command == "task-update":
            result = project.update_task(args.task, args.expected_revision, args.message, args.input, args.acceptance)
        elif args.command == "start":
            result = project.start(args.task, args.expected_revision)
        elif args.command == "check-run":
            result = project.check_run(args.task, args.run)
        elif args.command in ("dispatch-begin", "attach"):
            result = project.dispatch(args.task, args.run, "begin" if args.command == "dispatch-begin" else "attach",
                                      args.expected_revision, getattr(args, "agent_id", None))
        elif args.command == "submit":
            result = project.submit(args.task, args.run, args.result)
        elif args.command == "accept":
            result = project.accept(args.task, args.run, args.expected_revision, args.note)
        elif args.command == "reconcile":
            result = project.reconcile(args.task, args.run, args.expected_revision, args.note)
        elif args.command == "reject-result":
            result = project.reject_result(args.task, args.run, args.expected_revision, args.note, args.stopped_evidence)
        else:
            result = project.apply_memory(args.task, args.run, args.proposal, args.expected_context_revision, args.note)
        print(encoded(result), end="")
    except (TeamError, OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, "Team workflow: " + str(error) + "\n")


if __name__ == "__main__":
    main()
