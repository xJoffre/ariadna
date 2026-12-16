#!/usr/bin/env bash
set -euo pipefail

host="ubuntu@${1:?uso: deploy/publish.sh <ip del servidor>}"
ssh_options=(-i ~/.ssh/ariadna_oracle -o StrictHostKeyChecking=accept-new)

git archive --format=tar HEAD | ssh "${ssh_options[@]}" "$host" 'mkdir -p ariadna && tar -x -C ariadna'
ssh "${ssh_options[@]}" "$host" \
	'cd ariadna && docker compose -f compose.yaml -f deploy/compose.prod.yaml up -d --build --remove-orphans'
