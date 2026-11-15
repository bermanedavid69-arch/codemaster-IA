"""Orchestration GitHub Actions ↔ Kaggle pour l'entraînement CodeMaster.

Toutes les interactions avec le CLI Kaggle passent par un « runner » injectable :
les tests simulent Kaggle sans réseau, sans GPU et sans quota.

Limites connues (à lire avant de se fier à ce module) :
- Les messages exacts du CLI Kaggle ne sont pas garantis stables entre versions. La
  disponibilité d'un dataset n'est donc PAS déduite d'un mot-clé de statut, mais de la
  combinaison : fichiers requis listés + manifest.json téléchargé depuis Kaggle dont
  l'empreinte (dataset_fingerprint) égale celle du payload envoyé. Le statut Kaggle ne
  sert que de diagnostic et à détecter une erreur franche.
- La vérification « dataset attaché au kernel » repose sur `kaggle kernels pull -m`.
- Aucun de ces appels n'a pu être exécuté contre Kaggle lors de l'écriture : ils sont
  vérifiés par des tests simulés uniquement.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from pipeline_checks import (
    DATASET_SLUG, KERNEL_SLUG, REQUIRED_DATA_FILES, REQUIRED_SCRIPTS, STATE_COMPLETED, STATE_PARTIAL,
    ArtifactValidationError, PipelineError, log_event, validate_artifacts, verify_dataset_contents,
)

REQUIRED_REMOTE_FILES = tuple(f"data/{n}" for n in REQUIRED_DATA_FILES) + tuple(REQUIRED_SCRIPTS)
OWNER_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
SLUG_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]{2,49}$")
CONFIG_PLACEHOLDER = '"__CODEMASTER_CONFIG__"'


class KaggleError(PipelineError):
    """Erreur de base des interactions Kaggle."""


class KaggleConnectionError(KaggleError):
    """Kaggle injoignable (réseau, délai dépassé, limite de débit)."""


class KaggleAuthError(KaggleError):
    """Identifiants Kaggle refusés ou absents."""


class InvalidDatasetRefError(KaggleError):
    """Identifiant ou métadonnées de dataset incorrects."""


class DatasetUnavailableError(KaggleError):
    """Le dataset n'est pas devenu disponible dans le délai imparti."""


class DatasetMissingFilesError(DatasetUnavailableError):
    """Le dataset existe mais il lui manque des fichiers attendus."""


class DatasetStaleError(DatasetUnavailableError):
    """Kaggle sert encore une ancienne version du dataset."""


class DatasetProcessingError(KaggleError):
    """Kaggle signale une erreur franche de traitement du dataset (inutile de patienter)."""


class KernelError(KaggleError):
    """Le kernel a échoué, a été annulé ou n'est pas correctement configuré."""


@dataclass
class CmdResult:
    returncode: int
    stdout: str = ""
    stderr: str = ""

    @property
    def text(self) -> str:
        return f"{self.stdout}\n{self.stderr}".strip()


Runner = Callable[[list[str]], CmdResult]


def default_runner(args: list[str]) -> CmdResult:
    try:
        proc = subprocess.run(["kaggle", *args], capture_output=True, text=True, timeout=600)
    except subprocess.TimeoutExpired:
        return CmdResult(124, "", "timed out")
    except FileNotFoundError:
        return CmdResult(127, "", "kaggle CLI not installed")
    return CmdResult(proc.returncode, proc.stdout, proc.stderr)


# --------------------------------------------------------------------------
# Identifiants et métadonnées
# --------------------------------------------------------------------------
def slugify(title: str) -> str:
    return re.sub(r"-{2,}", "-", re.sub(r"[^a-z0-9]+", "-", title.lower())).strip("-")


def validate_dataset_ref(ref: str, expected_owner: str, expected_slug: str = DATASET_SLUG) -> tuple[str, str]:
    if not isinstance(ref, str) or ref.count("/") != 1:
        raise InvalidDatasetRefError(f"Identifiant Kaggle invalide : {ref!r} (format attendu : propriétaire/slug).")
    owner, slug = ref.split("/")
    if not OWNER_PATTERN.match(owner):
        raise InvalidDatasetRefError(f"Propriétaire Kaggle invalide : {owner!r}.")
    if owner.lower() != expected_owner.lower():
        raise InvalidDatasetRefError(
            f"Le propriétaire du dataset ({owner}) ne correspond pas à KAGGLE_USERNAME ({expected_owner})."
        )
    if not SLUG_PATTERN.match(slug):
        raise InvalidDatasetRefError(f"Slug de dataset invalide : {slug!r}.")
    if slug != expected_slug:
        raise InvalidDatasetRefError(f"Slug inattendu : {slug!r} (attendu {expected_slug!r}).")
    return owner, slug


def check_payload_metadata(payload_dir: Path, username: str) -> dict:
    payload_dir = Path(payload_dir)
    meta_path = payload_dir / "dataset-metadata.json"
    if not meta_path.is_file():
        raise InvalidDatasetRefError(f"dataset-metadata.json absent de {payload_dir}.")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    ref = meta.get("id", "")
    _, slug = validate_dataset_ref(ref, username)
    title = meta.get("title", "")
    if not 6 <= len(title) <= 50:
        raise InvalidDatasetRefError(f"Titre de dataset invalide ({len(title)} caractères, 6 à 50 attendus).")
    if slugify(title) != slug:
        raise InvalidDatasetRefError(
            f"Le titre {title!r} donne le slug {slugify(title)!r}, différent de l'identifiant {slug!r} : "
            "le dossier monté dans Kaggle pourrait porter un autre nom."
        )
    return meta


def payload_fingerprint(payload_dir: Path) -> str:
    summary = verify_dataset_contents(Path(payload_dir))
    return summary["fingerprint"]


# --------------------------------------------------------------------------
# Classification des échecs du CLI
# --------------------------------------------------------------------------
_NETWORK = ("connection", "timed out", "timeout", "name resolution", "temporary failure", "max retries",
            "ssl", "502", "503", "504", "429", "too many requests", "reset by peer", "unreachable")
_AUTH = ("401", "unauthorized", "invalid credentials", "could not find kaggle.json", "authenticate",
         "access_token", "api token", "credentials")
_NOT_FOUND = ("404", "not found", "does not exist", "could not find", "403", "forbidden", "no such dataset")


def classify_failure(result: CmdResult) -> str:
    """ok | network | auth | not_found | other. À n'utiliser qu'après un test d'authentification réussi
    pour interpréter not_found (Kaggle répond parfois 403 pour un dataset privé inexistant)."""
    if result.returncode == 0:
        return "ok"
    low = result.text.lower()
    if any(k in low for k in _NETWORK) or result.returncode == 124:
        return "network"
    if any(k in low for k in _AUTH):
        return "auth"
    if any(k in low for k in _NOT_FOUND):
        return "not_found"
    return "other"


def _raise_for(result: CmdResult, context: str) -> None:
    kind = classify_failure(result)
    snippet = result.text[-400:]
    if kind == "network":
        raise KaggleConnectionError(f"{context} : Kaggle injoignable ({snippet})")
    if kind == "auth":
        raise KaggleAuthError(f"{context} : identifiants refusés ({snippet})")
    raise KaggleError(f"{context} : échec du CLI Kaggle ({snippet})")


def probe_auth(runner: Runner, attempts: int = 3, sleep: Callable[[float], None] = time.sleep, base_delay: float = 5.0) -> None:
    """Prouve connectivité + identifiants avant de créer quoi que ce soit."""
    last = CmdResult(1, "", "no attempt")
    for attempt in range(1, attempts + 1):
        last = runner(["datasets", "list", "--mine"])
        kind = classify_failure(last)
        if kind == "ok":
            log_event("kaggle_auth_ok", attempt=attempt)
            return
        log_event("kaggle_probe_failed", attempt=attempt, kind=kind)
        if kind in ("auth", "not_found"):  # 401/403 sur une simple liste = identifiants refusés
            raise KaggleAuthError(f"Test de connexion Kaggle : identifiants refusés ({last.text[-300:]})")
        if attempt < attempts:
            sleep(base_delay * attempt)
    _raise_for(last, "Test de connexion Kaggle")


# --------------------------------------------------------------------------
# Dataset : existence, fichiers, version distante
# --------------------------------------------------------------------------
def dataset_exists(runner: Runner, ref: str) -> bool:
    result = runner(["datasets", "status", ref])
    kind = classify_failure(result)
    if kind == "ok":
        return True
    if kind == "not_found":
        return False
    _raise_for(result, f"Lecture du dataset {ref}")
    return False  # pragma: no cover


def list_remote_files(runner: Runner, ref: str) -> list[str]:
    result = runner(["datasets", "files", ref, "-v"])
    if result.returncode != 0:
        raise KaggleError(f"Liste des fichiers de {ref} impossible : {result.text[-300:]}")
    names: list[str] = []
    for line in result.stdout.splitlines():
        line = line.strip()
        if not line or line.lower().startswith(("name", "---", "next page")):
            continue
        token = line.split(",")[0] if "," in line else line.split()[0]
        names.append(token.strip())
    return names


def missing_remote_files(listed: list[str], required: tuple[str, ...] = REQUIRED_REMOTE_FILES) -> list[str]:
    return [req for req in required if not any(n == req or n.endswith("/" + req) for n in listed)]


def fetch_remote_fingerprint(runner: Runner, ref: str, workdir: Path) -> str | None:
    """Télécharge manifest.json depuis Kaggle et retourne son empreinte (None si indisponible)."""
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    for stale in workdir.rglob("manifest.json"):
        stale.unlink()
    result = runner(["datasets", "download", ref, "-f", "data/manifest.json", "-p", str(workdir), "--unzip", "-o", "-q"])
    if result.returncode != 0:
        return None
    for found in workdir.rglob("manifest.json"):
        try:
            return json.loads(found.read_text(encoding="utf-8")).get("dataset_fingerprint")
        except (OSError, json.JSONDecodeError):
            return None
    return None


def wait_for_dataset(
    runner: Runner,
    ref: str,
    expected_fingerprint: str,
    workdir: Path,
    *,
    max_wait_s: float = 1200.0,
    initial_delay_s: float = 5.0,
    factor: float = 1.8,
    max_delay_s: float = 90.0,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> dict:
    """Attend que la DERNIÈRE version du dataset soit réellement lisible côté Kaggle."""
    started = clock()
    delay = initial_delay_s
    attempt = 0
    last_problem: Exception | None = None
    while True:
        attempt += 1
        state = "unknown"
        try:
            status = runner(["datasets", "status", ref])
            kind = classify_failure(status)
            state = status.stdout.strip().splitlines()[-1] if status.stdout.strip() else kind
            if kind == "auth":
                _raise_for(status, f"Statut de {ref}")
            if kind == "ok" and re.search(r"\b(error|failed)\b", status.stdout.lower()):
                raise DatasetProcessingError(f"Kaggle signale une erreur de traitement du dataset : {status.stdout.strip()[-200:]}")
            if kind in ("not_found", "network", "other"):
                last_problem = DatasetUnavailableError(f"Dataset {ref} introuvable ou illisible pour l'instant ({kind}).")
            else:
                listed = list_remote_files(runner, ref)
                missing = missing_remote_files(listed)
                if missing:
                    last_problem = DatasetMissingFilesError(f"Dataset {ref} : fichiers attendus absents = {missing}")
                else:
                    remote = fetch_remote_fingerprint(runner, ref, workdir)
                    if remote == expected_fingerprint:
                        waited = round(clock() - started, 1)
                        log_event("dataset_ready", ref=ref, attempts=attempt, waited_s=waited)
                        return {"ref": ref, "attempts": attempt, "waited_s": waited, "files": len(listed)}
                    if remote is None:
                        last_problem = DatasetUnavailableError(f"manifest.json de {ref} pas encore téléchargeable.")
                    else:
                        last_problem = DatasetStaleError(
                            f"Kaggle sert encore une autre version de {ref} "
                            f"(distante={remote[:12]}… attendue={expected_fingerprint[:12]}…)."
                        )
        except (KaggleAuthError, InvalidDatasetRefError, DatasetProcessingError):
            raise
        except KaggleError as exc:
            last_problem = exc
        log_event("dataset_wait", ref=ref, attempt=attempt, state=state, next_delay_s=round(delay, 1),
                  problem=str(last_problem)[:200] if last_problem else None)
        if clock() - started + delay > max_wait_s:
            log_event("dataset_wait_giveup", ref=ref, attempts=attempt, waited_s=round(clock() - started, 1))
            if isinstance(last_problem, DatasetUnavailableError):
                raise type(last_problem)(f"{last_problem} Abandon après {attempt} tentatives (~{int(clock() - started)} s).")
            raise DatasetUnavailableError(
                f"Dataset {ref} indisponible après {attempt} tentatives (~{int(clock() - started)} s) : {last_problem}"
            )
        sleep(delay)
        delay = min(delay * factor, max_delay_s)


def publish_dataset(
    runner: Runner,
    payload_dir: Path,
    username: str,
    workdir: Path,
    *,
    commit_label: str = "manual",
    **wait_kwargs,
) -> dict:
    """Crée ou versionne le dataset, sans doublon, puis attend sa disponibilité réelle."""
    payload_dir = Path(payload_dir)
    meta = check_payload_metadata(payload_dir, username)
    ref = meta["id"]
    fingerprint = payload_fingerprint(payload_dir)
    probe_auth(runner, sleep=wait_kwargs.get("sleep", time.sleep))
    exists = dataset_exists(runner, ref)
    action = "create"
    if exists:
        remote = fetch_remote_fingerprint(runner, ref, Path(workdir) / "pre-check")
        if remote == fingerprint:
            action = "reuse"
            log_event("dataset_already_current", ref=ref, fingerprint=fingerprint[:12])
        else:
            action = "version"
    if action == "create":
        result = runner(["datasets", "create", "-p", str(payload_dir), "-q", "-t", "-r", "zip"])
        if result.returncode != 0:
            _raise_for(result, f"Création de {ref}")
    elif action == "version":
        message = f"CodeMaster corpus {fingerprint[:12]} ({commit_label[:12]})"
        result = runner(["datasets", "version", "-p", str(payload_dir), "-m", message, "-q", "-t", "-r", "zip"])
        if result.returncode != 0:
            _raise_for(result, f"Nouvelle version de {ref}")
    log_event("dataset_published", ref=ref, action=action, fingerprint=fingerprint[:12])
    ready = wait_for_dataset(runner, ref, fingerprint, Path(workdir) / "wait", **wait_kwargs)
    return {"ref": ref, "action": action, "fingerprint": fingerprint, **ready}


# --------------------------------------------------------------------------
# Kernel
# --------------------------------------------------------------------------
def build_kernel_metadata(username: str, dataset_ref: str) -> dict:
    return {
        "id": f"{username}/{KERNEL_SLUG}",
        "title": "CodeMaster Private Training",
        "code_file": "train.py",
        "language": "python",
        "kernel_type": "script",
        "is_private": True,
        "enable_gpu": True,
        "enable_internet": True,
        "dataset_sources": [dataset_ref],
        "competition_sources": [],
        "kernel_sources": [],
        "model_sources": [],
    }


def check_kernel_metadata(meta: dict, username: str, dataset_ref: str) -> None:
    if meta.get("id") != f"{username}/{KERNEL_SLUG}":
        raise KernelError(f"Identifiant de kernel inattendu : {meta.get('id')!r}.")
    if slugify(meta.get("title", "")) != KERNEL_SLUG:
        raise KernelError("Le titre du kernel ne correspond pas à son identifiant.")
    if meta.get("dataset_sources") != [dataset_ref]:
        raise KernelError(f"Dataset non attaché au kernel : dataset_sources={meta.get('dataset_sources')!r}, attendu {[dataset_ref]!r}.")
    if not meta.get("enable_gpu"):
        raise KernelError("Le GPU n'est pas demandé dans les métadonnées du kernel.")


def render_kernel(template: Path, out_dir: Path, username: str, dataset_ref: str, fingerprint: str, max_seconds: int) -> Path:
    owner, slug = validate_dataset_ref(dataset_ref, username)
    text = Path(template).read_text(encoding="utf-8")
    if text.count(CONFIG_PLACEHOLDER) != 1:
        raise KernelError("Le modèle du kernel doit contenir exactement un marqueur de configuration.")
    config = {
        "owner": owner, "dataset_slug": slug, "dataset_fingerprint": fingerprint,
        "max_training_seconds": int(max_seconds),
    }
    rendered = text.replace(CONFIG_PLACEHOLDER, json.dumps(json.dumps(config)))
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "train.py").write_text(rendered, encoding="utf-8")
    meta = build_kernel_metadata(username, dataset_ref)
    check_kernel_metadata(meta, username, dataset_ref)
    (out_dir / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    log_event("kernel_rendered", kernel=meta["id"], dataset=dataset_ref, max_seconds=int(max_seconds))
    return out_dir


def push_kernel(runner: Runner, kernel_dir: Path, max_seconds: int) -> None:
    result = runner(["kernels", "push", "-p", str(kernel_dir), "--accelerator", "NvidiaTeslaT4",
                     "--timeout", str(int(max_seconds) + 900)])
    if result.returncode != 0:
        _raise_for(result, "Envoi du kernel")
    log_event("kernel_pushed")


def verify_kernel_attachment(runner: Runner, kernel_ref: str, dataset_ref: str, workdir: Path) -> None:
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    result = runner(["kernels", "pull", kernel_ref, "-p", str(workdir), "-m"])
    if result.returncode != 0:
        _raise_for(result, f"Relecture du kernel {kernel_ref}")
    meta_path = workdir / "kernel-metadata.json"
    if not meta_path.is_file():
        raise KernelError("kernel-metadata.json introuvable après `kernels pull -m` : attachement non vérifiable.")
    sources = json.loads(meta_path.read_text(encoding="utf-8")).get("dataset_sources") or []
    if dataset_ref not in sources:
        raise KernelError(f"Le dataset {dataset_ref} n'est PAS attaché au kernel {kernel_ref} (sources : {sources}).")
    log_event("kernel_dataset_attached", kernel=kernel_ref, dataset=dataset_ref)


_STATUS_RE = re.compile(r'status\s*[:=]?\s*"?(?:KernelWorkerStatus\.)?([A-Za-z_]+)"?', re.IGNORECASE)


def parse_kernel_status(text: str) -> str:
    match = _STATUS_RE.search(text)
    return match.group(1).lower() if match else "unknown"


def wait_for_kernel(
    runner: Runner, kernel_ref: str, *, max_wait_s: float, poll_s: float = 60.0, max_poll_failures: int = 10,
    sleep: Callable[[float], None] = time.sleep, clock: Callable[[], float] = time.monotonic,
) -> str:
    started = clock()
    failures = 0
    while True:
        result = runner(["kernels", "status", kernel_ref])
        if result.returncode != 0:
            failures += 1
            log_event("kernel_poll_failed", failures=failures, kind=classify_failure(result))
            if failures >= max_poll_failures:
                _raise_for(result, "Suivi du kernel")
        else:
            failures = 0
            status = parse_kernel_status(result.stdout)
            log_event("kernel_status", status=status, elapsed_s=int(clock() - started),
                      raw=result.stdout.strip()[-120:] if status == "unknown" else None)
            if status == "complete":
                return status
            if status in ("error", "cancelacknowledged", "cancel_acknowledged", "cancelrequested", "cancel_requested", "cancelled", "canceled"):
                raise KernelError(f"Le kernel Kaggle s'est terminé avec le statut {status!r}.")
        if clock() - started + poll_s > max_wait_s:
            raise KernelError(f"Délai dépassé ({int(max_wait_s)} s) : le kernel n'est pas terminé. Consulte Kaggle.")
        sleep(poll_s)


def fetch_output(runner: Runner, kernel_ref: str, dest: Path) -> bool:
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    result = runner(["kernels", "output", kernel_ref, "-p", str(dest), "--force"])
    if result.returncode != 0:
        log_event("kernel_output_unavailable", detail=result.text[-200:])
        return False
    return True


def summarize_outputs(dest: Path, tail_lines: int = 60) -> str:
    dest = Path(dest)
    lines = []
    status_path = dest / "codemaster-run-status.json"
    if status_path.is_file():
        lines.append("État du run : " + status_path.read_text(encoding="utf-8").strip())
    for log in sorted(dest.glob("*.log")):
        content = log.read_text(encoding="utf-8", errors="replace").splitlines()
        lines.append(f"--- fin de {log.name} ---")
        lines.extend(content[-tail_lines:])
    return "\n".join(lines)


def check_output(dest: Path, allow_partial: bool) -> dict:
    allowed = (STATE_COMPLETED, STATE_PARTIAL) if allow_partial else (STATE_COMPLETED,)
    return validate_artifacts(Path(dest), allowed_states=allowed)


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def _github_output(**values: str) -> None:
    target = os.environ.get("GITHUB_OUTPUT")
    if target:
        with open(target, "a", encoding="utf-8") as handle:
            for key, value in values.items():
                handle.write(f"{key}={value}\n")


def _summary(markdown: str) -> None:
    target = os.environ.get("GITHUB_STEP_SUMMARY")
    if target:
        with open(target, "a", encoding="utf-8") as handle:
            handle.write(markdown + "\n")


def _username() -> str:
    username = os.environ.get("KAGGLE_USERNAME", "").strip()
    if not username:
        raise KaggleAuthError("KAGGLE_USERNAME est vide : ajoute ce secret dans GitHub Settings > Secrets and variables > Actions.")
    return username


def main(argv: list[str] | None = None, runner: Runner = default_runner) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("publish-dataset")
    p.add_argument("--payload", type=Path, required=True)
    p.add_argument("--workdir", type=Path, required=True)
    p.add_argument("--max-wait-minutes", type=float, default=20)
    p = sub.add_parser("render-kernel")
    p.add_argument("--template", type=Path, default=Path("training/kaggle_kernel/train.py"))
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--fingerprint", required=True)
    p.add_argument("--max-seconds", type=int, required=True)
    p = sub.add_parser("push-kernel")
    p.add_argument("--dir", type=Path, required=True)
    p.add_argument("--max-seconds", type=int, required=True)
    p = sub.add_parser("verify-kernel")
    p.add_argument("--workdir", type=Path, required=True)
    p = sub.add_parser("wait-kernel")
    p.add_argument("--max-minutes", type=float, required=True)
    p.add_argument("--dest", type=Path, required=True)
    p = sub.add_parser("check-output")
    p.add_argument("--dest", type=Path, required=True)
    p.add_argument("--allow-partial", default="true")
    args = parser.parse_args(argv)

    try:
        username = _username()
        dataset_ref = f"{username}/{DATASET_SLUG}"
        kernel_ref = f"{username}/{KERNEL_SLUG}"
        if args.command == "publish-dataset":
            info = publish_dataset(
                runner, args.payload, username, args.workdir,
                commit_label=os.environ.get("GITHUB_SHA", "manual"), max_wait_s=args.max_wait_minutes * 60,
            )
            _github_output(dataset_fingerprint=info["fingerprint"], dataset_action=info["action"])
            _summary(f"**Dataset Kaggle** : `{info['action']}` — empreinte `{info['fingerprint'][:12]}…`, "
                     f"disponible après {info['attempts']} vérification(s).")
        elif args.command == "render-kernel":
            render_kernel(args.template, args.out, username, dataset_ref, args.fingerprint, args.max_seconds)
        elif args.command == "push-kernel":
            push_kernel(runner, args.dir, args.max_seconds)
        elif args.command == "verify-kernel":
            verify_kernel_attachment(runner, kernel_ref, dataset_ref, args.workdir)
        elif args.command == "wait-kernel":
            try:
                wait_for_kernel(runner, kernel_ref, max_wait_s=args.max_minutes * 60)
            finally:
                fetched = fetch_output(runner, kernel_ref, args.dest)
                if fetched:
                    print(summarize_outputs(args.dest))
        elif args.command == "check-output":
            info = check_output(args.dest, args.allow_partial.lower() == "true")
            state = info["state"]
            _github_output(training_state=state, publishable="true")
            label = "ENTRAÎNEMENT TERMINÉ" if state == STATE_COMPLETED else "ENTRAÎNEMENT PARTIEL (limite de temps atteinte)"
            _summary(f"**{label}** — {info['shards']} fichier(s) de poids fusionnés, artefact validé.")
    except (PipelineError, ArtifactValidationError) as exc:
        log_event("pipeline_failed", command=args.command, error=type(exc).__name__, detail=str(exc))
        print(f"::error::{type(exc).__name__}: {exc}")
        _summary(f"**ÉCHEC ({args.command})** — `{type(exc).__name__}` : {exc}")
        _github_output(publishable="false")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
