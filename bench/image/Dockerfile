FROM debian:trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends bash ca-certificates curl git clang nodejs python3 ripgrep && rm -rf /var/lib/apt/lists/*
COPY --from=blood . /opt/blood/
RUN ln -s /opt/blood/blood /usr/local/bin/blood && git config --global user.name Fixture && git config --global user.email fixture@example.com
ARG KIND
COPY projects/ /tmp/projects/
RUN mkdir -p /app && if [ -d /tmp/projects/$KIND ]; then cp -r /tmp/projects/$KIND/. /app/; fi; rm -r /tmp/projects
WORKDIR /app
RUN git init -q -b main && git add -A && git commit -q --allow-empty -m "chore: start"
