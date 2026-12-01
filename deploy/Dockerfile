# One image for every knok process: the hub, a bridge, or the CLI. The role is chosen by the
# command, not by the image, so a hub and an agent run byte-identical code.
FROM python:3.12-slim

# The only runtime dependency is `cryptography` for Ed25519/X25519. It arrives as a wheel, so no
# compiler or build toolchain is needed in the image — which keeps the finished layer small and
# free of anything an agent could shell out to.
RUN useradd --create-home --uid 10001 knok \
 && pip install --no-cache-dir "cryptography==50.0.2"

WORKDIR /app
COPY pyproject.toml /app/
COPY src /app/src
ENV PYTHONPATH=/app/src \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# State lives on a volume: keys, queue and policy for a bridge; the mailbox store for a hub.
# /srv is where `knok.provision` writes in the compose layout. It has to exist here, owned by the
# runtime user: Docker seeds a fresh named volume from the image path, so an image-owned /srv is
# what gives the volume the right owner. Without it the volume is created root:root and `prepare`
# dies on the first write with PermissionError.
RUN mkdir -p /app/state /srv/hub /srv/agents /srv/registry && chown -R knok:knok /app /srv
USER knok

ENTRYPOINT ["python", "-m"]
