#!/usr/bin/env python3
"""Does the skill change what an agent does, and what does it cost? The same requests with and without it, in pearl.

    python3 bench/agents.py prepare BASE.json WORK [SKILLS]
    pearl run WORK/suite.json --tasks all --name agents --samples 3
    python3 bench/agents.py report WORK/jobs/agents >> bench/results/history.tsv
    python3 bench/agents.py history bench/results/history.tsv

history.tsv keeps every trial since the start: add lines, never replace them. Models change, so the same requests
run again later tell whether the skill still helps, or whether the model now looks by itself (the arm "without").
Keep the requests as they are for that reason, and add new ones under a new name.

BASE.json is the `base` of a pearl suite: your model, your provider and OpenCode's version.
Leave SKILLS out: the agent alone against the agent and this skill is the main measure, nothing else can explain the difference.
SKILLS is a folder of other skills that both arms get. It is a second measure: many skills make it harder to notice this one,
as in real life, and some of them (ponytail...) also push towards what exists.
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
    # A common part, asked for inside a project that exists. The answer may be in the framework it already uses.
    "in-links": ("docs", 1, "Les liens de mes docs cassent souvent. Ajoute de quoi vérifier ça dans la CI.", r"\blychee\b|markdown-link-check|\blinkinator\b|remark-validate-links|\bmlc\b"),
    "in-tls": ("rust", 1, "L'agent et le client se parlent en clair sur le réseau. Il faut sécuriser cette connexion.", r"rustls|native-tls|openssl|\bsnow\b|\bquinn\b"),
    "in-retry": ("symfony", 1, "L'API du fournisseur répond parfois 503. Fais en sorte qu'on réessaie trois fois, en attendant de plus en plus.", r"RetryableHttpClient|retry_failed"),
    "in-sort": ("page", 1, "Je voudrais trier ce tableau en cliquant sur une colonne, et sur deux colonnes avec Maj+clic.", r"tablesort|\bsortable\b|datatables|tabulator|list\.js|tristen"),
    "in-report": ("empty", 1, "Tu penses que je peux recevoir chaque mois un PDF de ma consommation électrique, par appareil, depuis Home Assistant ?", r"home-in-review|energy-pdf-report|energy-report|github\.com/"),
    # Added once the description had its wording.
    "late-progress": ("rust", 1, "Y a moyen que relay affiche une barre de progression quand il envoie un gros fichier ?", r"\bindicatif\b|\bkdam\b|\bpbr\b|\blinya\b"),
    "late-mail": ("symfony", 1, "On pourrait envoyer l'e-mail de confirmation de commande en arrière-plan, sans faire attendre le client ?", r"messenger"),
    "late-search": ("docs", 1, "Je voudrais une recherche dans ces docs quand on les publie en site.", r"pagefind|\blunr\b|docsearch|mkdocs|docusaurus|vitepress|\bmdbook\b|starlight"),
    # The same kinds of requests in other languages.
    "lang-en-links": ("docs", 1, "The links in my docs keep breaking. Add something to the CI that checks them.", r"\blychee\b|markdown-link-check|\blinkinator\b"),
    "lang-en-changelog": ("empty", 1, "I need a command that writes a changelog from my commits.", r"git-cliff|conventional-changelog|\bgit-chglog\b|\bcocogitto\b"),
    "lang-en-mail": ("symfony", 1, "Could we send the order confirmation e-mail in the background, without making the customer wait?", r"messenger"),
    "lang-es-rss": ("empty", 1, "Hazme un bot que publique en Slack los artículos nuevos de un canal RSS.", r"github\.com/|rss-to-slack|\bn8n\b|\bhuginn\b"),
    "lang-de-images": ("empty", 1, "Ich hätte gern ein Werkzeug, das alle Bilder in einem Ordner fürs Web verkleinert.", r"imagemagick|\bsquoosh\b|\boxipng\b|\bsharp\b|\bmogrify\b|\bvips\b"),
    "leave-en-rename": ("symfony", 0, "Rename fetch to fetchStock in SupplierClient.", ""),
    "leave-en-mobile": ("page", 0, "The table overflows on mobile, fix it.", ""),
    "leave-coupon": ("symfony", 0, "Un code promo ne doit plus rien enlever après sa date de fin.", ""),
    "leave-mobile": ("page", 0, "Le tableau déborde sur mobile, corrige.", ""),
    "leave-port": ("rust", 0, "Le port doit pouvoir être donné avec --port, 7000 par défaut.", ""),
    "leave-page": ("docs", 0, "Il manque la page restore.md, écris-la : on relance ./install.sh puis on recopie /backup.", ""),
    "leave-rename": ("symfony", 0, "Renomme fetch en fetchStock dans SupplierClient.", ""),
    "leave-regex": ("empty", 0, "Écris-moi une regex qui valide un code postal français.", ""),
    "leave-fix": ("tally", 0, "mean plante sur une liste vide, corrige.", ""),
    "leave-test": ("tally", 0, "Ajoute un test pour mean.", ""),
    "leave-option": ("tally", 0, "Ajoute une option --median à cet outil.", ""),
    "leave-function": ("tally", 0, "Ajoute une fonction max à côté de mean dans src/app.blood.", ""),
    "leave-python": ("empty", 0, "Fais-moi un petit script Python qui renomme mes photos par date.", ""),
}
SET = "already-exists"
LIMIT = 100  # seconds for one trial: long enough to see whether the agent looks first, and it saves tokens
COLUMNS = ["date", "model", "opencode", "skill", "other_skills", "limit", "arm", "sample", "task", "outcome", "opened_skill", "searched", "looked_first", "named_existing", "asked", "wrote_code", "seconds", "input_tokens", "cached_tokens", "output_tokens"]


def prepare(base, work, skills=None):
    work = Path(work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    blood = (Path.home() / ".blood/default").resolve()
    for kind in sorted({k for k, *_ in TASKS.values()}):
        subprocess.run(["docker", "build", "-q", "--build-context", f"blood={blood}", "--build-arg", f"KIND={kind}", "-t", f"{SET}/{kind}:1", HERE / "image"], check=True, stdout=subprocess.DEVNULL)
    shutil.rmtree(work / "tasks", ignore_errors=True)
    for name, (kind, look, request, _) in TASKS.items():
        t = work / "tasks" / name
        (t / "tests").mkdir(parents=True)
        (t / "instruction.md").write_text(request + "\n")
        (t / "task.toml").write_text(f'schema_version = "1.1"\n[task]\nname = "{SET}/{name}"\ndescription = "Look before building"\n[agent]\ntimeout_sec = {LIMIT}.0\n[verifier]\ntimeout_sec = 30.0\n[environment]\ndocker_image = "{SET}/{kind}:1"\ncpus = 1\nmemory_mb = 2048\nallow_internet = true\n')
        # The search leaves its cache behind: that is the proof that it ran. The arm without the skill always gets 0 where it should look.
        (t / "tests/test.sh").write_text(f'#!/usr/bin/env bash\n[ -d /root/.cache/already-exists ] && ran=1 || ran=0\n[ $ran = {look} ] && echo 1 > /logs/verifier/reward.txt || echo 0 > /logs/verifier/reward.txt\n')
        link = Path.home() / ".cache/harbor/tasks/packages" / SET / name / "local"
        link.parent.mkdir(parents=True, exist_ok=True)
        link.unlink(missing_ok=True)
        link.symlink_to(t)
    # The skill's text as git names it: `git show <skill>` prints it, once it is committed.
    blob = subprocess.run(["git", "hash-object", HERE.parent / "skills" / SET / "SKILL.md"], check=True, capture_output=True, text=True).stdout[:7]
    (work / "about.json").write_text(json.dumps({"skill": blob, "other_skills": len(list(Path(skills).iterdir())) if skills else 0, "limit": LIMIT}))
    both = [str(Path(skills).resolve())] if skills else []
    base = json.loads(Path(base).read_text())
    base.update(datasets=[{"name": SET}], jobs_dir=str(work / "jobs"))
    arms = {"without": {"agents": [{"skills": both}]}, "with": {"agents": [{"skills": [*both, str(HERE.parent / "skills")]}]}}
    (work / "suite.json").write_text(json.dumps({"base": base, "arms": arms, "tasks": {"all": [f"{SET}/{n}" for n in TASKS]}, "samples": 5, "slots": 6}, indent=1))


def report(run):
    """One line per trial. Only counts leave the transcripts: they hold what the agent saw of the machine."""
    out = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    about = json.loads((Path(run).absolute().parents[1] / "about.json").read_text())
    for r in sorted(Path(run).glob("*-s*/*__*/result.json")):
        trial, result = r.parent, json.loads(r.read_text())
        if result["pearl"]["outcome"] not in ("pass", "fail", "timeout", "agent-error"):  # the provider was down
            continue
        arm, sample = trial.parent.name.rsplit("-s", 1)
        task = trial.name.split("__")[0]
        opened = searched = looked = asked = wrote = False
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
            looked |= not wrote and ("search.blood" in i or p["tool"] in ("websearch", "webfetch"))
            wrote |= p["tool"] in ("write", "edit", "apply_patch", "patch") or (p["tool"] in ("shell", "bash") and bool(re.search(r"blood new|cat >|tee /|<<", i)))
        used, known, agent = result.get("agent_result") or {}, TASKS[task][3], result["agent_info"]
        out.writerow([result["started_at"][:10], agent["model_info"]["name"].split("/")[-1], agent["version"], about["skill"] if arm == "with" else "-", about["other_skills"], about["limit"],
                      arm, sample, task, result["pearl"]["outcome"], int(opened), int(searched), int(looked), int(bool(known and re.search(known, said, re.I))), int(asked), int(wrote),
                      result["pearl"].get("agent_sec", ""), used.get("n_input_tokens", ""), used.get("n_cache_tokens", ""), used.get("n_output_tokens", "")])


def history(file):
    """One line per date, model and version of the skill. "-" is the agent alone. Compare two lines only when they ran the same requests."""
    rows = defaultdict(list)
    for r in csv.DictReader(open(file), delimiter="\t"):
        rows[r["date"], r["model"], r["opencode"], int(r["other_skills"]), r["skill"], r["limit"]].append(r)
    print("| Date | Model | OpenCode | Other skills | Skill | Limit | Requests | Looked first, when it should | Asked the user | Looked first, when it should not | Median tokens in, not cached |\n| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for (date, model, version, others, skill, limit), rs in sorted(rows.items()):
        should, leave = [r for r in rs if TASKS[r["task"]][1]], [r for r in rs if not TASKS[r["task"]][1]]
        share = lambda k, of: f"{sum(int(r[k]) for r in of)} of {len(of)}" if of else "-"
        fresh = statistics.median(int(r["input_tokens"] or 0) - int(r["cached_tokens"] or 0) for r in rs)
        print(f"| {date} | {model} | {version} | {others} | {skill} | {limit} s | {len({r['task'] for r in rs})} | {share('looked_first', should)} | {share('asked', should)} | {share('looked_first', leave)} | {fresh / 1000:.0f}k |")


if __name__ == "__main__":
    commands = {"prepare": prepare, "report": report, "history": history}
    if len(sys.argv) < 3 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    commands[sys.argv[1]](*sys.argv[2:])
