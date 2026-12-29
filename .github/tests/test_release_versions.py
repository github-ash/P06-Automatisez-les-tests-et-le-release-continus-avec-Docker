import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


# Les tests copient les fichiers réels sans modifier le projet.
ROOT = Path(__file__).resolve().parents[2]


class ReleaseVersionTest(unittest.TestCase):
    def setUp(self):
        # Crée une arborescence temporaire par test et prévoit son nettoyage.
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        for directory in (".github/scripts", "P6_Front_Angular", "P6_Back_Java"):
            (self.root / directory).mkdir(parents=True)
        # Copie uniquement le script et les fichiers de version nécessaires.
        for relative in (
            ".github/scripts/sync-versions.py",
            "P6_Front_Angular/package.json",
            "P6_Front_Angular/package-lock.json",
            "P6_Back_Java/build.gradle",
        ):
            shutil.copy2(ROOT / relative, self.root / relative)

    def run_sync(self, version):
        # Lance la synchronisation dans la copie isolée.
        return subprocess.run(
            [sys.executable, str(self.root / ".github/scripts/sync-versions.py"), version],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_synchronizes_frontend_lockfile_and_backend(self):
        # Les quatre valeurs doivent être identiques après la mise à jour.
        result = self.run_sync("2.3.4")
        self.assertEqual(result.returncode, 0, result.stderr)
        package = json.loads((self.root / "P6_Front_Angular/package.json").read_text(encoding="utf-8"))
        lock = json.loads((self.root / "P6_Front_Angular/package-lock.json").read_text(encoding="utf-8"))
        gradle = (self.root / "P6_Back_Java/build.gradle").read_text(encoding="utf-8")
        self.assertEqual(package["version"], "2.3.4")
        self.assertEqual(lock["version"], "2.3.4")
        self.assertEqual(lock["packages"][""]["version"], "2.3.4")
        self.assertIn("version = '2.3.4'", gradle)

    def test_rejects_invalid_version_before_modifying_files(self):
        # Une version mal formée ne doit pas modifier package.json.
        package_file = self.root / "P6_Front_Angular/package.json"
        before = package_file.read_bytes()
        result = self.run_sync("1.2.3;exit 1")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(package_file.read_bytes(), before)

    def test_rejects_inconsistent_lockfile_without_modifying_package(self):
        # Une incohérence préexistante doit arrêter la synchronisation.
        package_file = self.root / "P6_Front_Angular/package.json"
        lock_file = self.root / "P6_Front_Angular/package-lock.json"
        before = package_file.read_bytes()
        lock = json.loads(lock_file.read_text(encoding="utf-8"))
        lock["version"] = "9.9.9"
        lock_file.write_text(json.dumps(lock), encoding="utf-8")
        result = self.run_sync("2.3.4")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("versions are inconsistent", result.stderr)
        self.assertEqual(package_file.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
