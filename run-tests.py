#!/usr/bin/env python3
"""Run both application test suites and collect their JUnit XML reports."""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path


# Les chemins restent valides quel que soit le répertoire de lancement.
ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "test-results"


# Distingue les prérequis manquants d'un échec des tests.
class PrerequisiteError(Exception):
    pass


def remove_generated_path(path):
    # Ne suit pas les liens symboliques lors du nettoyage des résultats.
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.exists():
        shutil.rmtree(path)


def find_projects():
    frontend = None
    backend = None

    # Identifie les projets par leurs fichiers de configuration respectifs.
    for path in ROOT.iterdir():
        if not path.is_dir():
            continue
        if (path / "package.json").is_file():
            frontend = path
        if (path / "build.gradle").is_file():
            backend = path

    if frontend is None or backend is None:
        raise PrerequisiteError(
            "Could not find both a frontend package.json and backend build.gradle."
        )

    return frontend, backend


def find_chrome():
    # Respecte d'abord un navigateur explicitement défini pour Karma.
    configured = os.environ.get("CHROME_BIN")
    if configured:
        resolved = shutil.which(configured)
        if resolved:
            return resolved
        configured_path = Path(configured)
        if configured_path.is_file():
            return str(configured_path)

    # Recherche ensuite un navigateur compatible disponible dans le PATH.
    for executable in (
        "chrome",
        "chrome.exe",
        "google-chrome",
        "chromium",
        "chromium-browser",
        "msedge",
        "msedge.exe",
    ):
        resolved = shutil.which(executable)
        if resolved:
            return resolved

    # Sous Windows, Chrome et Edge ne sont pas toujours présents dans le PATH.
    if os.name == "nt":
        candidates = (
            Path(os.environ.get("PROGRAMFILES", "C:/Program Files"))
            / "Google/Chrome/Application/chrome.exe",
            Path(os.environ.get("PROGRAMFILES(X86)", "C:/Program Files (x86)"))
            / "Google/Chrome/Application/chrome.exe",
            Path(os.environ.get("LOCALAPPDATA", ""))
            / "Google/Chrome/Application/chrome.exe",
            Path(os.environ.get("PROGRAMFILES", "C:/Program Files"))
            / "Microsoft/Edge/Application/msedge.exe",
            Path(os.environ.get("PROGRAMFILES(X86)", "C:/Program Files (x86)"))
            / "Microsoft/Edge/Application/msedge.exe",
            Path(os.environ.get("LOCALAPPDATA", ""))
            / "Microsoft/Edge/Application/msedge.exe",
        )
        for candidate in candidates:
            if candidate.is_file():
                return str(candidate)

    return None


def check_prerequisites(frontend, backend):
    missing = []

    # Vérifie que le frontend expose bien une commande npm test.
    try:
        package = json.loads((frontend / "package.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        missing.append(f"Could not read frontend package.json: {error}")
    else:
        if not package.get("scripts", {}).get("test"):
            missing.append("The frontend package.json does not define an npm test script.")

    # Signale les outils et dépendances frontend manquants avant tout lancement.
    if shutil.which("node") is None:
        missing.append("Node.js is required.")
    if shutil.which("npm") is None:
        missing.append("npm is required.")
    if not (frontend / "node_modules" / "@angular" / "cli").is_dir():
        missing.append("Frontend dependencies are missing; run npm ci in P6_Front_Angular.")
    if not (frontend / "node_modules" / "karma-junit-reporter").is_dir():
        missing.append("karma-junit-reporter is missing; run npm ci in P6_Front_Angular.")

    # Gradle 8.7 nécessite ici un JDK compatible ; le projet recommande Java 21.
    if shutil.which("java") is None or shutil.which("javac") is None:
        missing.append("A JDK is required; install JDK 21 and add it to PATH.")
    else:
        version = subprocess.run(
            ["java", "-version"],
            capture_output=True,
            text=True,
            check=False,
        )
        version_text = version.stdout + version.stderr
        match = re.search(r'version\s+"?(\d+)', version_text)
        if version.returncode != 0 or match is None:
            missing.append("Could not determine the Java version.")
        elif not 17 <= int(match.group(1)) <= 21:
            missing.append(
                f"Java {match.group(1)} is not supported by this Gradle wrapper; use JDK 21."
            )

    # Sélectionne le wrapper et l'interpréteur adaptés au système.
    wrapper = backend / ("gradlew.bat" if os.name == "nt" else "gradlew")
    if not wrapper.is_file():
        missing.append(f"Gradle wrapper not found: {wrapper.name}.")
    if os.name == "nt" and shutil.which(os.environ.get("COMSPEC", "cmd.exe")) is None:
        missing.append("cmd.exe is required to run the Gradle wrapper on Windows.")
    if os.name != "nt" and shutil.which("sh") is None:
        missing.append("A POSIX shell is required to run the Gradle wrapper.")

    # Karma lance les tests Angular dans un navigateur sans interface.
    chrome = find_chrome()
    if chrome is None:
        missing.append(
            "Chrome, Chromium, or Microsoft Edge is required by the Angular Karma test configuration."
        )

    # Regroupe tous les prérequis manquants dans un seul message.
    if missing:
        raise PrerequisiteError("\n".join(f"- {item}" for item in missing))

    return chrome


def run_command(label, command, cwd, environment=None):
    print(f"\n== {label} ==")
    print(f"$ {' '.join(command)}")
    # Conserve le code de sortie pour déterminer le résultat global.
    try:
        result = subprocess.run(command, cwd=cwd, env=environment, check=False)
    except OSError as error:
        print(f"Could not start {label}: {error}", file=sys.stderr)
        return 127

    print(f"{label} exit code: {result.returncode}")
    return result.returncode


def npm_test_command():
    # Sur Windows, npm est lancé par son interpréteur de commandes.
    if os.name == "nt":
        return [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/c", "npm test"]
    return ["npm", "test"]


def gradle_test_command():
    # Utilise le wrapper Gradle du projet plutôt qu'une installation globale.
    if os.name == "nt":
        return [
            os.environ.get("COMSPEC", "cmd.exe"),
            "/d",
            "/c",
            "gradlew.bat clean test --no-daemon",
        ]
    return ["sh", "./gradlew", "clean", "test", "--no-daemon"]


def collect_reports(source, destination, label):
    # Une suite sans rapport XML est considérée comme incomplète.
    reports = sorted(source.rglob("*.xml")) if source.is_dir() else []
    if not reports:
        print(f"No JUnit XML reports were generated for {label}.", file=sys.stderr)
        return False

    # Préserve les sous-dossiers pour éviter les collisions de noms.
    destination.mkdir(parents=True, exist_ok=True)
    for report in reports:
        target = destination / report.relative_to(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(report, target)

    print(f"Collected {len(reports)} JUnit report(s) in {destination.relative_to(ROOT)}.")
    return True


def main():
    try:
        frontend, backend = find_projects()

        # Évite de confondre d'anciens rapports avec ceux de cette exécution.
        remove_generated_path(RESULTS)
        remove_generated_path(frontend / "reports")

        # Arrête le script avant les tests si un prérequis manque.
        chrome = check_prerequisites(frontend, backend)
    except PrerequisiteError as error:
        print(f"Prerequisite check failed:\n{error}", file=sys.stderr)
        return 2

    # Transmet le navigateur détecté à Karma sans modifier l'environnement global.
    RESULTS.mkdir(parents=True, exist_ok=True)
    frontend_environment = os.environ.copy()
    frontend_environment["CHROME_BIN"] = chrome

    # Exécute le frontend et conserve ses rapports, même en cas d'échec.
    frontend_exit = run_command(
        "Frontend tests",
        npm_test_command(),
        frontend,
        frontend_environment,
    )
    frontend_reports = collect_reports(
        frontend / "reports",
        RESULTS / "frontend",
        "frontend",
    )
    remove_generated_path(frontend / "reports")

    # Exécute aussi le backend si les tests frontend ont échoué.
    backend_exit = run_command(
        "Backend tests",
        gradle_test_command(),
        backend,
    )
    backend_reports = collect_reports(
        backend / "build" / "test-results" / "test",
        RESULTS / "backend",
        "backend",
    )

    # La CI reçoit un échec si une suite échoue ou ne produit pas de rapport.
    failed = (
        frontend_exit != 0
        or backend_exit != 0
        or not frontend_reports
        or not backend_reports
    )
    if failed:
        print("One or more test suites failed; see test-results/ for available reports.")
        return 1

    print(f"\nBoth test suites passed. JUnit reports are in {RESULTS.relative_to(ROOT)}.")
    return 0


# Retourne le code de résultat au shell ou au workflow GitHub Actions.
if __name__ == "__main__":
    sys.exit(main())
