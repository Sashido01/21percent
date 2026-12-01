import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from asset_catalog import collect, render, replace_block, retain, run, blob_digest
class AssetCatalogTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        subprocess.run(["git","init","-q",str(self.root)],check=True)
        (self.root/"assets").mkdir()
        (self.root/"docs").mkdir()
        self.file = self.root/"assets/mark.svg"
        self.file.write_bytes(b"<svg/>")
        self.git("add","assets/mark.svg")
        self.manifest = collect(self.root)
        (self.root/"assets/catalog.json").write_text(json.dumps(self.manifest),encoding="utf-8")
        page = replace_block("<!-- asset-catalog:start -->\n<!-- asset-catalog:end -->\n", render(self.manifest))
        (self.root/"assets/README.md").write_text(page,encoding="utf-8")
    def git(self,*args):
        return subprocess.check_output(["git","-C",str(self.root),*args])
    def test_exact_git_blob_and_catalog(self):
        self.assertEqual(self.manifest["assets"][0]["git_blob"], self.git("hash-object","assets/mark.svg").decode().strip())
        self.assertEqual(run(self.root)["files"],1)
    def test_modified_bytes_rejected(self):
        self.file.write_bytes(b"<svg>changed</svg>")
        with self.assertRaisesRegex(ValueError,"differs"):
            run(self.root)
    def test_deleted_asset_rejected_even_on_write(self):
        self.git("rm","-f","assets/mark.svg")
        with self.assertRaisesRegex(ValueError,"removed"):
            run(self.root,True)
    def test_untracked_asset_then_addition(self):
        (self.root/"docs/new.png").write_bytes(b"fixture")
        with self.assertRaisesRegex(ValueError,"Untracked"):
            run(self.root)
        self.git("add","docs/new.png")
        self.assertEqual(run(self.root,True)["files"],2)
        self.assertEqual(run(self.root)["files"],2)
    def test_baseline_removal_and_bad_markers(self):
        with self.assertRaisesRegex(ValueError,"removed"):
            retain({"assets":[{"path":"old.svg"}]}, self.manifest)
        with self.assertRaisesRegex(ValueError,"markers"):
            replace_block("missing","")
if __name__ == "__main__":
    unittest.main()
