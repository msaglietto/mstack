"""Tests for keys.mjs, on hand-built mutation and coverage reports."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "keys.mjs"
NODE = shutil.which("node")


def mutant(mutator, line, start, end, replacement, status):
    return {
        "mutatorName": mutator,
        "replacement": replacement,
        "status": status,
        "location": {"start": {"line": line, "column": start}, "end": {"line": line, "column": end}},
    }


@unittest.skipIf(NODE is None, "node not installed")
class KeysTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.dir)

    def run_keys(self, *args):
        return subprocess.run([NODE, str(SCRIPT), *map(str, args)], capture_output=True, text=True)

    def write(self, name, obj):
        path = self.dir / name
        path.write_text(json.dumps(obj) if not isinstance(obj, str) else obj)
        return path

    def mutation_report(self, source, mutants):
        return {"schemaVersion": "1", "thresholds": {}, "files": {"src/a.ts": {"language": "typescript", "source": source, "mutants": mutants}}}

    def test_mutation_keys_ignore_moved_lines(self):
        before = self.write("b.json", self.mutation_report(
            "if (x > 0) return 1;\n",
            [mutant("EqualityOperator", 1, 5, 10, "x >= 0", "Killed")]))
        after = self.write("a.json", self.mutation_report(
            "// moved\n\nif (x > 0) return 1;\n",
            [mutant("EqualityOperator", 3, 5, 10, "x >= 0", "Killed")]))
        b, a = self.run_keys("mutation", before).stdout, self.run_keys("mutation", after).stdout
        self.assertEqual(b, a)
        self.assertEqual(b.strip(), "src/a.ts|EqualityOperator|x > 0|x >= 0#1\tKilled")

    def test_mutation_diff_fails_on_a_lost_kill_and_lists_gone_sites(self):
        src = "a(x > 0);\nb(y < 1);\n"
        before = self.write("b.json", self.mutation_report(src, [
            mutant("EqualityOperator", 1, 3, 8, "x >= 0", "Killed"),
            mutant("EqualityOperator", 2, 3, 8, "y <= 1", "Timeout"),
        ]))
        after = self.write("a.json", self.mutation_report("a(x > 0);\n", [
            mutant("EqualityOperator", 1, 3, 8, "x >= 0", "Survived"),
        ]))
        bk, ak = self.dir / "b.txt", self.dir / "a.txt"
        bk.write_text(self.run_keys("mutation", before).stdout)
        ak.write_text(self.run_keys("mutation", after).stdout)
        r = self.run_keys("diff", "mutation", bk, ak)
        self.assertEqual(r.returncode, 1)
        self.assertIn("not killed after: 1", r.stdout)
        self.assertIn("x > 0|x >= 0#1\tKilled -> Survived", r.stdout)
        self.assertIn("gone after (each must be in removed code): 1", r.stdout)
        self.assertIn("y < 1|y <= 1#1", r.stdout)

    def test_mutation_diff_passes_when_kills_hold(self):
        report = self.write("r.json", self.mutation_report("a(x > 0);\n", [mutant("EqualityOperator", 1, 3, 8, "x >= 0", "Killed")]))
        keys = self.dir / "k.txt"
        keys.write_text(self.run_keys("mutation", report).stdout)
        self.assertEqual(self.run_keys("diff", "mutation", keys, keys).returncode, 0)

    def coverage(self, src_path, branches):
        """branches: list of (type, [(line, start, end, hits), ...])"""
        b, bm = {}, {}
        for i, (kind, locs) in enumerate(branches):
            bm[str(i)] = {
                "type": kind,
                "loc": {"start": {"line": locs[0][0], "column": locs[0][1]}, "end": {"line": locs[0][0], "column": locs[0][2]}},
                "locations": [{"start": {"line": l, "column": s}, "end": {"line": l, "column": e}} for l, s, e, _ in locs],
            }
            b[str(i)] = [h for *_, h in locs]
        return {str(src_path): {"path": str(src_path), "b": b, "branchMap": bm}}

    def test_coverage_keys_and_diff(self):
        root = self.dir / "proj"
        root.mkdir()
        src = root / "lib.js"
        src.write_text("const a = x ? 1 : 2;\nconst b = y ? 3 : 4;\n")
        before = self.write("b.json", self.coverage(src, [
            ("cond-expr", [(1, 14, 15, 1), (1, 18, 19, 0)]),
            ("cond-expr", [(2, 14, 15, 2), (2, 18, 19, 1)]),
        ]))
        keys = self.run_keys("coverage", before, root).stdout.splitlines()
        self.assertEqual(keys, ["lib.js|cond-expr|1#1", "lib.js|cond-expr|3#1", "lib.js|cond-expr|4#1"])
        bk = self.dir / "b.txt"
        bk.write_text("\n".join(keys) + "\n")

        src.write_text("// moved\nconst a = x ? 1 : 2;\nconst b = y ? 3 : 4;\n")
        after = self.write("a.json", self.coverage(src, [
            ("cond-expr", [(2, 14, 15, 1), (2, 18, 19, 0)]),
            ("cond-expr", [(3, 14, 15, 2), (3, 18, 19, 0)]),
        ]))
        ak = self.dir / "a.txt"
        ak.write_text(self.run_keys("coverage", after, root).stdout)
        r = self.run_keys("diff", "coverage", bk, ak)
        self.assertEqual(r.returncode, 0)
        self.assertIn("gone after (each must be in removed code): 1", r.stdout)
        self.assertIn("lib.js|cond-expr|4#1", r.stdout)

    def test_bad_arguments(self):
        r = self.run_keys("nope")
        self.assertEqual(r.returncode, 2)
        self.assertIn("usage:", r.stderr)


if __name__ == "__main__":
    unittest.main()
