"""Whether a beta's Mac builds came in time: how release.yml lets a beta have Macs, and never wait long for them.

    python scripts/wait_for_macs.py RUN      (gh, with the run's own token, reads its jobs)

GitHub is now and then out of Macs, for hours, and one missing Mac kept betas from everyone (issue #750). So a beta
builds them beside the rest, and once Windows and Linux are built this waits for them: to the end, for builds a machine
has begun; a little longer, for ones still waiting for a machine. It says have=true when both are built, for their
signing, and have=false when they aren't: the beta goes out for Windows and Linux, and a Mac isn't offered it. Both or
neither, so a beta says plainly whether it's for Macs.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

MACS = ("macos-apple-silicon", "macos-intel")   # as release.yml's builds name them
FOR_A_MACHINE = 20 * 60   # seconds that a build is still waited for, once the others are done, when no machine has come
FOR_A_BUILD = 75 * 60     # and when one has
EVERY = 30                # seconds between two looks


def look(jobs: dict[str, str], files: set[str], waited: float) -> bool | None:
    """True when both Macs' files are there to sign, False when they won't be in time, None to look again. jobs: how each of
    the run's jobs is doing, by its name; files: what the run has kept (its artifacts); waited: seconds, so far."""
    if all(f"built-{mac}" in files for mac in MACS):   # (what a build keeps last: its files, whole)
        return True
    doing = [next((how for name, how in jobs.items() if name.startswith("build (") and mac in name), "queued") for mac in MACS]
    if any(how == "completed" and f"built-{mac}" not in files for mac, how in zip(MACS, doing)):
        return False   # (it failed, or GitHub gave up finding it a machine)
    begun = all(how in ("in_progress", "completed") for how in doing)
    return None if waited < (FOR_A_BUILD if begun else FOR_A_MACHINE) else False


def listed(run: str, what: str) -> list[dict] | None:
    """The run's jobs, or the artifacts it has kept, as GitHub has them now. None when it doesn't answer: it's asked again."""
    try:
        said = subprocess.run(["gh", "api", f"repos/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{run}/{what}?per_page=100"],
                              capture_output=True, text=True, timeout=60)
        return json.loads(said.stdout)[what]
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as e:
        print(f"GitHub didn't list the {what} ({type(e).__name__}).", flush=True)
        return None


def main(argv: list[str]) -> int:
    """Wait, and say it to the workflow."""
    if len(argv) != 1 or not argv[0].isdigit():
        print(__doc__, file=sys.stderr)
        return 2
    began, jobs = time.monotonic(), {}
    while True:
        doing, kept, waited = listed(argv[0], "jobs"), listed(argv[0], "artifacts"), time.monotonic() - began
        if doing is None or kept is None:   # (no answer says nothing of the Macs: only the time counts)
            have = False if waited >= FOR_A_BUILD else None
        else:
            jobs = {j["name"]: j["status"] for j in doing}
            have = look(jobs, {a["name"] for a in kept}, waited)
        if have is not None:
            break
        print("Waiting for", ", ".join(f"{name}: {how}" for name, how in jobs.items() if any(m in name for m in MACS)) or "the Macs", flush=True)
        time.sleep(EVERY)
    print("::notice::Both Macs are built: this beta has them." if have else
          "::warning::The Macs weren't built in time, so this beta is for Windows and Linux only.")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
        out.write(f"have={'true' if have else 'false'}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
