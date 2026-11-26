import importlib.machinery
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "check-frontmatter")


def load_module():
    loader = importlib.machinery.SourceFileLoader("check_frontmatter", SCRIPT)
    spec = importlib.util.spec_from_loader("check_frontmatter", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


cf = load_module()


class CheckFrontmatterTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def write(self, folder, content):
        d = os.path.join(self.tmp.name, folder)
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, "SKILL.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return path

    def errors(self, folder, content):
        return cf.check_file(self.write(folder, content))

    def test_valid(self):
        self.assertEqual(self.errors("my-skill", "---\nname: my-skill\ndescription: Does a thing.\n---\n# Body\n"), [])

    def test_valid_quoted_and_optional_keys(self):
        content = '---\nname: "my-skill"\ndescription: \'Does: a thing\'\ndisable-model-invocation: true\nargument-hint: <task>\n---\n'
        self.assertEqual(self.errors("my-skill", content), [])

    def test_missing_frontmatter(self):
        self.assertEqual(self.errors("my-skill", "# No frontmatter\n"), ["missing frontmatter"])

    def test_unclosed_frontmatter(self):
        self.assertEqual(self.errors("my-skill", "---\nname: my-skill\n"), ["missing frontmatter"])

    def test_missing_name(self):
        errs = self.errors("my-skill", "---\ndescription: x\n---\n")
        self.assertIn("missing name", errs)

    def test_missing_description(self):
        errs = self.errors("my-skill", "---\nname: my-skill\n---\n")
        self.assertIn("missing description", errs)

    def test_name_folder_mismatch(self):
        errs = self.errors("other", "---\nname: my-skill\ndescription: x\n---\n")
        self.assertTrue(any("does not match folder" in e for e in errs))

    def test_name_not_kebab(self):
        errs = self.errors("My_Skill", "---\nname: My_Skill\ndescription: x\n---\n")
        self.assertTrue(any("not kebab-case" in e for e in errs))

    def test_empty_description(self):
        errs = self.errors("my-skill", '---\nname: my-skill\ndescription: ""\n---\n')
        self.assertIn("empty description", errs)

    def test_long_description(self):
        errs = self.errors("my-skill", "---\nname: my-skill\ndescription: " + "a" * 1025 + "\n---\n")
        self.assertTrue(any("max 1024" in e for e in errs))

    def test_unknown_key(self):
        errs = self.errors("my-skill", "---\nname: my-skill\ndescription: x\ntools: Bash\n---\n")
        self.assertIn("unknown key 'tools'", errs)

    def test_bad_disable_model_invocation(self):
        errs = self.errors("my-skill", "---\nname: my-skill\ndescription: x\ndisable-model-invocation: yes\n---\n")
        self.assertTrue(any("must be true or false" in e for e in errs))

    def test_folded_description(self):
        content = "---\nname: my-skill\ndescription: >\n  First line\n  second line.\n---\n"
        path = self.write("my-skill", content)
        data, err = cf.parse_frontmatter(content)
        self.assertIsNone(err)
        self.assertEqual(data["description"], "First line second line.")
        self.assertEqual(cf.check_file(path), [])

    def test_folded_strip_and_literal(self):
        content = "---\nname: my-skill\ndescription: >-\n  A\n  B\nlicense: |\n  line1\n  line2\n---\n"
        data, _ = cf.parse_frontmatter(content)
        self.assertEqual(data["description"], "A B")
        self.assertEqual(data["license"], "line1\nline2")

    def test_cli_exit_codes(self):
        good = self.write("good-one", "---\nname: good-one\ndescription: x\n---\n")
        bad = self.write("bad-one", "---\nname: wrong\ndescription: x\n---\n")
        ok = subprocess.run([sys.executable, SCRIPT, good], capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0)
        fail = subprocess.run([sys.executable, SCRIPT, bad], capture_output=True, text=True)
        self.assertEqual(fail.returncode, 1)
        self.assertIn(f"{bad}: ", fail.stdout)


if __name__ == "__main__":
    unittest.main()
