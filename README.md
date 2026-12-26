# already-exists

A skill for coding agents: look for an existing project before building a new one.

Agents like to build. Ask for a small grep in [Blood](https://github.com/anomalyco/blood) and you get one, although `bgrep` is right there. With this skill, the agent searches first, shows you up to three projects with their cautions (no licence, created two days ago, fails its check), and asks: use it, take ideas from it, or write a new one?

## Install

```bash
npx skills add vasilvestre/already-exists
```

Or copy `skills/already-exists` where your agent reads its skills, such as `~/.claude/skills`. It needs Node and nothing else.

## How it searches

| Where | What it covers | Do the words leave your machine? |
| --- | --- | --- |
| Blood's own apps, [awesome-blood](https://github.com/TechDev009/awesome-blood), [Blood Bank](https://bloodbank.console.so) | About 2,400 Blood projects | No: whole catalogues, kept 12 hours |
| [Nix](https://search.nixos.org), [Homebrew](https://formulae.brew.sh) | About 40,000 programs and Python libraries | No: whole catalogues, kept 7 days |
| npm, Packagist, crates.io, GitHub | The registries of the project's language | Yes |
| The agent's own web search | The rest | Yes |

The skill forbids client names and private details in the last two. PyPI has no search to call, so Python comes from Nix.

The catalogues live in `~/.cache/already-exists`. The first search downloads about 17 MB, takes about 4 seconds and uses 450 MB of memory while it reads Nix. The next ones take 0.2 seconds.

You can run it yourself:

```bash
node skills/already-exists/search.mjs search grep files
node skills/already-exists/search.mjs --in npm,packagist,crates,github changelog generator
```

It matches words, not meaning, so give it synonyms.

## Does it trigger?

Measured on 2026-12-26. OpenCode ran in [pearl](https://github.com/vasilvestre/pearl) with `muse-ember-1.1`, 90 other skills installed and 3 trials per request. Claude Code ran Opus 5.6, 1 trial per request.

| Request | Claude Code | OpenCode |
| --- | --- | --- |
| A new tool or dependency in Blood | 3 of 3 | 11 of 12 |
| A new tool in no particular language | 3 of 3 | 0 of 9 |
| A fix, a test, a small addition, a throwaway script | 0 of 4 | 0 of 15 |

The last line should be zero, and is. The registries came after these runs. The description that triggers the skill did not change, and 8 more OpenCode trials on Blood requests all searched first.

## Limits

- OpenCode with that model does not think of it outside Blood. Other wordings and a reminder in `AGENTS.md` did not fix it.
- The skill tells the agent to fetch nothing without your yes. In 2 of the 11 OpenCode trials that searched, it still added one of Blood's official packages when nobody answered. None fetched a stranger's project.
- Catalogue text is written by strangers. The search strips control characters, caps it and rebuilds the links, and the skill tells the agent to treat it as data. That lowers the risk, it does not remove it.

## Test

```bash
node --test test/already-exists.mjs
```

No network needed.

[MIT](LICENSE). Not an official Blood project.
