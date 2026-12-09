FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends mstflint pciutils ethtool coreutils && rm -rf /var/lib/apt/lists/*
COPY diagnose.sh /usr/local/bin/diagnose.sh
ENTRYPOINT ["/bin/sh", "/usr/local/bin/diagnose.sh"]
