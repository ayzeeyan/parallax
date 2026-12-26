"""Storage rules and deletion, tried only on throwaway projects in the system's temporary folder."""

import importlib.util
import os
import subprocess
import sys
import tempfile
import time
import unittest
from collections import namedtuple
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from studio import core, storage

spec = importlib.util.spec_from_file_location("cli", core.ROOT / "studio.py")
cli = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cli)
NOW = "a" * 16
OLD = "b" * 16


class StorageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="parallax storage ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "studio"
        self.assertFalse(self.root.is_relative_to(core.ROOT))
        self.approve("completed")
        core.write(self.root / "projects/007-demo/a/project.json", dict(id="p007-a", title="A", seconds=0.1, fps=30, seed=1, variants=["film"]))
        self.put(".cache/prism.lock", b"")
        self.git("init", "-q")
        self.earlier = core.digest(self.put("projects/007-demo/a/scene.py", b"build = 0\n"))
        self.commit()
        self.put("projects/007-demo/a/scene.py", b"build = 1\n")
        self.commit()
        for target in (patch.object(storage, "renderers", return_value=[]), patch.object(core, "ROOT", self.root)):
            target.start()
            self.addCleanup(target.stop)
        self.real_profiles = core.read(Path(storage.__file__).parents[1] / "config/profiles.json")
        core.write(self.root / "config/profiles.json", self.real_profiles)

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)

    def commit(self):
        self.git("add", "projects", "config")
        self.git("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "x", "--no-gpg-sign")

    def approve(self, state, **options):
        config = core.read(Path(storage.__file__).parents[1] / "config/storage.json")
        core.write(self.root / "config/storage.json", dict(config, productions={"007-demo": state}, **options))

    def put(self, name, data=b"data"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def inputs(self, changed=False):
        """changed: True for an earlier commit, "lost" for source that no commit holds."""
        files = ["projects/007-demo/a/project.json", "projects/007-demo/a/scene.py"]
        found = {f: core.digest(self.root / f) for f in files}
        return dict(found, **{files[1]: "0" * 64 if changed == "lost" else self.earlier}) if changed else found

    def render(self, profile="cinema", key=NOW, frames=3, changed=False):
        folder = f"renders/p007-a/{profile}/film/{key}"
        (self.root / folder).mkdir(parents=True)
        for n in range(1, frames + 1):
            path = self.root / folder / f"{n:06}.png"
            image = Image.linear_gradient("L").resize((90, 160))
            Image.merge("RGB", (image, image.rotate(180), Image.new("L", (90, 160), 40 * n))).save(path)
            core.write(path.with_suffix(".json"), dict(key=key, frame=n, sha256=core.digest(path)))
        core.write(self.root / folder / "job-1.json", dict(id="p007-a", key=key, count=3, size=[90, 160], fps=30, inputs=self.inputs(changed)))
        return folder

    def bundle(self, key=OLD, changed=True):
        folder = f"renders/p007-a/bundles/film-{key}"
        core.write(self.root / folder / "export.json", dict(id="p007-a", key=key, count=3, size=[90, 160], fps=30, inputs=self.inputs(changed)))
        for leaf in ("export.log", "scene.json", "positions.bin"):
            self.put(f"{folder}/{leaf}", leaf.encode())
        return folder

    def link(self, folder, group):
        (self.root / "renders/p007" / group).mkdir(parents=True, exist_ok=True)
        for path in sorted((self.root / folder).glob("??????.png")):
            os.link(path, self.root / "renders/p007" / group / path.name)

    def survey(self, age=86400):
        return storage.Survey(self.root, now=time.time() + age)

    def names(self):
        return {p.relative_to(self.root).as_posix() for p in self.root.rglob("*") if p.is_file() and ".git/" not in p.as_posix()}

    def clean(self, plan, before=None, **options):
        """Write a manifest, optionally change something, then really delete inside the fixture."""
        manifest = storage.make_manifest(self.survey(), plan)
        path = self.root / "reports/generated/storage/m.json"
        core.write(path, manifest)
        if before:
            before()
        real = storage.Survey
        with patch.object(storage, "Survey", lambda root: real(root, now=time.time() + 86400)):
            return storage.execute(path, options.get("confirm", manifest["id"]), options.get("root", self.root))

    def test_hard_links_count_once_and_junctions_are_never_entered(self):
        folder = self.render()
        alone = self.survey().bytes()
        self.link(folder, "film")
        outside = self.root.parent / "other project"
        outside.mkdir()
        (outside / "000001.part.png").write_bytes(b"x" * 5000)
        self.junction(self.root / "renders/linked", outside)
        survey = self.survey()
        self.assertEqual(survey.bytes(), alone)
        self.assertEqual(survey.links, ["renders/linked"])
        self.assertFalse([n for n in survey.files if n.startswith("renders/linked")])

    def junction(self, link, target):
        if os.name == "nt":
            import _winapi

            _winapi.CreateJunction(str(target), str(link))
        else:
            link.symlink_to(target, target_is_directory=True)

    def test_classes(self):
        finished, draft, old = self.render(), self.render("preview"), self.render("preview", OLD, changed="lost")
        partial = self.render("swift", frames=2)
        for name in ("exports/p007/film.mp4", "renders/p007/voice/line.wav", "renders/p007/try.py", "renders/000001.part.png"):
            self.put(name)
        v = self.survey().verdicts
        level = {k: (x["kind"], x["level"]) for k, x in v.items()}
        self.assertEqual(level["projects/007-demo/a/scene.py"], ("A", None))
        self.assertEqual(level["exports/p007/film.mp4"], ("B", None))
        self.assertEqual(level["renders/p007/voice/line.wav"], ("A", None))
        self.assertEqual(level["renders/p007/try.py"], ("F", None))
        self.assertEqual(level["renders/000001.part.png"], ("D", 1))
        self.assertEqual(level[f"{finished}/000001.png"], ("C", 3))
        self.assertEqual(level[f"{draft}/000001.png"], ("C", 2))
        self.assertEqual(level[f"{old}/000001.png"], ("D", 2))
        self.assertEqual(level[f"{old}/000001.json"], ("A", None))
        self.assertEqual(level[f"{partial}/000001.png"], ("C", None))
        self.assertIn("never committed", v[f"{old}/000001.png"]["reason"])

    def test_cleanup_is_a_dry_run_unless_told_otherwise(self):
        args = cli.parser().parse_args(["storage", "cleanup"])
        self.assertIsNone(args.execute)
        self.assertEqual(args.plan, "conservative")
        self.assertFalse(cli.parser().parse_args(["storage", "archive", "007"]).execute)
        self.render("preview", OLD, changed=True)
        self.bundle()
        before = self.names()
        for plan in storage.LEVELS:
            storage.make_manifest(self.survey(), plan)
        self.assertEqual(self.names(), before)

    def test_cleanup_keeps_records_and_everything_unlisted(self):
        old, bundle = self.render("preview", OLD, changed=True), self.bundle()
        keep = self.render()
        self.put("renders/p007/try.py")
        before = self.names()
        journal = self.clean("balanced")
        gone = before - self.names()
        self.assertEqual(gone, {f"{old}/{n:06}.png" for n in (1, 2, 3)} | {f"{bundle}/scene.json", f"{bundle}/positions.bin"})
        self.assertEqual(set(journal["removed"]), gone)
        self.assertEqual(journal["skipped"], [])
        self.assertIn(f"{bundle}/export.log", self.names())
        self.assertLess(journal["removed"].index(f"{bundle}/scene.json"), journal["removed"].index(f"{bundle}/positions.bin"))
        self.assertTrue(all((self.root / keep / f"{n:06}.png").exists() for n in (1, 2, 3)))

    def test_versions_without_committed_source_wait_for_the_owner(self):
        self.render("preview", OLD, changed="lost")
        self.bundle(changed="lost")
        self.put("exports/p007/film.mp4")
        self.put("renders/p007/drafts/cut.mp4")
        for plan in storage.LEVELS:
            self.assertEqual(self.survey().plan(plan, storage.WAITING), [])
        staged = self.put("projects/007-demo/a/scene.py", b"staged\n")
        self.git("add", "projects")  # an object without a commit is not a safe source
        self.assertNotIn(core.digest(staged), storage.committed(self.root))
        self.approve("completed", release_unrecoverable=True)
        self.assertEqual(len(self.survey().plan("balanced")), 6)

    def test_a_linked_frame_goes_only_with_all_its_names(self):
        old = self.render("preview", OLD, changed=True)
        self.link(old, "draft-film")
        self.assertEqual(len(self.survey().plan("balanced")), 6)
        self.link(old, "film")  # the finished film uses these frames too
        self.assertEqual(self.survey().plan("balanced"), [])
        os.link(self.root / old / "000001.png", self.root.parent / "elsewhere.png")
        gates = storage.WAITING
        self.assertNotIn(f"{old}/000001.png", self.survey().plan("aggressive", gates))

    def test_confirmation_tampering_and_running_renderers(self):
        self.render("preview", OLD, changed=True)
        before = self.names()
        with self.assertRaisesRegex(ValueError, "confirmation"):
            self.clean("balanced", confirm=None)
        with self.assertRaisesRegex(ValueError, "confirmation"):
            self.clean("balanced", confirm="0" * 12)
        path = self.root / "reports/generated/storage/m.json"
        manifest = core.read(path)
        manifest["files"].append(dict(manifest["files"][0], path="projects/007-demo/a/scene.py"))
        core.write(path, manifest)
        with self.assertRaisesRegex(ValueError, "confirmation"):
            storage.execute(path, manifest["id"], self.root)
        with self.assertRaisesRegex(ValueError, "another project"):
            self.clean("balanced", root=self.root.parent)
        with patch.object(storage, "renderers", return_value=["prism"]), self.assertRaisesRegex(ValueError, "Close prism"):
            self.clean("balanced")
        self.assertEqual(self.names() - before, {"reports/generated/storage/m.json"})

    def test_a_resealed_manifest_still_cannot_reach_kept_files(self):
        self.render("preview", OLD, changed=True)
        target = self.put("exports/p007/film.mp4")
        manifest = storage.make_manifest(self.survey(), "balanced")
        info = target.stat()
        entry = dict(size=info.st_size, mtime_ns=info.st_mtime_ns, ino=info.st_ino, kind="D", reason="")
        manifest["files"] = [dict(entry, path=p) for p in ("exports/p007/film.mp4", "../outside.txt")]
        manifest["id"] = storage.fingerprint(manifest)
        path = self.root / "reports/generated/storage/m.json"
        core.write(path, manifest)
        journal = storage.execute(path, manifest["id"], self.root)
        self.assertEqual(journal["removed"], [])
        self.assertEqual(len(journal["skipped"]), 2)
        self.assertTrue(target.exists())

    def test_changes_after_the_manifest_are_respected(self):
        old = self.render("preview", OLD, changed=True)
        journal = self.clean("balanced", before=lambda: (self.root / old / "000002.png").write_bytes(b"new"))
        self.assertEqual([s["path"] for s in journal["skipped"]], [f"{old}/000002.png"])
        self.assertTrue((self.root / old / "000002.png").exists())
        self.assertFalse((self.root / old / "000001.png").exists())

    def test_a_render_that_became_current_again_is_kept(self):
        old = self.render("preview", OLD, frames=2, changed=True)

        def restore():
            plan = self.root / old / "job-1.json"
            core.write(plan, dict(core.read(plan), inputs=self.inputs()))

        self.assertEqual(self.clean("balanced", before=restore)["removed"], [])

    def test_paths_cannot_leave_the_project(self):
        self.put("renders/x/file.png")
        outside = self.root.parent / "other"
        outside.mkdir()
        (outside / "file.png").write_bytes(b"x")
        self.junction(self.root / "renders/away", outside)
        self.assertTrue(storage.contained(self.root, "renders/x/file.png").is_file())
        for bad in ("../other/file.png", "renders/../../other/file.png", "/etc/passwd", "C:/Windows/win.ini", "renders\\x\\file.png",
                    "", "renders//x", "renders/away/file.png", "projects/007-demo/a/scene.py", ".git/HEAD", "exports/a.mp4", "renders/x"):  # fmt: skip
            with self.subTest(bad), self.assertRaises((ValueError, OSError)):
                storage.contained(self.root, bad)

    def test_recent_and_locked_renders_are_held(self):
        self.render("preview", OLD, changed=True)
        self.bundle()
        self.assertEqual(self.survey(age=0).plan("aggressive"), [])
        self.assertTrue(self.survey().plan("balanced"))
        lock = self.root / ".cache/prism.lock"
        script = (
            "import sys,os\nf=open(sys.argv[1],'r+b')\n"
            "if os.name=='nt':\n import msvcrt; msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)\n"
            "else:\n import fcntl; fcntl.flock(f,fcntl.LOCK_EX)\n"
            "print('held',flush=True); sys.stdin.read()"
        )
        with subprocess.Popen([sys.executable, "-c", script, str(lock)], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as other:
            other.stdout.readline()
            self.assertEqual(self.survey().plan("aggressive"), [])
            other.stdin.close()

    def test_finished_frames_need_an_intact_master(self):
        folder = self.render()
        self.link(folder, "film")
        plan = lambda: self.survey().plan("aggressive")  # noqa: E731
        job = self.survey().facts.job(folder)
        self.approve("active")
        self.assertEqual(plan(), [])
        self.approve("completed")
        self.assertEqual(plan(), [])
        for codec in storage.CODECS:
            movie = storage.make_master(self.root, folder, job, codec)
        self.assertGreaterEqual(core.read(movie.with_suffix(".json"))["worst_psnr_db"], storage.MASTER_PSNR)
        self.assertEqual(len(plan()), 6)
        good = movie.read_bytes()

        def damage():
            movie.write_bytes(bytes([good[0] ^ 1]) + good[1:])

        self.assertEqual(self.clean("aggressive", before=damage)["removed"], [])
        movie.write_bytes(good)
        self.assertEqual(len(self.clean("aggressive")["removed"]), 6)
        self.assertTrue(movie.exists())

    def test_a_master_is_refused_when_a_source_frame_is_damaged(self):
        folder = self.render()
        job = self.survey().facts.job(folder)
        (self.root / folder / "000002.png").write_bytes(b"broken")
        with self.assertRaisesRegex(ValueError, "fail their checksum"):
            storage.make_master(self.root, folder, job, "lossless")
        self.assertFalse((self.root / "masters").exists())

    def published_fixture(self):
        """A finished production with every kind of generated file, all more than an hour old."""
        film = self.root / "exports/p007/demo-captioned.mp4"
        film.parent.mkdir(parents=True)
        made = storage.ffmpeg("-f", "lavfi", "-i", "testsrc=s=90x160:d=0.2", "-f", "lavfi", "-i", "sine=d=0.2", "-pix_fmt", "yuv420p", film)
        self.assertEqual(made.returncode, 0, made.stderr)
        self.link(self.render(), "film")
        self.render("preview", OLD, changed="lost")
        self.bundle(changed="lost")
        for name in ("exports/p007/demo-clean.mp4", "exports/p007/demo.srt", "exports/p007/thumbnails/a.png", "exports/p007/audio/mix.wav", "exports/p007/notes.xyz",
                     "masters/p007-a/x.mkv", "masters/p007-a/x.json", "renders/p007/voice/line.wav", "renders/p007/audio/mix.wav", "renders/p007/try.py",
                     "previews/p007/c1.png", "renders/p008/film/000001.png"):  # fmt: skip
            self.put(name)
        return film

    def finalize(self, **options):
        real, ahead = storage.Survey, time.time() + 86400
        with patch.object(storage, "Survey", lambda root=None, assume=None: real(root, now=ahead, assume=assume)):
            return storage.finalize(["007"], root=self.root, **options)

    def test_finalize_is_a_dry_run_and_needs_confirmed_publication(self):
        args = cli.parser().parse_args(["storage", "finalize", "007", "--published"])
        self.assertFalse(args.apply)
        self.published_fixture()
        before, config = self.names(), (self.root / "config/storage.json").read_bytes()
        self.assertGreater(self.finalize(published=True), 0)
        self.assertGreater(self.finalize(), 0)
        with self.assertRaisesRegex(ValueError, "not a publication"):
            self.finalize(apply=True)
        self.assertEqual(self.names(), before)
        self.assertEqual((self.root / "config/storage.json").read_bytes(), config)

    def test_finalize_keeps_film_source_voice_and_records(self):
        film = self.published_fixture()
        good, before = film.read_bytes(), self.names()
        self.finalize(published=True, apply=True)
        left = self.names()
        self.assertEqual(film.read_bytes(), good)
        self.assertEqual(core.read(self.root / "config/storage.json")["productions"], {"007-demo": "published"})
        self.assertEqual(core.read(self.root / "projects/007-demo/published.json")["sha256"], core.digest(film))
        for name in ("exports/p007/demo.srt", "exports/p007/thumbnails/a.png", "exports/p007/notes.xyz", "renders/p007/voice/line.wav", "renders/p007/try.py",
                     "renders/p008/film/000001.png", f"renders/p007-a/bundles/film-{OLD}/export.log", f"renders/p007-a/cinema/film/{NOW}/job-1.json"):  # fmt: skip
            self.assertIn(name, left)
        self.assertEqual({n for n in before if n.startswith("projects/")} - left, set())
        kept = {n for n in left if n.endswith((".png", ".wav", ".mkv", ".bin", ".mp4"))}
        self.assertEqual(kept, {"exports/p007/demo-captioned.mp4", "exports/p007/thumbnails/a.png", "renders/p007/voice/line.wav", "renders/p008/film/000001.png"})

    def test_finalize_refuses_a_broken_film_and_uncommitted_source(self):
        film = self.published_fixture()
        good, before = film.read_bytes(), self.names()
        film.write_bytes(good[: len(good) // 2])
        with self.assertRaises(ValueError):
            self.finalize(published=True, apply=True)
        film.write_bytes(good)
        self.put("projects/007-demo/a/scene.py", b"build = 2\n")
        with self.assertRaisesRegex(ValueError, "Commit"):
            self.finalize(published=True, apply=True)
        self.assertEqual(self.names(), before)

    def test_a_film_changed_after_its_record_holds_everything(self):
        film = self.published_fixture()
        core.write(self.root / "projects/007-demo/published.json", dict(film="exports/p007/demo-captioned.mp4", bytes=film.stat().st_size, sha256="0" * 64))
        self.approve("published")
        self.assertTrue(self.survey().plan("conservative"))
        self.assertEqual(self.clean("conservative")["removed"], [])
        film.write_bytes(b"short")
        self.assertEqual(self.survey().plan("aggressive"), [])
        self.approve("shipped")
        with self.assertRaisesRegex(ValueError, "Unknown state"):
            self.survey()

    def test_a_render_retires_only_versions_git_can_recreate(self):
        old, lost, now = self.render("preview", OLD, changed=True), self.render("preview", "c" * 16, changed="lost"), self.render("preview")
        real, ahead = storage.Survey, time.time() + 86400
        self.assertEqual(storage.retire("p007-a"), 0)  # too recent
        with patch.object(storage, "Survey", lambda root=None: real(root, now=ahead)):
            self.approve("active", auto_retire=False)
            self.assertEqual(storage.retire("p007-a"), 0)
            self.approve("active")
            self.assertGreater(storage.retire("p007-a"), 0)
        self.assertFalse((self.root / old / "000001.png").exists())
        self.assertTrue((self.root / lost / "000001.png").exists() and (self.root / now / "000001.png").exists())

    def test_duplicates_compare_content(self):
        block = bytes(200_000)
        for name, data in dict(a=block, b=block, c=block[:-1] + b"x", d=block[:100_000] + b"y" + block[100_001:]).items():
            self.put(f"renders/dup/{name}", data)
        os.link(self.root / "renders/dup/a", self.root / "renders/dup/a-link")
        found = storage.duplicates(self.root, self.survey().files)
        self.assertEqual([len(g) for g in found], [2])
        self.assertIn("renders/dup/b", found[0])

    def test_forecast_and_disk_check(self):
        self.render()
        survey = self.survey()
        for name in ("007", "p007", "p007-a", "007-demo"):
            self.assertEqual(storage.resolve(name, survey.facts), "007-demo")
        with self.assertRaisesRegex(ValueError, "Unknown production"):
            storage.resolve("nothing", survey.facts)
        self.assertEqual(storage.forecast("007-demo", survey)["frames"], 3)
        job = dict(folder=str(self.root), size=[1080, 1920])
        usage = namedtuple("usage", "total used free")
        with patch.object(storage.shutil, "disk_usage", return_value=usage(0, 0, 25e9)):
            self.assertAlmostEqual(storage.preflight(job, 100) / 1e9, 1.08, 2)
            with self.assertRaisesRegex(ValueError, "keeps 20 GB clear"):
                storage.preflight(job, 600)


if __name__ == "__main__":
    unittest.main()
