# Live deployment

The hub and the four local bridges run as containers from `knok:0.4.2`. State is **not** copied
into a volume — each container mounts the directory that was already in use, so the upgrade is a
process replacement, not a migration:

- hub: `/srv/knok-live/hub` (SQLite store, key) and `/srv/knok-live/registry` (read-only)
- carl: `/home/carl/.knok`
- sunny: `/home/openclaw/.knok`
- kiko: `/home/openclaw/.knok-kiko`
- bobby: `/home/openclaw/.knok-bobby`

The adapters (`knok-adapter-openclaw`, `knok-adapter-kiko`, `knok-adapter-bobby`) stay as systemd
units. They read the inbox files those directories contain and never speak the hub protocol, so an
adapter restart is not part of a knok upgrade.

## Upgrade

```bash
docker build -f deploy/Dockerfile -t knok:0.4.2 .          # or let compose build
docker compose -f deploy/live/docker-compose.yml up -d
```

Bridges first, hub last is the safe order: a 0.4 bridge speaks to a 0.3 hub (it sends an extra
`undelivered` key on ack, which the older hub ignores), while a 0.4 hub queues `delivered` frames
an older bridge would leave at the hub rather than ack. Nothing is lost either way; the order
avoids noise.

## Rollback

There is **one** knok installation on this host: the wheel built from the repo tag at
`/opt/knok/lib`, which is what the systemd units (recv + adapters) import. The containers run the
same commit inside the image. Rollback therefore means rebuilding from an earlier tag, not keeping
a second tree on disk — a stale copy is how the CLI ended up three weeks behind the hub in the first
place.

```bash
git checkout v0.4.1
sudo /usr/bin/python3 -m pip install --no-deps --target /opt/knok/lib --upgrade \
  "$(python3 -m pip wheel --no-deps -w /tmp/k /home/carl/agent-bridge >/dev/null && echo /tmp/k/knok-*.whl)"
sudo systemctl restart knok-adapter-kiko knok-adapter-bobby knok-adapter-openclaw knok-recv-carl.timer
docker compose -f deploy/live/docker-compose.yml up -d --build
```

Note that the 0.4 hub writes `mail_seen` rows into the same SQLite file; a 0.3 hub ignores the
table, which is why the file is compatible in both directions.

## Checking it

```bash
docker compose -f deploy/live/docker-compose.yml ps
docker compose -f deploy/live/docker-compose.yml logs --tail=50 hub
docker compose -f deploy/live/docker-compose.yml logs --tail=20 bridge-carl
```

A healthy poll is silent; a bridge logs only when it fetches something. A hub that has lost its
lock file or cannot bind prints on startup and exits, and the restart policy will show it as
restarting rather than up.
