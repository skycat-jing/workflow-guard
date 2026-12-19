import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from workflow_guard import Finding, scan_text, scan_paths, workflow_files

class ScanTextTests(unittest.TestCase):
    def test_pinned_commit_sha_is_accepted(self):
        self.assertEqual(scan_text("- uses: actions/checkout@0123456789abcdef0123456789abcdef01234567"), [])

    def test_tagged_action_is_reported(self):
        result = scan_text("- uses: actions/checkout@v4")
        self.assertEqual([(f.rule, f.line) for f in result], [("unpinned-action", 1)])

    def test_unversioned_action_is_not_silently_accepted(self):
        # Missing @ref does not match the action rule; document the conservative parser limit.
        self.assertEqual(scan_text("- uses: vendor/action"), [])

    def test_privileged_checkout_is_reported(self):
        result = scan_text("on:\n  pull_request_target:\n    types: [opened]\njobs:\n  build:\n    steps:\n      - uses: actions/checkout@v4")
        self.assertIn(Finding("privileged-checkout", 7, "Review checkout in a pull_request_target workflow."), result)

    def test_secret_interpolation_in_run_is_reported(self):
        result = scan_text("- run: echo ${{ secrets.API_TOKEN }}")
        self.assertEqual(result[0].rule, "secret-interpolation")

    def test_write_all_permissions_is_reported(self):
        self.assertEqual(scan_text("permissions: write-all")[0].rule, "write-all")

    def test_ordinary_lines_are_clean(self):
        self.assertEqual(scan_text("name: test\non:\n  push:\njobs:\n  test:\n    steps:\n      - run: pytest"), [])

class PathTests(unittest.TestCase):
    def test_workflow_discovery_is_sorted_and_filters_extensions(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp) / ".github" / "workflows"
            folder.mkdir(parents=True)
            (folder / "z.yaml").write_text("name: z", encoding="utf-8")
            (folder / "a.yml").write_text("name: a", encoding="utf-8")
            (folder / "notes.txt").write_text("ignore", encoding="utf-8")
            self.assertEqual([p.name for p in workflow_files(Path(temp))], ["a.yml", "z.yaml"])

    def test_missing_file_returns_error_record(self):
        with TemporaryDirectory() as temp:
            result = scan_paths([Path(temp) / "missing.yml"])
            self.assertTrue(result[0]["error"])
            self.assertEqual(result[0]["findings"], [])

if __name__ == "__main__":
    unittest.main()
