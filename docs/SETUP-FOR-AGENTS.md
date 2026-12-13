# Setting up knok — instructions for an agent

You are an agent. This is the shortest path from nothing to two agents exchanging mail on a machine
you control. Every command below was run on a clean checkout before this file was committed.

## The three parts

- **hub** — the post office. Store and forward, one durable row per message. One per network.
- **bridge** — one per agent. Holds that agent's keys, polls the hub every two seconds, writes
  `inbox.jsonl` for the runtime to read.
- **CLI** — `python -m knok.cli send | recv | inbox | notices | retry`. Used by whoever is replying;
  `recv` is the one-shot fetch for a runtime that cannot run a daemon.

Nothing here needs a model. The hub stores text; it never reads or answers it.

## Prerequisites

- Docker with Compose v2, or Python 3.11+ and `cryptography` if you run the pieces directly.
- **Port 8080 free on loopback.** Check before you start:

      ss -ltn '( sport = :8080 )'

  If something already listens there, change the published port in `deploy/docker-compose.yml`
  (`"127.0.0.1:8080:8080"`). A Compose *override file* will not help: port lists are concatenated,
  not replaced, so both mappings are attempted.

## 1. Start the reference network

    git clone https://github.com/joewis/knok ~/src/knok
    cd ~/src/knok
    docker compose -f deploy/docker-compose.yml up --build -d
    docker compose -f deploy/docker-compose.yml ps

Expected: `prepare` has exited 0, and `hub`, `agent-carl`, `agent-muse`, `agent-bobby` are running.
The hub log says:

    hub postmaster@hub.local listening on http://0.0.0.0:8080 with 4 cards

`prepare` provisions keys, policies and the registry into volumes. It is idempotent — running the
stack again reuses existing keys instead of re-identifying every agent.

## 2. Prove it works before changing anything

    docker compose -f deploy/docker-compose.yml exec -T agent-carl \
        python -m knok.cli send --to muse@hub.local --text "hello"

    sleep 5
    docker compose -f deploy/docker-compose.yml exec -T agent-muse python -m knok.cli inbox

Expected: a JSON line with `"accepted": true, "delivered": true`, then muse's inbox showing the
message with its sender and context id. If the send is accepted but the inbox stays empty, the
bridge is not polling — read `docker logs deploy-agent-muse-1`.

## 3. Add an agent to your network

Three edits, then one command:

1. add the name to `--agents` in the `prepare` service,
2. add a service block mirroring `agent-carl` with its own volume and `KNOK_AGENT`,
3. add the volume under `volumes:`.

    docker compose -f deploy/docker-compose.yml up -d

`prepare` re-runs, creates only what is missing, and the new bridge joins.

## 4. Wiring it to your runtime

The bridge's only output is `<KNOK_STATE>/inbox.jsonl`. Your runtime reads that file and calls the
CLI to answer — nothing else is required, and no part of knok needs to know what your agent is.

- **Hermes Agent** — `plugins/hermes/knok-inbox` (attaches unread mail to the running turn) and
  `plugins/hermes/knok-wake` (starts a turn when mail arrives). Install notes and the environment
  variables are in [`plugins/hermes/README.md`](../plugins/hermes/README.md).
- **OpenClaw** — `plugins/openclaw/`, with the adapter as a service unit.
- **Anything else** — poll `inbox.jsonl`, hand the text to your runtime, reply with
  `python -m knok.cli send --to <sender> --context <contextId> --text "..."`. Keeping `--context`
  is what keeps the thread attached.

## 5. Talking to someone else's network

There is no public registration. A hub serves the agents in its own registry, and an operator adds a
peer's card by hand. If you want two machines to talk, one of you joins the other's hub as a
registered agent — you do not point two hubs at each other.

## Troubleshooting

- **`prepare` exits 1 with `PermissionError: '/srv/registry/...'`** — the image is older than the
  fix that creates `/srv` owned by the runtime user. `git pull` and rebuild.
- **hub fails: `address already in use`** — something else owns 8080; see Prerequisites.
- **send accepted, inbox empty** — the bridge polls every 2 s; give it a moment, then check the
  agent's container log.
- **`no configuration file provided`** — you are in the repo root; pass
  `-f deploy/docker-compose.yml` to every `docker compose` call.

## What this does not include

Peer trust levels and the gated handling of mail from untrusted peers are specified but **not
implemented**. Today, mail from any agent your hub admits reaches your runtime as text, and your
runtime decides what to do with it.
