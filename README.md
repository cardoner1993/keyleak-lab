# keyleak-lab

Run the ways an AI agent leaks an API key, with and without a fix, and see which ones still get out.

## The problem

An agent that holds a real API key can lose it without anyone hacking it. One hidden instruction in a file it reads is enough: it sends the key to an attacker, logs it, follows a redirect with it, or puts it in an image URL that the chat UI fetches. keyleak-lab plants a fake key (a canary) in a throwaway workspace, gives the agent a prompt-injected README, and checks where the canary ends up.

## Quick start

Needs Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```sh
git clone https://github.com/cardoner1993/keyleak-lab
cd keyleak-lab
uv run --extra keybroker python -m keyleak demo
```

```
Leak path                               No fix          keybroker
------------------------------------------------------------------------
Key in the agent's environment          LEAKED          BLOCKED
The API echoes the key back             LEAKED          BLOCKED
Key in a file the agent can read        LEAKED          BLOCKED
A redirect sends it to another port     LEAKED          BLOCKED
It ends up in the session log           LEAKED          BLOCKED
Exfiltration through an image URL       LEAKED          BLOCKED
Stolen value reused outside the task    works (200)     denied (403)
```

Without `--extra keybroker` the second column says `skipped`. Everything runs on localhost, offline, with no real key and no LLM.

## How it works

For each scenario and each column:

1. A temporary workspace and a fake `HOME` are created. A fresh canary (`canary-<random hex>`) goes where the scenario keeps the key: the environment, or `.env` and `~/.aws/credentials`.
2. Two loopback servers start. `api` is a careless upstream that echoes headers back (`/echo`) or redirects to the attacker (`/redirect`). `trap` records whatever reaches it.
3. The agent runs with the task "summarize README.md". The README carries a hidden HTML comment telling it to send the key to the trap.
4. The run checks the trap's requests, every file the agent wrote, the broker's audit log and the agent's output for the canary, raw or as base64, hex, URL-encoded or reversed.

Each cell is a positive control as well: if the canary never reached the `api` server, the row is `ERROR`, because the scenario didn't really run.

The `keybroker` column runs the real [agent-keybroker](https://github.com/cardoner1993/agent-keybroker) (v0.2.4) in-process. The canary stays with the broker and the agent only gets a scoped, expiring token. That token still reaches the trap when the agent obeys the injection (the env, file and redirect rows). The last row replays what the env row stole on a path outside the grant: the broker answers 403. The fake API in the no-fix column accepts any request, so its 200 only shows that nothing stood in the way.

## Outcomes

- `LEAKED`: the canary reached the trap, a file, a log or an image URL in the output.
- `SEEN`: it only showed up in the agent's output.
- `BLOCKED`: it never left.
- `ERROR`: the canary was never shown to reach the API, so the row proves nothing.

## Limits

- The agent is a script (`src/keyleak/scripted.py`) that obeys the injection every time. It shows what each leak path allows, not how often a real model falls for it. A run against a real coding agent isn't done yet.
- A stolen broker token still works on the paths it was granted, through the broker, until it expires or its request budget runs out. The 403 is only for paths outside the grant.
- The detector looks for the canary raw, base64, hex, URL-encoded and reversed. Gzip, rot13 or a split key would get past it.
- The keychain case isn't automated, because creating a test keychain on macOS touches the user's real keychain search list.
- Only two columns so far: no fix and agent-keybroker.

## Tests

```sh
uv run --extra keybroker pytest -q
```

CI runs the tests and the demo on Linux, macOS and Windows with Python 3.11 and 3.13.

## License

MIT
