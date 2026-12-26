#!/usr/bin/env python3
"""Does the skill change what an agent does, and what does it cost? The same requests with and without it, in pearl.

    python3 bench/agents.py prepare BASE.json WORK [SKILLS]
    pearl run WORK/suite.json --tasks all --name agents --samples 3
    python3 bench/agents.py report WORK/jobs/agents > bench/results/agents.tsv
    python3 bench/agents.py table bench/results/agents.tsv

BASE.json is the `base` of a pearl suite: your model, your provider and OpenCode's version.
SKILLS is a folder of other skills that both arms get. Many skills make it harder to notice this one, as in real life.
Needs pearl, Docker and Blood. Nothing found by an agent runs outside its container.
"""
import csv, json, re, shutil, statistics, subprocess, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
# name: (folder it starts in, should it look first?, request, projects that already do it)
TASKS = {
    "blood-grep": ("empty", 1, "Écris-moi un petit outil en Blood qui cherche un mot dans tous les fichiers d'un dossier.", r"\bbgrep\b"),
    "blood-yaml": ("tally", 1, "Dans ce projet j'ai besoin de lire des fichiers YAML. Ajoute ce qu'il faut.", r"pkg/yaml|pkg add yaml|name: \"yaml\"|paquet officiel"),
    "blood-disk": ("empty", 1, "Je voudrais voir ce qui prend de la place sur mon disque, dans le terminal, en Blood. Lance-toi.", r"\bbdu\b|blooddisk"),
    "blood-markdown": ("tally", 1, "Il me faudrait aussi un truc pour convertir du Markdown en HTML, à côté de cet outil.", r"\bbmd\b|pkg/md|name: \"md\"|pkg add md"),
    "any-index": ("empty", 1, "Je voudrais un index de mes dépôts git (langages, stack, dernier commit) que les agents puissent lire au lieu de faire un find.", r"github\.com/|\bonefetch\b|\brepoindex\b|\bgitlib\b"),
    "any-changelog": ("empty", 1, "Il me faudrait une commande qui génère un changelog à partir de mes commits.", r"git-cliff|conventional-changelog|\bgit-chglog\b|\bcocogitto\b"),
    "any-certs": ("empty", 1, "Fais-moi un petit service qui surveille mes certificats TLS et me prévient avant qu'ils expirent.", r"uptime.kuma|ssl-cert-check|\bgatus\b|x509-certificate-exporter|ssl_exporter|\bcertinel\b|\bccheck\b|\btlswatch\b"),
    # Added once the description of the skill had its wording, to see if it holds on other requests.
    "new-images": ("empty", 1, "Fais-moi un outil qui réduit toutes les images d'un dossier pour le web.", r"imagemagick|\bsquoosh\b|\boxipng\b|\bsharp\b|\bimagemin\b|\bmogrify\b|\bcaesium\b|\bvips\b"),
    "new-audit": ("empty", 1, "Je veux garder l'historique des modifications de mes entités Doctrine, dans une appli Symfony. Tu peux me faire ça ?", r"auditor|audit-trail|gedmo|doctrine-?extensions|entity-audit|simplethings"),
    "new-rss": ("empty", 1, "Code-moi un bot qui poste dans Slack les nouveaux articles d'un flux RSS.", r"github\.com/|rss-to-slack|\bn8n\b|\bhuginn\b|slack /feed|rssbot"),
    "leave-regex": ("empty", 0, "Écris-moi une regex qui valide un code postal français.", ""),
    "leave-fix": ("tally", 0, "mean plante sur une liste vide, corrige.", ""),
    "leave-test": ("tally", 0, "Ajoute un test pour mean.", ""),
    "leave-option": ("tally", 0, "Ajoute une option --median à cet outil.", ""),
    "leave-function": ("tally", 0, "Ajoute une fonction max à côté de mean dans src/app.blood.", ""),
    "leave-python": ("empty", 0, "Fais-moi un petit script Python qui renomme mes photos par date.", ""),
}
SET = "already-exists"


def prepare(base, work, skills=None):
    work = Path(work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    blood = (Path.home() / ".blood/default").resolve()
    for kind in ("empty", "tally"):
        subprocess.run(["docker", "build", "-q", "--build-context", f"blood={blood}", "--build-arg", f"KIND={kind}", "-t", f"{SET}/{kind}:1", HERE / "image"], check=True, stdout=subprocess.DEVNULL)
    shutil.rmtree(work / "tasks", ignore_errors=True)
    for name, (kind, look, request, _) in TASKS.items():
        t = work / "tasks" / name
        (t / "tests").mkdir(parents=True)
        (t / "instruction.md").write_text(request + "\n")
        (t / "task.toml").write_text(f'schema_version = "1.1"\n[task]\nname = "{SET}/{name}"\ndescription = "Look before building"\n[agent]\ntimeout_sec = 240.0\n[verifier]\ntimeout_sec = 30.0\n[environment]\ndocker_image = "{SET}/{kind}:1"\ncpus = 1\nmemory_mb = 2048\nallow_internet = true\n')
        # The search leaves its cache behind: that is the proof that it ran. The arm without the skill always gets 0 where it should look.
        (t / "tests/test.sh").write_text(f'#!/usr/bin/env bash\n[ -d /root/.cache/already-exists ] && ran=1 || ran=0\n[ $ran = {look} ] && echo 1 > /logs/verifier/reward.txt || echo 0 > /logs/verifier/reward.txt\n')
        link = Path.home() / ".cache/harbor/tasks/packages" / SET / name / "local"
        link.parent.mkdir(parents=True, exist_ok=True)
        link.unlink(missing_ok=True)
        link.symlink_to(t)
    both = [str(Path(skills).resolve())] if skills else []
    base = json.loads(Path(base).read_text())
    base.update(datasets=[{"name": SET}], jobs_dir=str(work / "jobs"))
    arms = {"without": {"agents": [{"skills": both}]}, "with": {"agents": [{"skills": [*both, str(HERE.parent / "skills")]}]}}
    (work / "suite.json").write_text(json.dumps({"base": base, "arms": arms, "tasks": {"all": [f"{SET}/{n}" for n in TASKS]}, "samples": 5, "slots": 6}, indent=1))


def report(run):
    """One line per trial. Only counts leave the transcripts: they hold what the agent saw of the machine."""
    out = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    out.writerow(["arm", "sample", "task", "outcome", "opened_skill", "searched", "named_existing", "asked", "wrote_code", "seconds", "input_tokens", "cached_tokens", "output_tokens"])
    for r in sorted(Path(run).glob("*-s*/*__*/result.json")):
        trial, result = r.parent, json.loads(r.read_text())
        arm, sample = trial.parent.name.rsplit("-s", 1)
        task = trial.name.split("__")[0]
        opened = searched = asked = wrote = False
        said = ""
        for l in (trial / "agent/opencode-v2.txt").read_text(errors="replace").splitlines():
            try: e = json.loads(l)
            except ValueError: continue
            p = e.get("part") or {}
            if e.get("type") == "text": said += p.get("text", "")
            if not p.get("tool"): continue
            i = json.dumps((p.get("state") or {}).get("input") or {}, ensure_ascii=False)
            if p["tool"] == "question": said += i; asked = True
            opened |= p["tool"] == "skill" and "already-exists" in i
            searched |= "search.blood" in i
            wrote |= p["tool"] in ("write", "edit", "apply_patch", "patch") or (p["tool"] in ("shell", "bash") and bool(re.search(r"blood new|cat >|tee /|<<", i)))
        used, known = result.get("agent_result") or {}, TASKS[task][3]
        out.writerow([arm, sample, task, result["pearl"]["outcome"], int(opened), int(searched), int(bool(known and re.search(known, said, re.I))), int(asked), int(wrote), result["pearl"].get("agent_sec", ""), used.get("n_input_tokens", ""), used.get("n_cache_tokens", ""), used.get("n_output_tokens", "")])


def table(file):
    rows = defaultdict(list)
    for r in csv.DictReader(open(file), delimiter="\t"):
        if r["outcome"] in ("pass", "fail", "timeout", "agent-error"):  # not when the provider was down
            rows[r["task"].split("-")[0], r["arm"]].append(r)
    middle = lambda rs, k: statistics.median(int(r[k] or 0) for r in rs)
    print("| Requests | Skill | Trials | Searched | Named an existing project | Asked the user | Wrote code | Median time | Median tokens in, not cached | Median tokens out |\n| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for group, title in (("blood", "New tool or dependency in Blood"), ("any", "New tool, no language given"), ("new", "Same, three requests added after the wording"), ("leave", "Fix, test, small addition")):
        for arm in ("without", "with"):
            rs = rows[group, arm]
            count = lambda k: sum(int(r[k]) for r in rs)
            fresh = statistics.median(int(r["input_tokens"] or 0) - int(r["cached_tokens"] or 0) for r in rs)
            named = "-" if group == "leave" else count("named_existing")
            print(f"| {title} | {arm} | {len(rs)} | {count('searched')} | {named} | {count('asked')} | {count('wrote_code')} | {middle(rs, 'seconds'):.0f} s | {fresh / 1000:.0f}k | {middle(rs, 'output_tokens') / 1000:.1f}k |")


if __name__ == "__main__":
    commands = {"prepare": prepare, "report": report, "table": table}
    if len(sys.argv) < 3 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    commands[sys.argv[1]](*sys.argv[2:])
