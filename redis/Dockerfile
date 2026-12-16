FROM valkey/valkey:9.2.2-trixie@sha256:1789cb9924bde095461d6d1f4543deefa5929aaff7808a86f4b8f0f275a60b91
WORKDIR /app
COPY ./config/valkey-conf.sh /app/valkey-conf.sh
CMD ["/bin/bash", "-c", "/bin/bash /app/valkey-conf.sh && exec valkey-server /tmp/valkey.conf"]
