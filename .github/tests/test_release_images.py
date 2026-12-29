import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


# Localise le script de publication à tester depuis la racine du dépôt.
ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / ".github" / "scripts" / "tag-release-images.sh"


class ReleaseImageTest(unittest.TestCase):
    def setUp(self):
        # Isole chaque scénario et supprime ses fichiers temporaires ensuite.
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.log = self.root / "docker.log"
        # Remplace Docker par un faux exécutable qui enregistre les commandes.
        docker = self.root / "docker"
        docker.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$DOCKER_LOG"\n', encoding="utf-8")
        docker.chmod(0o755)
        # Fournit des valeurs fictives pour ne pas publier de véritables images.
        self.env = os.environ.copy()
        self.env.update({
            "PATH": str(self.root) + os.pathsep + self.env.get("PATH", ""),
            "DOCKER_LOG": self.log.as_posix(),
            "REGISTRY": "ghcr.io",
            "GITHUB_REPOSITORY": "Example/Project",
            "GITHUB_SHA": "a" * 40,
        })
        self.bash = os.environ.get("BASH") or shutil.which("bash")
        if not self.bash:
            self.fail("Bash is required to test the release image script")

    def run_script(self, version):
        # Capture la sortie et le code de retour du script Bash.
        return subprocess.run(
            [self.bash, str(SCRIPT), version],
            env=self.env,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_tags_and_pushes_both_previously_verified_images(self):
        result = self.run_script("1.2.3")
        self.assertEqual(result.returncode, 0, result.stderr)
        prefix = "ghcr.io/example/project"
        sha = "a" * 40
        # Les deux images sont récupérées et taguées avant leur publication.
        self.assertEqual(self.log.read_text(encoding="utf-8").splitlines(), [
            f"pull {prefix}/frontend:main-{sha}",
            f"tag {prefix}/frontend:main-{sha} {prefix}/frontend:1.2.3",
            f"pull {prefix}/backend:main-{sha}",
            f"tag {prefix}/backend:main-{sha} {prefix}/backend:1.2.3",
            f"push {prefix}/frontend:1.2.3",
            f"push {prefix}/backend:1.2.3",
        ])

    def test_rejects_invalid_version_without_running_docker(self):
        # Une version invalide ne doit lancer aucune commande Docker.
        result = self.run_script("1.2.3;exit 1")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.log.exists())

    def test_rejects_invalid_sha_without_running_docker(self):
        # Le SHA identifie l'image vérifiée ; il doit être valide.
        self.env["GITHUB_SHA"] = "invalid"
        result = self.run_script("1.2.3")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.log.exists())


if __name__ == "__main__":
    unittest.main()
