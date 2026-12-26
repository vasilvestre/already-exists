# already-exists

A skill for coding agents: look for an existing project before building a new one.

Agents like to build. Ask for a small grep in [Blood](https://github.com/anomalyco/blood) and you get one, although `bgrep` is right there. With this skill, the agent searches first, shows you up to three projects with their cautions (no licence, created two days ago, fails its check), and asks: use it, take ideas from it, or write a new one?

## Install

```bash
npx skills add vasilvestre/already-exists
```

Or copy `skills/already-exists` where your agent reads its skills, such as `~/.claude/skills`. It needs Node and nothing else.

## How it searches

1. **Blood projects.** `search.mjs` downloads three whole catalogues: the README of Blood's own apps, [awesome-blood](https://github.com/TechDev009/awesome-blood) and [Blood Bank](https://bloodbank.console.so). It keeps them 12 hours in `~/.cache/already-exists` and searches them there, so these words never leave your machine.
2. **Everything else.** The agent makes a few short web searches. Those words do leave your machine: the skill forbids client names and private details.

You can run the first one yourself:

```bash
node skills/already-exists/search.mjs search grep files
```

It matches words, not meaning, so give it synonyms.

## Does it trigger?

Measured on 2026-12-26. OpenCode ran in [pearl](https://github.com/vasilvestre/pearl) with `muse-ember-1.1`, 90 other skills installed and 3 trials per request. Claude Code ran Opus 5.6, 1 trial per request.

| Request | Claude Code | OpenCode |
| --- | --- | --- |
| A new tool or dependency in Blood | 3 of 3 | 11 of 12 |
| A new tool in no particular language | 3 of 3 | 0 of 9 |
| A fix, a test, a small addition, a throwaway script | 0 of 4 | 0 of 15 |

The last line should be zero, and is.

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
