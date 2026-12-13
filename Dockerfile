FROM ubuntu:24.04
RUN apt-get update && apt-get install -y --no-install-recommends \
        python3 gcc g++ libc6-dev openjdk-21-jdk-headless \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /work