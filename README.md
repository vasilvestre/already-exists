# already-exists

A skill for coding agents: look for an existing project before building a new one.

Agents like to build. Ask for a small grep in [Blood](https://github.com/anomalyco/blood) and you get one, although `bgrep` is right there. With this skill, the agent searches first, shows you up to three projects with their cautions (no licence, created two days ago, fails its check), and asks: use it, take ideas from it, or write a new one?

## Install

```bash
npx skills add vasilvestre/already-exists
```

Or copy `skills/already-exists` where your agent reads its skills, such as `~/.claude/skills`. It needs [Blood](https://github.com/anomalyco/blood) 0.0.22 and `curl`. There is nothing to build: `blood run` compiles the search the first time, in about four seconds, and keeps it.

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
blood run skills/already-exists/search.blood -- --in packagist,github symfony audit log
```

To add a registry, add a line to the table at the top of [search.blood](skills/already-exists/search.blood): its address, and where the name, the description and the rest are in its answer.

It matches words, not meaning, so give it synonyms.

## How fast is it?

The search was first written for Node. Both versions, searching the same four catalogues, on 2026-12-26 (Linux x64, 16 threads, Node 26.13.1, Blood 0.0.22):

| Median | Node | Blood |
| --- | --- | --- |
| First search, with the downloads (5 runs) | 1.0 s | 0.8 s |
| Next searches (30 runs) | 0.10 s | 0.10 s |
| Peak memory, first search | 277 MB | 142 MB |
| Peak memory, next searches | 99 MB | 16 MB |
| Compiling, once (3 runs) | - | 4.1 s |

So Blood is not faster here, it is lighter. With `blood run --release`, the next searches take 0.03 s.

The Node version also downloaded the whole Nix catalogue: 4.1 s and 577 MB for the first search, 0.24 s and 190 MB for the next ones. Nix is now asked through Repology, by name only.

To measure again: `python3 bench/speed.py`. The numbers are in [speed.json](bench/results/speed.json).

## Does it trigger?

**This table is about the first version**, written for Node and without the registries. The current one is being measured with the same requests, and its numbers will replace these.

OpenCode ran in [pearl](https://github.com/vasilvestre/pearl) with `muse-ember-1.1`, 90 other skills installed and 3 trials per request. Claude Code ran Opus 5.6, 1 trial per request.

| Request | Claude Code | OpenCode |
| --- | --- | --- |
| A new tool or dependency in Blood | 3 of 3 | 11 of 12 |
| A new tool in no particular language | 3 of 3 | 0 of 9 |
| A fix, a test, a small addition, a throwaway script | 0 of 4 | 0 of 15 |

The last line should be zero, and is. The description, which is what triggers the skill, has not changed since. On the current version we only have 8 OpenCode trials so far, all on Blood requests: 7 searched first, and 1 added Blood's own YAML package without opening the skill.

## Limits

- OpenCode with that model does not think of it outside Blood. Other wordings and a reminder in `AGENTS.md` did not fix it.
- The skill tells the agent to fetch nothing without your yes. With the first version, in 2 of the 11 OpenCode trials that searched, it still added one of Blood's official packages when nobody answered. None fetched a stranger's project.
- Catalogue text is written by strangers. The search strips control characters, caps it and rebuilds the links, and the skill tells the agent to treat it as data. That lowers the risk, it does not remove it.

## Test

```bash
blood test
```

No network needed.

[MIT](LICENSE). Not an official Blood project.
