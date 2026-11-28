from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from amai.site import compile_site
from amai.store import Store


class WorkspaceTests(unittest.TestCase):
    def test_pause_reload_resume_cancel(self):
        with TemporaryDirectory() as folder:
            database = Path(folder) / "db.sqlite"
            store = Store(database)
            job = store.enqueue("FAQ", "Create a public FAQ for books.")
            store.claim()
            store.checkpoint(job, {"plan": "saved"}, "system", "plan", {"message":"saved"})
            store.control(job, "pause")
            restored = Store(database)
            restored.recover()
            self.assertEqual(restored.job(job)["status"],"paused")
            restored.control(job,"resume")
            self.assertEqual(restored.claim()["checkpoint"],'{"plan": "saved"}')
            restored.control(job,"cancel")
            restored.finish(job,"completed")
            self.assertEqual(restored.job(job)["status"],"cancelled")

    def test_sandbox_source_filters(self):
        site = compile_site('<style>h1{color:green}</style><main><h1 onclick="bad()">Test</h1>'
                            '<a href="https://example.com">escape</a><a href="#local">local</a></main>', "Test")
        self.assertNotIn("onclick",site)
        self.assertNotIn("example.com",site)
        self.assertIn('href="#local"',site)
        with self.assertRaises(ValueError):
            compile_site('<style>@import "https://example.com";</style><main>test</main>',"Test")
        with self.assertRaises(ValueError):
            compile_site('<style>h1{color:green}</style><main><script>1</script></main>',"Test")

    def test_revision_needs_existing_version(self):
        with TemporaryDirectory() as folder:
            store = Store(Path(folder) / "db.sqlite")
            with self.assertRaises(ValueError):
                store.enqueue(None,"Please revise this site.","missing","missing")
