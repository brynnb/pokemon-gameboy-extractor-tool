FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    ffmpeg \
    gbsplay \
    git \
    python3 \
    python3-pip \
    python3-venv \
    sqlite3 \
    xz-utils \
    && rm -rf /var/lib/apt/lists/*

# Install pinned RGBDS v1.0.3 (matching CI)
ARG RGBDS_VERSION=1.0.3
ARG RGBDS_SHA256=280a52061a0c516999bee75ac357628d6d50784309e0486cef25f7460e6f330b
RUN curl -fsSL "https://github.com/gbdev/rgbds/releases/download/v${RGBDS_VERSION}/rgbds-linux-x86_64.tar.xz" -o /tmp/rgbds.tar.xz \
    && echo "${RGBDS_SHA256}  /tmp/rgbds.tar.xz" | sha256sum --check \
    && tar -xJf /tmp/rgbds.tar.xz -C /usr/local/bin \
    && rm -f /tmp/rgbds.tar.xz

# Install Node.js 24 LTS for the offline viewer & npm workflows
RUN curl -fsSL https://deb.nodesource.com/setup_24.x | bash - \
    && apt-get install -y --no-install-recommends nodejs \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

COPY requirements.txt /tmp/requirements.txt
RUN python3 -m pip install --break-system-packages --no-cache-dir -r /tmp/requirements.txt \
    && rm -f /tmp/requirements.txt

CMD ["/bin/bash"]
