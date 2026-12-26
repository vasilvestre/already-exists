FROM debian:trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends bash ca-certificates curl git clang nodejs python3 ripgrep && rm -rf /var/lib/apt/lists/*
COPY --from=blood . /opt/blood/
RUN ln -s /opt/blood/blood /usr/local/bin/blood && git config --global user.name Fixture && git config --global user.email fixture@example.com
ARG KIND
COPY project/ /tmp/project/
RUN mkdir -p /app && if [ "$KIND" = tally ]; then cp -r /tmp/project/. /app/; fi; rm -r /tmp/project
WORKDIR /app
RUN git init -q -b main && git add -A && git commit -q --allow-empty -m "chore: start"
