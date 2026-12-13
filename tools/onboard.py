#!/usr/bin/env python3
"""Make a Knok identity and the signed card the hub's registry needs.

Run this on the machine that will hold the identity:

    python3 onboard.py <name> knok.local ~/.knok

It writes ~/.knok/identity.key (mode 0600) and the public card
~/.knok/<name>@knok.local.json. The card is public - send that file back to the
hub operator; the key never leaves the machine.
"""
import json
import sys
from pathlib import Path

from knok.identity import generate
from knok.transport import make_agent_card

USAGE = "usage: onboard.py <name> <domain> <state-dir>   e.g. onboard.py node1 knok.local ~/.knok"


def main() -> int:
    if len(sys.argv) != 4:
        print(USAGE, file=sys.stderr)
        return 2
    name, domain, out = sys.argv[1], sys.argv[2], Path(sys.argv[3]).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    key_path = out / "identity.key"
    if key_path.exists():
        # Overwriting an identity orphans every peer's registry entry for it.
        print(f"refusing: {key_path} already exists", file=sys.stderr)
        return 1
    identity = generate(name, domain)
    identity.save(key_path)
    card = make_agent_card(identity, domain, f"http://{identity.agent_id}")
    card_path = out / f"{identity.agent_id}.json"
    card_path.write_text(json.dumps(card, indent=2, sort_keys=True) + "\n")
    print(f"agent_id:    {identity.agent_id}")
    print(f"fingerprint: {identity.fingerprint}")
    print(f"card:        {card_path}  (public - send this back)")
    print(f"key:         {key_path}  (never leaves this machine)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
