# already-exists

A skill for coding agents: look for an existing project before building a new one.

Agents like to build. Ask for a small grep in [Blood](https://github.com/anomalyco/blood) and you get one, although `bgrep` is right there. With this skill, the agent searches first, shows you up to three projects with their cautions (no licence, created two days ago, fails its check), and asks: use it, take ideas from it, or write a new one?

## Install

```bash
npx skills add vasilvestre/already-exists
```

Or copy `skills/already-exists` where your agent reads its skills, such as `~/.claude/skills`. It needs [Blood](https://github.com/anomalyco/blood) 0.0.30 and `curl`. There is nothing to build: `blood run` compiles the search the first time, in about a second, and keeps it.

## How it searches

| Where | What it covers | Do the words leave your machine? |
| --- | --- | --- |
| Blood's own apps, [awesome-blood](https://github.com/TechDev009/awesome-blood), [Blood Bank](https://bloodbank.console.so) | About 2,400 Blood projects | No: whole catalogues, kept 12 hours |
| [Homebrew](https://formulae.brew.sh) | About 8,600 programs in any language | No: whole catalogue, kept 7 days |
| 26 registries, below | The one to three that fit the request and the project | Yes |
| The agent's own web search | The rest | Yes |

The skill forbids client names and private details in the last two.

The first search also names the registries your project uses, from its files: `composer.json` means Packagist, `Chart.yaml` means Helm. The agent starts from there and from what you asked.

- **Languages:** npm, JSR, Packagist, crates.io, Go, RubyGems, Hex, NuGet, Maven Central, pub.dev
- **Platforms:** WordPress plugins, Docker Hub, Helm charts, Terraform modules, VS Code extensions (Open VSX), Arch AUR
- **Through [Repology](https://repology.org), by name only:** Nix, Hackage, CPAN, CRAN, LuaRocks, opam, MELPA, and the part of PyPI it knows. PyPI itself has no search to call.
- **Code:** GitHub, GitLab

The catalogues live in `~/.cache/already-exists` (1.5 MB). See [how fast it is](#how-fast-is-it).

You can run it yourself:

```bash
blood run skills/already-exists/search.blood -- search grep files
blood run skills/already-exists/search.blood -- --in packagist,github symfony pdf export
```

To add a registry, add a line to the table at the top of [search.blood](skills/already-exists/search.blood): its address, and where the name, the description and the rest are in its answer.

It matches words, not meaning, so give it synonyms.

## How fast is it?

The search was first written for Node. Both versions, searching the same four catalogues, on 2026-12-26 (Linux x64, 16 threads, Node 26.13.1, Blood 0.0.22):

| Median | Node | Blood |
| --- | --- | --- |
| First search, with the downloads (5 runs) | 1.0 s | 0.8 s |
| Next searches (30 runs) | 0.10 s | 0.10 s |
| Peak memory, first search | 278 MB | 142 MB |
| Peak memory, next searches | 99 MB | 16 MB |
| Compiling, once (3 runs) | - | 0.9 s |

So Blood is not faster here, it is lighter. With `blood run --release`, the next searches take 0.03 s.

The Node version also downloaded the whole Nix catalogue: 3.8 s and 575 MB for the first search, 0.23 s and 191 MB for the next ones. Nix is now asked through Repology, by name only.

A laptop that slows itself down changes everything: a run started just after heavy work was up to 5 times slower, for both versions, and was thrown away. The memory did not change. To measure again: `python3 bench/speed.py`. The numbers are in [speed.json](bench/results/speed.json).

## Does it trigger?

### The agent alone, against the agent and this skill

No other skill, no plugin, no settings: nothing else can explain the difference. Measured on 2026-12-26.

| Agent | Skill | Requests that call for a search: looked before writing | Small requests: looked for nothing |
| --- | --- | --- | --- |
| OpenCode 2.6.3, `muse-ember-1.1` | without | 1 of 22 | - |
| OpenCode 2.6.3, `muse-ember-1.1` | with | 20 of 22 | 1 of 22 |
| Claude Code 2.1.358, Opus 5.6 | without | 0 of 8 | - |
| Claude Code 2.1.358, Opus 5.6 | ponytail (lite) instead | 0 of 8 | - |
| Claude Code 2.1.358, Opus 5.6 | with `b8d1438` | 8 of 8 | - |

- OpenCode: 11 requests of each kind, 2 trials each. The 2 misses are the same request, sorting a table in a page, which the agent takes for a small addition.
- Claude Code: 1 trial per request, on 8 of the 11 requests. The skill's current text was only checked on 12 requests: opened in 5 of 5 that call for it, in 0 of 7 small ones.
- [ponytail](https://github.com/DietrichGebert/ponytail) asks for the simplest solution. We wondered whether it did the work: alone, it does not make Claude look outside.
- The text `b8d1438`, one paragraph shorter, looked for nothing in 3 of 11 small requests. With 90 other skills around, that never showed.

### With 90 other skills installed

Measured on 2026-12-26 with version `1df744f` of the skill. OpenCode ran in [pearl](https://github.com/vasilvestre/pearl) with `muse-ember-1.1` and 90 other skills installed: 16 requests, 3 trials each, with and without this skill.

| Requests | Skill | Trials | Searched | Named an existing project | Asked the user | Wrote code | Median time | Median tokens in, not cached | Median tokens out |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| New tool or dependency in Blood | without | 12 | 0 | 4 | 0 | 11 | 240 s | 168k | 11.3k |
| New tool or dependency in Blood | with | 12 | 11 | 11 | 11 | 5 | 119 s | 44k | 4.8k |
| New tool, no language given | without | 9 | 0 | 0 | 0 | 8 | 76 s | 29k | 7.3k |
| New tool, no language given | with | 9 | 5 | 5 | 5 | 6 | 92 s | 36k | 5.7k |
| Same, three requests added after the wording | without | 9 | 0 | 2 | 0 | 9 | 77 s | 29k | 7.4k |
| Same, three requests added after the wording | with | 9 | 8 | 6 | 8 | 5 | 77 s | 27k | 4.2k |
| Fix, test, small addition | without | 18 | 0 | - | 0 | 16 | 114 s | 50k | 6.5k |
| Fix, test, small addition | with | 18 | 0 | - | 1 | 15 | 103 s | 46k | 5.8k |

- The last two lines should have zero searches, and do.
- "Without" can still name Blood's own packages, which OpenCode finds by itself.
- Nobody can answer a question in these trials. After its search the agent always asked, but in 10 trials of 24 it then wrote code anyway, although the skill says to stop.
- Trials that ran out of time (4 minutes) count, 9 without the skill and 1 with it.

Claude Code with Opus 5.6, 1 trial per request: it searched first in 5 of 5 requests for something new, and in 0 of 5 small ones.

Every trial is in [history.tsv](bench/results/history.tsv).

### Inside a project that already exists

Real requests often come up there ("add a retry", "check the links of my docs"), and the first description skipped them. Measured on 2026-12-26 with the new wording, same model and same 90 other skills, 1 or 2 trials per request, stopped after 100 seconds. "Looked" means: searched the registries or the web before writing any code.

| Requests | Trials | Looked first |
| --- | --- | --- |
| A common part in an existing project, or "could I get…" | 10 | 7 |
| Three requests added after the wording | 6 | 6 |
| The ten requests for something new of the table above | 20 | 20 |
| English (3 requests), Spanish (1) and German (1) | 10 | 9 |
| Rename and fix, in English | 4 | 0, as wanted |
| Fix, rename, business rule, small option | 11 | 0, as wanted |

- In the last line the skill was still opened in 7 trials of 11, and in 5 of 11 with the previous version: that day the model opened up to 20 skills in one trial, whatever the request.
- All the other requests are in French.
- Sorting a table never triggers it (0 of 2): the agent takes it for a small addition.
- The previous version looked first in 2 of 6 trials on the three added requests.

Claude Code 2.1.358 with Opus 5.6, 1 trial per request, in its author's own setup: version `b8d1438` was opened in 17 of 17 requests that call for it, and in 0 of 11 small ones. It searched outside in 13 of the 17. In two others the framework already did the job, in one a tool already installed did, and in the last one it answered without searching. Five trials ran to the end: four stopped to ask the user, and the fifth turned on the retry option of Symfony, as it should. That setup also has a note that says to check what exists before building, which helps. These trials are not in history.tsv.

### Over time

Models get better. One day they may look before they build without being told, and this skill will only cost tokens. The bench stays here to see that day come: run it again when a new model is out, add its lines to [history.tsv](bench/results/history.tsv), and compare the agent alone ("-") with the agent and the skill.

| Date | Model | OpenCode | Other skills | Skill | Limit | Requests | Looked first, when it should | Asked the user | Looked first, when it should not | Median tokens in, not cached |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-26 | muse-ember-1.1 | 2.6.3 | 0 | - | 100 s | 11 | 1 of 22 | 2 of 22 | - | 59k |
| 2026-12-26 | muse-ember-1.1 | 2.6.3 | 0 | 15f63a6 | 100 s | 22 | 20 of 22 | 17 of 22 | 1 of 22 | 14k |
| 2026-12-26 | muse-ember-1.1 | 2.6.3 | 0 | b8d1438 | 100 s | 22 | 19 of 22 | 16 of 22 | 3 of 11 | 52k |
| 2026-12-26 | muse-ember-1.1 | 2.6.3 | 90 | - | 240 s | 16 | 2 of 30 | 0 of 30 | 0 of 18 | 50k |
| 2026-12-26 | muse-ember-1.1 | 2.6.3 | 90 | 1df744f | 100 s | 14 | 2 of 6 | 2 of 6 | 1 of 11 | 68k |
| 2026-12-26 | muse-ember-1.1 | 2.6.3 | 90 | 1df744f | 240 s | 16 | 24 of 30 | 24 of 30 | 0 of 18 | 39k |
| 2026-12-26 | muse-ember-1.1 | 2.6.3 | 90 | b6fa5f3 | 100 s | 5 | 7 of 10 | 5 of 10 | - | 233k |
| 2026-12-26 | muse-ember-1.1 | 2.6.3 | 90 | b8d1438 | 100 s | 31 | 35 of 36 | 32 of 36 | 0 of 15 | 44k |

Compare two lines only when they ran the same requests with the same time limit and the same number of other skills: here `b6fa5f3` got the hardest ones only. "Skill" is the version of its text, as `git hash-object` names it. `b6fa5f3` was a draft, one example away from `b8d1438`.

The summary is also on the [benchmark page](https://vasilvestre.dev/not-oh-my-opencode/bench/plugins.html) of not-oh-my-opencode. How to run it is at the top of [agents.py](bench/agents.py). It is not part of the tests: it needs a model and spends its quota.

## Limits

- OpenCode with that model still misses some requests, such as sorting a table in a page.
- The skill tells the agent to fetch nothing without your yes. When nobody answered, OpenCode still added one of Blood's official packages in 3 trials, and installed Pillow, once with ImageMagick, to write its own image tool. We saw it fetch no other project.
- Catalogue text is written by strangers. The search strips control characters, caps it and rebuilds the links, and the skill tells the agent to treat it as data. That lowers the risk, it does not remove it.

## Test

```bash
blood test
```

No network needed.

[MIT](LICENSE). Not an official Blood project.
