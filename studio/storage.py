"""Where the space goes, what can be recreated, and cleanup that has to be asked for.

Nothing here deletes by default. `cleanup` writes a manifest and `cleanup --execute MANIFEST --confirm ID` applies it.
`finalize` does both for a published production, after proving its final film. A finished render retires older versions
of the same production whose source is committed. Every removal goes through execute(), which classifies the project
again and checks each entry. A file no rule recognises is kept.
Hard links are counted once: a finished frame appears in its job folder and in renders/<production>/film.
"""

import collections
import contextlib
import fnmatch
import hashlib
import json
import os
import re
import shutil
import statistics
import subprocess
import time
from datetime import datetime
from pathlib import Path

from studio import core

GB = 1e9
LEVELS = dict(conservative=1, balanced=2, aggressive=3)
CLASSES = dict(A="Essential", B="Final deliverables", C="Reproducible", D="Obsolete", E="Duplicates", F="Uncertain")
FRAME = re.compile(r"\d{6}\.png")
PART = re.compile(r"\d{6}\.part\.png")
KEY = re.compile(r"[0-9a-f]{16}")
REPARSE = 0x400
RELEASED = ("scene.json", ".bin")  # a bundle keeps its export.log, which places captions and sounds
# Measured in Phase 0F on 1080x1920 frames. Bytes per pixel.
PNG_BPP, CODEC_BPP = 5.2, dict(lossless=2.95, master=0.2)
CODECS = dict(
    lossless=["-pix_fmt", "gbrp16le", "-c:v", "ffv1", "-level", "3", "-g", "1", "-slices", "16", "-slicecrc", "1"],
    master=["-pix_fmt", "gbrp12le", "-c:v", "libx265", "-preset", "medium", "-crf", "4", "-x265-params", "keyint=30:log-level=error"],
)
STATES = ("active", "completed", "published", "retired")
GENERATED = ("renders", "exports", "previews", "masters")
DISPOSABLE = (".png", ".jpg", ".exr", ".mp4", ".mkv", ".wav", ".cube", ".log", ".blend", ".blend1", ".bin", ".gltf")
STAMP = re.compile(r"\d{6}\.json")
WAITING = ("no verified master",)
NO_FILM = "no verified final film"
LOST = "cannot be recreated"
MASTER_PSNR = 45  # dB, worst frame. Dense moving detail that misses it is encoded again at CLOSER
CLOSER = "1"


# Scan


def is_link(info):
    return bool(getattr(info, "st_file_attributes", 0) & REPARSE) or (info.st_mode & 0o170000) == 0o120000


def scan(root):
    """Every regular file below root as {relative path: stat}. Links and junctions are listed, never entered."""
    root = Path(root)
    files, links, stack = {}, [], [root]
    while stack:
        with os.scandir(stack.pop()) as entries:
            for entry in entries:
                try:
                    info = os.lstat(entry.path)
                except FileNotFoundError:
                    continue
                name = Path(entry.path).relative_to(root).as_posix()
                if is_link(info):
                    links.append(name)
                elif entry.is_dir(follow_symlinks=False):
                    stack.append(entry.path)
                else:
                    files[name] = info
    return files, links


def inodes(files):
    groups = collections.defaultdict(list)
    for name, info in files.items():
        groups[info.st_dev, info.st_ino].append(name)
    return groups


def unique_bytes(files, names=None):
    seen = {(files[n].st_dev, files[n].st_ino): files[n].st_size for n in (files if names is None else names)}
    return sum(seen.values())


# Facts about the project


def load_config(root):
    path = Path(root) / "config/storage.json"
    return core.read(path if path.exists() else core.ROOT / "config/storage.json")


def git(root, *args, data=None):
    result = subprocess.run(["git", *args], cwd=root, input=data, check=False, capture_output=True)
    return result.stdout if result.returncode == 0 else b""


def committed(root):
    """SHA-256 of every file version in Git history, with both line endings, since keys hash working files.

    Only commits count. A staged or abandoned version is an unreachable object that Git may drop."""
    found = set()
    objects = b"\n".join(row.split()[0] for row in git(root, "rev-list", "--objects", "--all").splitlines())
    listing = git(root, "cat-file", "--batch-check", data=objects + b"\n").split(b"\n") if objects else []
    names = [row.split()[0] for row in listing if b" blob " in row]
    stream = git(root, "cat-file", "--batch", data=b"\n".join(names) + b"\n") if names else b""
    at = 0
    while at < len(stream):
        end = stream.index(b"\n", at)
        size = int(stream[at:end].split()[2])
        blob = stream[end + 1 : end + 1 + size]
        found |= {hashlib.sha256(b).hexdigest() for b in (blob, blob.replace(b"\n", b"\r\n"))}
        at = end + size + 2
    return found


class Facts:
    """What the rules need to know, gathered once per run."""

    def __init__(self, root, files, config, now=None):
        self.root, self.files, self.config = Path(root), files, config
        if unknown := set(config["productions"].values()) - set(STATES):
            raise ValueError(f"Unknown state {', '.join(sorted(unknown))} in config/storage.json. Use {', '.join(STATES)}")
        self.films = {}
        self.now = time.time() if now is None else now
        self.tracked = set(git(root, "ls-files", "-z").decode("utf8").split("\0")) - {""}
        text = git(root, "grep", "-hoE", "[0-9a-f]{16}", "--", "*.md", "*.py", "*.mjs").decode("utf8", "replace")
        self.cited = set(KEY.findall(text))
        self.blobs = committed(root)
        self.hashes, self.jobs, self.newest = {}, {}, {}
        self.projects = core.projects(self.root)
        self.groups = {}  # render folder prefix, such as p004, to production folder
        for key, (folder, _) in self.projects.items():
            parts = folder.relative_to(self.root).parts
            if parts[0] == "projects":
                self.groups[key if len(parts) == 2 else key.split("-")[0]] = parts[1]
        for name, info in files.items():
            folder = name.rpartition("/")[0]
            self.newest[folder] = max(self.newest.get(folder, 0), info.st_mtime)
        self.locked = locked(self.root)

    def owner(self, name):
        parts = name.split("/")
        if parts[0] == "projects" and len(parts) > 2:
            return parts[1]
        if parts[0] in ("renders", "exports", "previews", "masters") and len(parts) > 2:
            return self.groups.get(parts[1]) or self.groups.get(parts[1].split("-")[0]) or parts[1]
        return "studio"

    def state(self, name):
        return self.config["productions"].get(self.owner(name), "active")

    def film(self, slug):
        """The recorded final film of a published production, or None while it is missing or has another size."""
        if slug not in self.films:
            try:
                record = core.read(self.root / "projects" / slug / "published.json")
                info = self.files.get(record["film"])
                self.films[slug] = record if info and info.st_size == record["bytes"] else None
            except core.BAD_FRAME:
                self.films[slug] = None
        return self.films[slug]

    def busy(self, folder):
        return self.locked or self.now - self.newest.get(folder, 0) < 60 * self.config["quiet_minutes"]

    def digest(self, name):
        if name not in self.hashes:
            path = self.root / name
            self.hashes[name] = core.digest(path) if path.is_file() else None
        return self.hashes[name]

    def job(self, folder):
        """The recorded identity of a frame folder or bundle, compared with today's source."""
        if folder in self.jobs:
            return self.jobs[folder]
        bundle = folder.split("/")[2] == "bundles"
        plans = [folder + "/export.json"] if bundle else sorted(
            n for n in self.in_folder(folder) if re.fullmatch(r"job-\w+\.json", n.rpartition("/")[2])
        )
        try:
            plan = core.read(self.root / plans[0])
            inputs, project = plan["inputs"], self.projects.get(plan["id"])
            if bundle:
                inputs = {k: v for k, v in inputs.items() if not k.startswith(("studio/prism/", "studio/prism.py"))}
            expected = {p.relative_to(self.root).as_posix() for p in project[0].rglob("*.py")} if project else set()
            facts = dict(
                known=True, count=plan["count"], key=plan["key"], id=plan["id"], size=plan["size"], fps=plan["fps"],
                current=bool(project) and expected <= set(inputs) and all(self.digest(k) == v for k, v in inputs.items()),
                in_git=all(v in self.blobs for v in inputs.values()),
            )  # fmt: skip
        except (IndexError, *core.BAD_FRAME):
            facts = dict(known=False)
        self.jobs[folder] = facts
        return facts

    def lost(self, job):
        """The gate on versions whose source no commit holds. The owner opens it in config/storage.json."""
        return None if job["in_git"] or self.config.get("release_unrecoverable") else LOST

    def in_folder(self, folder):
        if not hasattr(self, "folders"):
            self.folders = collections.defaultdict(list)
            for name in self.files:
                self.folders[name.rpartition("/")[0]].append(name)
        return self.folders.get(folder, [])

    def frames(self, folder):
        return [n for n in self.in_folder(folder) if FRAME.fullmatch(n.rpartition("/")[2])]

    def mastered(self, folder):
        """A verified master of this exact frame folder exists."""
        job = self.job(folder)
        record = self.root / "masters" / folder.split("/")[1] / f"{folder.rpartition('/')[2]}.json"
        try:
            data = core.read(record)
            movie = record.with_suffix(".mkv")
            return data["verified"] and data["key"] == job["key"] and data["frames"] == job["count"] and movie.stat().st_size == data["bytes"]
        except core.BAD_FRAME:
            return False


# Classification


def verdict(kind, reason, level=None, gate=None):
    """level: first plan that may remove it, None for never. gate: what still has to happen first."""
    return dict(kind=kind, reason=reason, level=level, gate=gate)


def classify(name, facts):
    parts = name.split("/")
    top, leaf, folder = parts[0], parts[-1], name.rpartition("/")[0]
    if top == ".git":
        return verdict("A", "Git history")
    if name in facts.tracked:
        return verdict("A", "Tracked source")
    if any(fnmatch.fnmatch(name, p) for p in facts.config["preserve"]):
        return verdict("A", "Preserved by config/storage.json")
    if top in GENERATED and len(parts) > 2 and facts.state(name) in ("published", "retired"):
        return released(name, parts, leaf, folder, facts)
    if top in ("exports", "masters"):
        return verdict("B", "Final deliverable")
    if {"__pycache__", ".ruff_cache", ".pytest_cache"} & set(parts[:-1]):
        return verdict("C", "Tool cache", 1)
    if top == "tools" and ("node_modules" in parts or "target" in parts):
        return verdict("C", "Benchmark tool build, restored by npm ci or cargo build", 1)
    if name.startswith("studio/prism/target/"):
        return verdict("A", "Compiled renderer in use")
    if top == "previews" and len(parts) > 3:
        return preview(parts, facts)
    if top == "renders":
        return rendered(name, parts, leaf, folder, facts)
    if re.fullmatch(r"reports/generated/storage/(cleanup-.*|inventory)\.json", name):
        return verdict("C", "Spent cleanup manifest or inventory", 1, "active" if facts.busy(folder) else None)
    if name.startswith("reports/generated/") or top in ("projects", "benchmarks", "config", "assets"):
        return verdict("A", "Record or local source")
    return verdict("F", "No rule recognises this")


def released(name, parts, leaf, folder, facts):
    """Generated files of a published production or a recorded benchmark. Its source, final film and records stay."""
    published = facts.state(name) == "published"
    suffix = Path(leaf).suffix.lower()
    if parts[0] == "exports":
        if published and leaf.endswith("-captioned.mp4") and len(parts) == 3:
            return verdict("B", "Final published film")
        if suffix in (".srt", ".md") or "thumbnail" in name:
            return verdict("B", "Publishing metadata")
    if "voice" in parts[2:-1]:
        return verdict("A", "Voice takes and word timing")
    bundled = "bundles" in parts[2:-1]
    if bundled and not leaf.endswith(RELEASED):
        return verdict("A", "Bundle record, read by captions and score")
    if not (bundled or suffix in DISPOSABLE or STAMP.fullmatch(leaf) or (parts[0] == "masters" and suffix == ".json")):
        return verdict("A", "Render record or result") if suffix == ".json" else verdict("F", "No rule recognises this")
    gate = "active" if facts.busy(folder) else NO_FILM if published and not facts.film(facts.owner(name)) else None
    return verdict("D", "Generated file of a published production" if published else "Generated file of a recorded benchmark", 1, gate)


def preview(parts, facts):
    key = next(iter(KEY.findall(parts[2])), None)
    known = [f for f in facts.jobs if f.endswith("/" + str(key))]
    if known and not facts.job(known[0]).get("current", True) and key not in facts.cited:
        return verdict("D", "Review images of a superseded render", 2, facts.lost(facts.job(known[0])))
    return verdict("F" if not known else "C", "Review images")


def rendered(name, parts, leaf, folder, facts):
    if len(parts) == 2 and PART.fullmatch(leaf):
        return verdict("D", "Unfinished frame", 1, "active" if facts.busy(folder) else None)
    if len(parts) == 2 and Path(leaf).suffix.lower() in DISPOSABLE:
        return verdict("D", "Loose test render", 2, "active" if facts.busy(folder) else None)
    if len(parts) > 3 and parts[2] == "audio":
        return verdict("A", "Audio stems, until publication")
    if len(parts) == 6 and KEY.fullmatch(parts[4]):
        return frame(leaf, folder, parts[2], facts)
    if len(parts) == 5 and parts[2] == "bundles":
        job = facts.job(folder)
        if not job["known"]:
            return verdict("F", "Bundle without a readable plan")
        if not leaf.endswith(RELEASED):
            return verdict("A", "Bundle record, read by captions and score")
        gate = "active" if facts.busy(folder) else None
        if job["current"]:
            return verdict("C", "Scene bundle, recorded again by Blender", 2, gate)
        why = "source is in Git history" if job["in_git"] else "source was never committed"
        return verdict("D", f"Superseded scene bundle, {why}", 1, gate or facts.lost(job))
    if len(parts) == 4 and parts[1] in facts.groups:
        gate = "active" if facts.busy(folder) else "production is active" if facts.state(name) == "active" else None
        linked = facts.files[name].st_nlink > 1
        delivered = any(n.endswith(".mp4") for n in facts.in_folder(f"exports/{parts[1]}"))
        if parts[2] == "film" and FRAME.fullmatch(leaf) and linked:
            return verdict("C", "Hard link to a finished frame", 3, gate)
        if parts[2] == "draft-film" and FRAME.fullmatch(leaf) and linked:
            return verdict("C", "Hard link to a draft frame", 2, gate)
        if parts[2] == "captions" and FRAME.fullmatch(leaf) and delivered:
            return verdict("C", "Caption plate, redrawn by post/captions.py", 2, gate)
        if parts[2] == "drafts" and leaf.endswith(".mp4") and delivered:
            return verdict("D", "Draft cut of an earlier version", 2, gate or facts.lost(dict(in_git=False)))
    return verdict("F", "No rule recognises this")


def frame(leaf, folder, profile, facts):
    job = facts.job(folder)
    if not job["known"]:
        return verdict("F", "Frame folder without a readable plan")
    gate = "active" if facts.busy(folder) else None
    if PART.fullmatch(leaf):
        return verdict("D", "Unfinished frame", 1, gate)
    if not FRAME.fullmatch(leaf):
        return verdict("A", "Render record: plan, timing and checksum")
    if not job["current"]:
        gate = gate or facts.lost(job)
        if job["key"] in facts.cited:
            return verdict("C", "Superseded render cited in a report", 3, gate)
        why = "source is in Git history" if job["in_git"] else "source was never committed"
        return verdict("D", f"Superseded render, {why}", 2, gate)
    if len(facts.frames(folder)) < job["count"]:
        return verdict("C", "Current render, incomplete and resumable")
    state = facts.state(folder + "/")
    if state == "active":
        gate = gate or "production is active"
    if profile not in facts.config["finished_profiles"]:
        return verdict("C", "Current working render", 2, gate)
    if not gate and not facts.mastered(folder):
        gate = "no verified master"
    return verdict("C", "Current finished frame", 3, gate)


class Survey:
    def __init__(self, root=None, now=None, assume=None):
        """assume: {production folder: final film record} to treat as published, for a dry run."""
        self.root = Path(root or core.ROOT).resolve()
        self.config = load_config(self.root)
        self.config["productions"].update(dict.fromkeys(assume or {}, "published"))
        self.files, self.links = scan(self.root)
        self.facts = Facts(self.root, self.files, self.config, now)
        self.facts.films.update(assume or {})
        for name in self.files:  # previews look jobs up by key
            parts = name.split("/")
            if parts[0] == "renders" and len(parts) == 6 and KEY.fullmatch(parts[4]):
                self.facts.job("/".join(parts[:5]))
        self.verdicts = {name: classify(name, self.facts) for name in self.files}
        self.inodes = inodes(self.files)

    def plan(self, name, assume=(), only=None):
        """Files a plan may remove now. A linked file counts only when every one of its names may go.

        assume lists gates to treat as passed, for forecasting. Those files are never put in a manifest.
        only limits the plan to one production. "superseded" is the part of balanced that Git can recreate.
        """
        limit, chosen = LEVELS["balanced" if name == "superseded" else name], []
        for names in self.inodes.values():
            if self.files[names[0]].st_nlink != len(names):
                continue  # another name lives outside this project
            if only and not any(self.facts.owner(n) == only for n in names):
                continue
            verdicts = [self.verdicts[n] for n in names]
            if name == "superseded" and not all("source is in Git history" in v["reason"] for v in verdicts):
                continue
            if all(v["level"] and v["level"] <= limit and (not v["gate"] or v["gate"] in assume) for v in verdicts):
                chosen.extend(names)
        return sorted(chosen, key=release_order)

    def bytes(self, names=None):
        return unique_bytes(self.files, names)


def release_order(name):
    """A bundle counts as complete while scene.json exists, so that file goes first."""
    return (not name.endswith("/scene.json"), name)


# Duplicates


def duplicates(root, files, minimum=65536, pause=0.0005):
    """Equal content under different inodes: size, then both ends, then a full hash of what is left."""
    root, sizes = Path(root), collections.defaultdict(list)
    for names in inodes(files).values():
        if files[names[0]].st_size >= minimum:
            sizes[files[names[0]].st_size].append(names[0])

    def ends(name):
        with (root / name).open("rb") as f:
            head = f.read(65536)
            f.seek(max(0, files[name].st_size - 65536))
            return hashlib.blake2b(head + f.read(65536)).digest()

    def whole(name):
        time.sleep(pause)
        return core.digest(root / name)

    groups = list(sizes.values())
    for test in (ends, whole):
        finer = []
        for names in groups:
            if len(names) > 1:
                same = collections.defaultdict(list)
                for name in names:
                    same[test(name)].append(name)
                finer.extend(same.values())
        groups = finer
    return sorted((sorted(g) for g in groups if len(g) > 1), key=lambda g: -files[g[0]].st_size * (len(g) - 1))


# Safety


def locked(root):
    """True while a Prism render holds its lock."""
    try:
        with hold(root):
            return False
    except ValueError:
        return True


@contextlib.contextmanager
def hold(root):
    """Take the lock that Prism renders take, so neither can start during the other."""
    path = Path(root) / ".cache/prism.lock"
    if not path.exists():
        yield
        return
    with path.open("r+b") as f:
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise ValueError("A Prism render is running. Wait for it before cleaning.") from None
        yield


def renderers():
    """Names of running programs that may be writing frames."""
    command = ["tasklist", "/fo", "csv", "/nh"] if os.name == "nt" else ["ps", "-A", "-o", "comm="]
    listing = subprocess.run(command, check=True, capture_output=True, encoding="utf8", errors="replace").stdout.lower()
    return [name for name in ("blender", "prism", "ffmpeg") if re.search(rf'(^|["/]){name}(\.exe)?("|$)', listing, re.M)]


def contained(root, name, delivered=False):
    """The absolute path of a manifest entry, or an error if it could reach anywhere else.

    delivered opens exports and masters, for files of a published production or a recorded benchmark."""
    root = Path(root).resolve()
    parts = str(name).split("/")
    if not name or "\\" in name or ":" in name or name.startswith("/") or any(p in ("", ".", "..") for p in parts):
        raise ValueError(f"Unsafe path {name!r}")
    source = parts[0] in ("projects", "assets", "config", "docs") and "__pycache__" not in parts
    if parts[0] == ".git" or source or (parts[0] in ("exports", "masters") and not delivered):
        raise ValueError(f"Protected path {name!r}")
    path = root
    for part in parts:
        path = path / part
        if is_link(os.lstat(path)):
            raise ValueError(f"Link or junction in {name!r}")
    if path.resolve(strict=True).parent != (root / Path(*parts)).parent or not path.is_file():
        raise ValueError(f"Not a plain file inside the project: {name!r}")
    return path


def fingerprint(manifest):
    body = {k: v for k, v in manifest.items() if k != "id"}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:12]


def intact(root, folder):
    record = Path(root) / "masters" / folder.split("/")[1] / f"{folder.rpartition('/')[2]}.json"
    try:
        return core.read(record)["sha256"] == core.digest(record.with_suffix(".mkv"))
    except core.BAD_FRAME:
        return False


def make_manifest(survey, plan, only=None):
    names = survey.plan(plan, only=only)
    manifest = dict(
        created=datetime.now().astimezone().isoformat(timespec="seconds"),
        root=str(survey.root),
        plan=plan,
        production=only,
        bytes=survey.bytes(names),
        files=[
            dict(path=n, size=s.st_size, mtime_ns=s.st_mtime_ns, ino=s.st_ino, kind=v["kind"], reason=v["reason"])
            for n in names
            for s, v in [(survey.files[n], survey.verdicts[n])]
        ],
    )
    manifest["id"] = fingerprint(manifest)
    return manifest


def execute(path, confirm, root=None):
    """Remove what a reviewed manifest lists, as far as it still holds. Returns a journal."""
    root = Path(root or core.ROOT).resolve()
    manifest = core.read(Path(path))
    if manifest.get("id") != fingerprint(manifest) or confirm != manifest["id"]:
        raise ValueError("The confirmation does not match this manifest. Review it and pass its id with --confirm.")
    if Path(manifest["root"]) != root:
        raise ValueError("This manifest belongs to another project folder")
    if running := renderers():
        raise ValueError(f"Close {', '.join(running)} before cleaning")
    journal = dict(manifest=manifest["id"], removed=[], skipped=[], bytes=0)
    survey = Survey(root)  # takes the lock briefly to see whether it is free
    with hold(root):
        allowed = set(survey.plan(manifest["plan"], only=manifest.get("production")))
        listed = {e["path"]: e for e in manifest["files"]}

        def stale(name):
            info, entry = survey.files.get(name), listed.get(name)
            if info is None or entry is None or name not in allowed:
                return "no longer eligible"
            if (info.st_size, info.st_mtime_ns, info.st_ino) != (entry["size"], entry["mtime_ns"], entry["ino"]):
                return "changed since the manifest"
            return None

        ready = []
        for names in survey.inodes.values():
            if not listed.keys() & names:
                continue
            why = next(filter(None, map(stale, names)), None)
            if why:
                journal["skipped"] += [dict(path=n, why=why) for n in names if n in listed]
            else:
                ready += names
        journal["skipped"] += [dict(path=n, why="missing") for n in listed if n not in survey.files]
        # Finished frames go only while the master that replaces them still reads back intact.
        for folder in {n.rpartition("/")[0] for n in ready if survey.verdicts[n]["reason"] == "Current finished frame"}:
            if not intact(root, folder):
                lost = {survey.files[n].st_ino for n in survey.facts.in_folder(folder)}
                journal["skipped"] += [dict(path=n, why="master is damaged") for n in ready if survey.files[n].st_ino in lost]
                ready = [n for n in ready if survey.files[n].st_ino not in lost]
        # A published production loses its working files only while its recorded film is byte for byte the same.
        for slug in {survey.facts.owner(n) for n in ready if survey.facts.state(n) == "published"}:
            film = survey.facts.film(slug)
            if not film or core.digest(root / film["film"]) != film["sha256"]:
                hit = {survey.files[n].st_ino for n in ready if survey.facts.owner(n) == slug}
                journal["skipped"] += [dict(path=n, why=NO_FILM) for n in ready if survey.files[n].st_ino in hit]
                ready = [n for n in ready if survey.files[n].st_ino not in hit]
        folders, freed = set(), set()
        for name in sorted(ready, key=release_order):
            info = survey.files[name]
            try:
                target = contained(root, name, "Generated file of a" in survey.verdicts[name]["reason"])
                now = os.lstat(target)
                if (now.st_size, now.st_mtime_ns, now.st_ino) != (info.st_size, info.st_mtime_ns, info.st_ino):
                    raise ValueError("changed during cleanup")
                target.unlink()
            except (OSError, ValueError) as exc:
                journal["skipped"].append(dict(path=name, why=str(exc)))
                continue
            journal["removed"].append(name)
            folders.add(target.parent)
            freed.add((info.st_ino, info.st_size))
        for folder in folders:
            while folder != root and folder.parent != root:
                try:
                    folder.rmdir()  # only succeeds when empty
                except OSError:
                    break
                folder = folder.parent
    journal["bytes"] = sum(size for _, size in freed)
    core.write(root / f"reports/generated/storage/journal-{manifest['id']}.json", journal)
    return journal


# After publication


def check_film(path):
    """Decode a whole film, picture and sound. Returns what is recorded about it, or raises."""
    probe = subprocess.run(
        [core.executable("ffprobe"), "-v", "error", "-count_frames", "-show_entries", "stream=codec_type,width,height,nb_read_frames:format=duration", "-of", "json", str(path)],
        check=False, capture_output=True, encoding="utf8", errors="replace",
    )  # fmt: skip
    decoded = ffmpeg("-v", "error", "-xerror", "-i", path, "-f", "null", "-")
    problem = probe.stderr or decoded.stderr
    if probe.returncode or decoded.returncode or problem.strip():
        raise ValueError(f"{path.name} does not decode cleanly: {problem.strip()[-300:]}")
    data = json.loads(probe.stdout)
    streams = {s["codec_type"]: s for s in data["streams"]}
    if not {"video", "audio"} <= set(streams):
        raise ValueError(f"{path.name} needs a picture and a sound stream")
    video = streams["video"]
    return dict(bytes=path.stat().st_size, sha256=core.digest(path), size=[video["width"], video["height"]], frames=int(video["nb_read_frames"]), seconds=round(float(data["format"]["duration"]), 3))


def final_film(slug, facts):
    """Prove that a production can lose its working files: one captioned film that decodes, and committed source."""
    films = [n for n in facts.files if n.startswith("exports/") and n.count("/") == 2 and n.endswith("-captioned.mp4") and facts.owner(n) == slug]
    if len(films) != 1:
        raise ValueError(f"{slug} needs exactly one exports/<id>/*-captioned.mp4, found {len(films)}")
    source = f"projects/{slug}"
    status = subprocess.run(["git", "status", "--porcelain", "--", source], cwd=facts.root, check=True, capture_output=True, encoding="utf8").stdout
    changed = [row for row in status.splitlines() if not row.endswith("/published.json")]
    if changed or not any(n.startswith(source + "/") for n in facts.tracked):
        raise ValueError(f"Commit {source} first. It is what recreates the film: {'; '.join(changed) or 'nothing is tracked'}")
    return dict(film=films[0], **check_film(facts.root / films[0]))


def finalize(names, published=False, apply=False, root=None):
    """Release the working files of published productions. A dry run unless apply is given."""
    if apply and not published:
        raise ValueError("An export is not a publication. Add --published once the owner has confirmed the upload.")
    root = Path(root or core.ROOT).resolve()
    survey = Survey(root)
    records = {}
    for slug in dict.fromkeys(resolve(n, survey.facts) for n in names):
        records[slug] = found = final_film(slug, survey.facts)
        earlier = root / "projects" / slug / "published.json"
        if earlier.exists() and core.read(earlier)["sha256"] != found["sha256"]:
            raise ValueError(f"{found['film']} is not the film recorded in {earlier.relative_to(root).as_posix()}. Delete that record only if the new film was published.")
        print(f"{found['film']}  {found['frames']} frames, {found['seconds']} s, decodes cleanly")
    if apply:
        path = root / "config/storage.json"
        text = path.read_text(encoding="utf8")
        config = json.loads(text)
        config["productions"].update(dict.fromkeys(records, "published"))
        states = ",\n".join(f"    {json.dumps(k)}: {json.dumps(v)}" for k, v in config["productions"].items())
        path.write_text(re.sub(r'"productions": \{.*?\}', lambda _: f'"productions": {{\n{states}\n  }}', text, count=1, flags=re.S), encoding="utf8", newline="\n")
        for slug, found in records.items():
            core.write(root / "projects" / slug / "published.json", found)
    survey = Survey(root, assume=records)
    freed, chosen = 0, set()
    for slug in records:
        if apply and chosen:
            survey = Survey(root, assume=records)  # productions can share linked frames
        manifest = make_manifest(survey, "conservative", slug)
        held = [n for n, v in survey.verdicts.items() if v["gate"] and survey.facts.owner(n) == slug]
        print(f"{gb(manifest['bytes'])}  {len(manifest['files'])} files of {slug}{f', {len(held)} held for now' if held else ''}")
        if apply:
            path = root / f"reports/generated/storage/cleanup-{slug}-{manifest['id']}.json"
            core.write(path, manifest)
            journal = execute(path, manifest["id"], root)
            path.unlink()  # the journal lists what went
            freed += journal["bytes"]
            print(f"{gb(journal['bytes'])}  removed, {len(journal['skipped'])} skipped")
        chosen.update(e["path"] for e in manifest["files"])
    freed = freed if apply else survey.bytes(chosen)
    print(f"{gb(freed)}  {'recovered' if apply else 'would be recovered. Nothing was deleted'}")
    if apply:
        after = Survey(root)
        for slug in records:
            print(f"{after.bytes([n for n in after.files if after.facts.owner(n) == slug and n.split('/')[0] in GENERATED]) / 1e6:9.1f} MB  kept for {slug}")
    return freed


def retire(project):
    """Release versions of a production that a finished render has replaced and a commit can recreate.

    Runs after each render. Recent, cited, uncommitted and current versions stay. A problem never fails the render."""
    try:
        if not load_config(core.ROOT).get("auto_retire"):
            return 0
        survey = Survey()
        slug = survey.facts.owner(f"renders/{project}/x")
        if survey.facts.state(f"renders/{project}/x") not in ("active", "completed"):
            return 0
        manifest = make_manifest(survey, "superseded", slug)
        if not manifest["files"]:
            return 0
        path = survey.root / f"reports/generated/storage/cleanup-superseded-{manifest['id']}.json"
        core.write(path, manifest)
        journal = execute(path, manifest["id"])
        path.unlink()
        print(f"Retired superseded versions of {slug}: {len(journal['removed'])} files, {journal['bytes'] / GB:.2f} GB", flush=True)
        return journal["bytes"]
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as exc:
        print(f"Superseded versions were kept: {exc}", flush=True)
        return 0


# Versions nobody can recreate


def history(survey):
    """Superseded renders and other files held because no commit has their source, one row per folder."""
    rows, held = [], collections.defaultdict(list)
    for name, v in survey.verdicts.items():
        if v["gate"] == LOST:
            held[name.rpartition("/")[0]].append(name)
    for folder, names in sorted(held.items()):
        job, parts = survey.facts.jobs.get(folder) or {}, folder.split("/")
        row = dict(folder=folder, production=survey.facts.owner(names[0]), gb=round(survey.bytes(names) / GB, 3), files=len(names))
        if len(parts) == 5:
            row |= dict(shot=parts[1], profile=parts[2], variant=parts[3], of=job["count"], picture=sorted(names)[len(names) // 2])
        row["last_written"] = datetime.fromtimestamp(max(survey.files[n].st_mtime for n in names)).isoformat(" ", "minutes")
        rows.append(row)
    return rows


def contact_sheet(survey, rows, path, minimum=0.05, across=14):
    """The middle frame of every held version of some length, beside the version that replaced it."""
    from PIL import Image, ImageDraw, ImageFont

    facts, tiles = survey.facts, []
    shots = collections.defaultdict(list)
    for row in rows:
        if "shot" in row and row["gb"] >= minimum:
            shots[row["production"], row["shot"], row["variant"]].append(row)
    for (_, shot, variant), found in shots.items():
        current = [
            f for f, j in facts.jobs.items()
            if f.split("/")[1] == shot and f.split("/")[2] != "bundles" and f.split("/")[3] == variant and j["known"] and j["current"] and facts.frames(f)
        ]  # fmt: skip
        if current:
            names = sorted(facts.frames(max(current, key=lambda f: len(facts.frames(f)))))
            tiles.append((names[len(names) // 2], shot, "CURRENT", (120, 220, 150)))
        for row in sorted(found, key=lambda r: r["last_written"]):
            tiles.append((row["picture"], f"{shot} {row['profile']}", f"{row['files']}/{row['of']}  {row['gb']:.2f} GB", (255, 190, 110)))
    w, h, text = 144, 256, 34
    font = ImageFont.load_default(11)
    sheet = Image.new("RGB", (across * (w + 6) + 6, -(-len(tiles) // across) * (h + text + 6) + 6), (18, 18, 20))
    draw = ImageDraw.Draw(sheet)
    for k, (name, title, note, color) in enumerate(tiles):
        x, y = 6 + k % across * (w + 6), 6 + k // across * (h + text + 6)
        with Image.open(survey.root / name) as im:
            im = im.convert("RGB")
            im.thumbnail((w, h))
            sheet.paste(im, (x + (w - im.width) // 2, y))
        draw.text((x, y + h + 3), title, (230, 230, 230), font)
        draw.text((x, y + h + 17), note, color, font)
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path, quality=86)
    return len(tiles)


# Forecasts


def frame_bytes(facts):
    """Median bytes per pixel of finished frames, per profile."""
    found = collections.defaultdict(list)
    for folder, job in facts.jobs.items():
        if job["known"] and folder.split("/")[2] != "bundles" and (names := facts.frames(folder)):
            w, h = job["size"]
            found[folder.split("/")[2]].append(statistics.median(facts.files[n].st_size for n in names) / (w * h))
    return {profile: statistics.median(values) for profile, values in found.items()}


def resolve(name, facts):
    """Production folder from its folder name, number, render prefix or one of its project IDs."""
    known = set(facts.groups.values())
    if name in known:
        return name
    if name in facts.groups:
        return facts.groups[name]
    if name in facts.projects and (owner := facts.owner(f"renders/{name}/x")) in known:
        return owner
    numbered = [k for k in known if k.split("-")[0] == name]
    if len(numbered) == 1:
        return numbered[0]
    raise ValueError(f"Unknown production {name!r}. Choose from {', '.join(sorted(known))}")


def shots(slug, facts):
    for key, (folder, data) in facts.projects.items():
        if facts.owner(f"renders/{key}/x") == slug and "seconds" in data and folder.is_relative_to(facts.root / "projects"):
            yield key, core.frame_count(data["seconds"], data["fps"]) * len(data["variants"])


def forecast(slug, survey, finished="cinema", draft="preview"):
    facts, rates = survey.facts, frame_bytes(survey.facts)
    profiles = core.read(core.ROOT / "config/profiles.json")
    count = sum(n for _, n in shots(slug, facts))
    area = {p: profiles[p]["size"][0] * profiles[p]["size"][1] for p in (finished, draft)}
    mine = [n for n in survey.files if facts.owner(n) == slug]
    bundles = sorted(survey.bytes(facts.in_folder(f)) for f in {n.rpartition("/")[0] for n in mine if "/bundles/" in n and n.endswith("/scene.json")})
    result = dict(
        frames=count,
        finished=count * area[finished] * rates.get(finished, PNG_BPP),
        draft=count * area[draft] * rates.get(draft, PNG_BPP),
        bundles=(statistics.median(bundles) if bundles else 0.15 * GB) * sum(1 for _ in shots(slug, facts)),
        master=count * area[finished] * CODEC_BPP["master"],
        present=survey.bytes(mine),
        free=shutil.disk_usage(survey.root).free,
    )
    result["working"] = result["finished"] + result["draft"] + result["bundles"]
    return result


def preflight(job, count):
    """Stop a render that cannot fit, before it starts. Costs one disk query."""
    folder = Path(job["folder"])
    config = load_config(core.ROOT)["budgets_gb"]
    done = [p.stat().st_size for p, _ in zip(folder.glob("??????.png"), range(24), strict=False)]
    each = statistics.mean(done) if done else job["size"][0] * job["size"][1] * PNG_BPP
    need, free = count * each, shutil.disk_usage(folder).free
    if free - need < config["min_free"] * GB:
        raise ValueError(
            f"{count} frames need about {need / GB:.1f} GB and {free / GB:.1f} GB is free. "
            f"config/storage.json keeps {config['min_free']} GB clear. See python studio.py storage report"
        )
    if need > config["working"] * GB:
        print(f"This render writes about {need / GB:.1f} GB, above the {config['working']} GB working budget.", flush=True)
    return need


# Masters


def archivable(slug, survey):
    """Complete, current, finished frame folders of one production."""
    facts = survey.facts
    for folder, job in sorted(facts.jobs.items()):
        parts = folder.split("/")
        if parts[2] == "bundles" or facts.owner(folder + "/x") != slug or not job["known"] or not job["current"]:
            continue
        if parts[2] in facts.config["finished_profiles"] and len(facts.frames(folder)) == job["count"]:
            yield folder, job


def ffmpeg(*args):
    return subprocess.run([core.executable("ffmpeg"), "-hide_banner", "-nostats", *map(str, args)], check=False, capture_output=True, encoding="utf8", errors="replace")


def hashes(source, count):
    """One checksum per decoded frame, at the full 16 bits."""
    result = ffmpeg("-v", "error", *source, "-map", "0:v:0", "-frames:v", count, "-fps_mode", "passthrough", "-pix_fmt", "rgb48le", "-f", "framemd5", "-")
    if result.returncode:
        raise RuntimeError(result.stderr[-800:])
    return [line.split(",")[-1].strip() for line in result.stdout.splitlines() if line and line[0] != "#"]


def frame_psnr(source, movie, stats):
    """PSNR of every frame. Frames are paired by index, because MKV rounds timestamps."""
    graph = "[0:v]settb=1/1000,setpts=N*40,format=gbrp16le[a];[1:v]settb=1/1000,setpts=N*40,format=gbrp16le[b];"
    # A drive colon would end the filter option, so the file is named relative to its folder.
    result = subprocess.run(
        [core.executable("ffmpeg"), "-hide_banner", "-nostats", "-v", "error", "-i", str(movie), *map(str, source),
         "-lavfi", f"{graph}[a][b]psnr=stats_file={stats.name}", "-fps_mode", "passthrough", "-f", "null", "-"],
        check=False, capture_output=True, encoding="utf8", errors="replace", cwd=stats.parent,
    )  # fmt: skip
    if result.returncode:
        raise RuntimeError(result.stderr[-800:])
    values = [float(v) for v in re.findall(r"psnr_avg:(\S+)", stats.read_text())]
    stats.unlink()
    return values


def make_master(root, folder, job, codec):
    """Encode one frame folder to masters/ and prove it before recording it. Never touches the frames."""
    source_folder = Path(root) / folder
    plan = dict(folder=str(source_folder), key=job["key"], size=job["size"])
    if missing := core.pending(plan, range(1, job["count"] + 1)):
        raise ValueError(f"{folder}: {len(missing)} frames fail their checksum, first {missing[0]}")
    out = Path(root) / "masters" / folder.split("/")[1]
    out.mkdir(parents=True, exist_ok=True)
    movie, part = out / f"{job['key']}.mkv", out / f"{job['key']}.part.mkv"
    source = ["-framerate", job["fps"], "-start_number", 1, "-i", source_folder / "%06d.png"]

    def encode(*better):
        result = ffmpeg("-v", "error", "-y", *source, "-frames:v", job["count"], *CODECS[codec], *better, "-an", part)
        if result.returncode:
            raise RuntimeError(result.stderr[-800:])

    encode()
    record = dict(key=job["key"], id=job["id"], folder=folder, codec=codec, frames=job["count"], size=job["size"], fps=job["fps"])
    if codec == "lossless":
        exact = hashes(source, job["count"])
        if len(exact) != job["count"] or exact != hashes(["-i", part], job["count"]):
            raise ValueError(f"{folder}: the archive does not match its frames. Nothing recorded.")
    else:
        stats = out / f"{job['key']}.psnr"
        values = frame_psnr(source, part, stats)
        if min(values, default=0) < MASTER_PSNR:
            encode("-crf", CLOSER)
            values = frame_psnr(source, part, stats)
        if len(values) != job["count"] or min(values) < MASTER_PSNR:
            raise ValueError(f"{folder}: {len(values)} frames, worst {min(values, default=0):.1f} dB. Nothing recorded.")
        record["worst_psnr_db"] = min(values)
    part.replace(movie)
    core.write(movie.with_suffix(".json"), dict(record, bytes=movie.stat().st_size, sha256=core.digest(movie), verified=True))
    return movie


# Command line


def add_parser(commands):
    p = commands.add_parser("storage", help="audit, forecast, archive and plan cleanup. Deletes nothing by default")
    sub = p.add_subparsers(dest="action", required=True)
    audit = sub.add_parser("audit", help="measure everything and write an inventory to reports/generated/storage")
    audit.add_argument("--duplicates", action="store_true", help="also hash files of equal size, about a minute")
    report = sub.add_parser("report", help="space by production and class")
    report.add_argument("production", nargs="?", help="show one production in detail")
    clean = sub.add_parser("cleanup", help="write a cleanup manifest for review")
    clean.add_argument("--plan", choices=list(LEVELS), default="conservative")
    mode = clean.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="the default")
    mode.add_argument("--execute", type=Path, metavar="MANIFEST", help="delete what a reviewed manifest lists")
    clean.add_argument("--confirm", metavar="ID", help="the manifest id, required with --execute")
    archive = sub.add_parser("archive", help="encode finished frames to verified masters. Frames stay in place")
    archive.add_argument("production")
    archive.add_argument("--codec", choices=list(CODECS), default="master", help="master is 12-bit HEVC, lossless is 16-bit FFV1")
    mode = archive.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="the default")
    mode.add_argument("--execute", action="store_true", help="write the masters")
    final = sub.add_parser("finalize", help="release the working files of published productions. A dry run without --apply")
    final.add_argument("production", nargs="+")
    final.add_argument("--published", action="store_true", help="the owner has confirmed that the film is public")
    mode = final.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="the default")
    mode.add_argument("--apply", action="store_true", help="delete. Needs --published")
    sub.add_parser("history", help="contact sheet and list of old versions that cannot be recreated")
    estimate = sub.add_parser("estimate", help="forecast the space a production needs")
    estimate.add_argument("production")


def gb(n):
    return f"{n / GB:9.2f} GB"


def table(survey, key):
    """Unique bytes per group. A file whose names fall in several groups is listed under the first."""
    totals = collections.Counter()
    for names in survey.inodes.values():
        totals[key(min(names, key=lambda n: ("film/" in n, n)))] += survey.files[names[0]].st_size
    return totals.most_common()


def masters_needed(survey):
    """Forecast size of the masters that do not exist yet."""
    found = [f for slug in set(survey.facts.groups.values()) for f in archivable(slug, survey)]
    return sum(j["count"] * j["size"][0] * j["size"][1] * CODEC_BPP["master"] for f, j in found if not survey.facts.mastered(f))


def cleanup_summary(survey):
    total = survey.bytes()
    print(f"\n{'Plan':14}{'Now':>12}{'With masters':>16}{'Left':>12}")
    for plan in LEVELS:
        now, later = survey.bytes(survey.plan(plan)), survey.bytes(survey.plan(plan, WAITING))
        new = masters_needed(survey) if later > now else 0
        print(f"{plan:14}{now / GB:9.2f} GB{later / GB:13.2f} GB{(total - later + new) / GB:9.2f} GB")
    print("With masters: completed productions whose finished frames have verified masters. Left includes those masters.")


def run(args):
    if args.action == "cleanup" and args.execute:
        journal = execute(args.execute, args.confirm)
        print(f"Removed {len(journal['removed'])} files, {journal['bytes'] / GB:.2f} GB. Skipped {len(journal['skipped'])}.")
        return journal
    if args.action == "cleanup" and args.confirm:
        raise ValueError("--confirm goes with --execute MANIFEST")
    if args.action == "finalize":
        return finalize(args.production, args.published, args.apply)
    survey = Survey()
    folder = survey.root / "reports/generated/storage"
    budgets = survey.config["budgets_gb"]
    if args.action == "audit":
        return audit(survey, folder, args.duplicates)
    if args.action == "cleanup":
        manifest = make_manifest(survey, args.plan)
        path = folder / f"cleanup-{args.plan}-{manifest['id']}.json"
        core.write(path, manifest)
        reasons = collections.defaultdict(list)
        for entry in manifest["files"]:
            reasons[entry["kind"], entry["reason"]].append(entry["path"])
        for (kind, reason), names in sorted(reasons.items(), key=lambda r: -survey.bytes(r[1])):
            print(f"{gb(survey.bytes(names))} {len(names):6} files  {CLASSES[kind]}: {reason}")
        held = collections.defaultdict(list)
        for name, v in survey.verdicts.items():
            if v["level"] and v["level"] <= LEVELS[args.plan] and v["gate"]:
                held[v["gate"]].append(name)
        for gate, names in held.items():
            print(f"{gb(survey.bytes(names))} {len(names):6} files  held back: {gate}")
        print(f"Dry run. {manifest['bytes'] / GB:.2f} GB could be removed. Nothing was deleted.\nManifest {path}")
        print(f"To apply it: python studio.py storage cleanup --execute {path.relative_to(survey.root).as_posix()} --confirm {manifest['id']}")
        return manifest
    if args.action == "history":
        rows = history(survey)
        core.write(folder / "history.json", rows)
        shown = contact_sheet(survey, rows, folder / "history.jpg")
        for row in sorted(rows, key=lambda r: -r["gb"]):
            print(f"{row['gb']:8.2f} GB {row['files']:5} files  {row['last_written']}  {row['folder']}")
        print(f"{gb(survey.bytes([n for n, v in survey.verdicts.items() if v['gate'] == LOST]))}  in {len(rows)} folders. {shown} pictures in {folder / 'history.jpg'}")
        return rows
    if args.action == "report":
        return report(survey, args.production, budgets)
    slug = resolve(args.production, survey.facts)
    if args.action == "estimate":
        f = forecast(slug, survey)
        print(f"{slug}, {f['frames']} frames")
        for label, key in [("cinema frames", "finished"), ("preview frames", "draft"), ("scene bundles", "bundles"), ("working peak, one version", "working"), ("master, if archived", "master"), ("on disk now", "present"), ("free on this disk", "free")]:
            print(f"{gb(f[key])}  {label}")
        if f["working"] > budgets["working"] * GB:
            print(f"Above the {budgets['working']} GB working budget. Archive shots as they are settled.")
        if f["free"] - f["working"] < budgets["min_free"] * GB:
            print("Not enough free space for a full render.")
        return f
    total = after = 0
    for frames, job in archivable(slug, survey):
        size = survey.bytes(survey.facts.frames(frames))
        guess = job["count"] * job["size"][0] * job["size"][1] * CODEC_BPP[args.codec]
        done = survey.facts.mastered(frames)
        total, after = total + size, after + guess
        print(f"{gb(size)} -> {gb(guess)}  {frames}{'  done' if done else ''}", flush=True)
        if args.execute and not done:
            preflight(dict(job, folder=str(survey.root / frames)), 0)
            print(f"  {make_master(survey.root, frames, job, args.codec)}", flush=True)
    print(f"{gb(total)} -> {gb(after)}  estimated, {args.codec}. {'Frames were left in place.' if args.execute else 'Dry run. Nothing was written.'}")
    return dict(before=total, after=after)


def report(survey, production, budgets):
    facts = survey.facts
    if production:
        slug = resolve(production, facts)
        print(f"{slug}, state {facts.config['productions'].get(slug, 'active')}")
        rows = collections.defaultdict(list)
        for name, v in survey.verdicts.items():
            if facts.owner(name) == slug:
                rows[v["kind"], v["reason"], v["gate"] or ""].append(name)
        for (kind, reason, gate), names in sorted(rows.items(), key=lambda r: -survey.bytes(r[1])):
            print(f"{gb(survey.bytes(names))}  {CLASSES[kind]}: {reason}{f' ({gate})' if gate else ''}")
        return rows
    for title, rows in [("Production", table(survey, facts.owner)), ("Class", table(survey, lambda n: CLASSES[survey.verdicts[n]["kind"]]))]:
        print(f"\n{title}")
        for name, size in rows:
            print(f"{gb(size)}  {name}")
    total = survey.bytes()
    apparent = sum(s.st_size for s in survey.files.values())
    print(f"\n{gb(total)}  on disk. Tools that count hard links twice show {apparent / GB:.1f} GB.")
    print(f"{gb(shutil.disk_usage(survey.root).free)}  free. Studio budget {budgets['studio']} GB{', exceeded' if total > budgets['studio'] * GB else ''}.")
    cleanup_summary(survey)
    return survey


def audit(survey, folder, with_duplicates):
    files, facts = survey.files, survey.facts
    folders = collections.Counter()
    for names in survey.inodes.values():
        above = {str(p) for n in names for p in list(Path(n).parents)[:-1]}
        for path in above:
            folders[path.replace(os.sep, "/")] += files[names[0]].st_size
    first = {min(names): files[names[0]].st_size for names in survey.inodes.values()}
    found = duplicates(survey.root, files) if with_duplicates else []
    inventory = dict(
        created=datetime.now().astimezone().isoformat(timespec="seconds"),
        bytes=survey.bytes(),
        apparent_bytes=sum(s.st_size for s in files.values()),
        files=len(files),
        unique_files=len(survey.inodes),
        links_not_followed=survey.links,
        by_class={CLASSES[k]: v for k, v in table(survey, lambda n: survey.verdicts[n]["kind"])},
        by_production=dict(table(survey, facts.owner)),
        by_type=dict(table(survey, lambda n: Path(n).suffix.lower() or "none")),
        by_reason=dict(table(survey, lambda n: survey.verdicts[n]["reason"])),
        plans={p: dict(now=survey.bytes(survey.plan(p)), after_masters=survey.bytes(survey.plan(p, WAITING))) for p in LEVELS},
        largest_folders=folders.most_common(50),
        largest_files=sorted(first.items(), key=lambda f: -f[1])[:50],
        duplicate_bytes=sum(files[g[0]].st_size * (len(g) - 1) for g in found),
        duplicates=[dict(size=files[g[0]].st_size, paths=g) for g in found],
        inventory=[dict(path=n, size=s.st_size, links=s.st_nlink, ino=s.st_ino, owner=facts.owner(n), **survey.verdicts[n]) for n, s in sorted(files.items())],
    )
    core.write(folder / "inventory.json", inventory)
    report(survey, None, survey.config["budgets_gb"])
    print("\nLargest folders")
    for name, size in inventory["largest_folders"][:20]:
        print(f"{gb(size)}  {name}")
    if with_duplicates:
        print(f"\n{gb(inventory['duplicate_bytes'])}  in {len(found)} groups of identical files")
    print(f"\nInventory {folder / 'inventory.json'}")
    return inventory
