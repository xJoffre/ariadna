#!/usr/bin/env bash
set -euo pipefail

if ! command -v docker >/dev/null; then
	curl -fsSL https://get.docker.com | sudo sh
	sudo usermod -aG docker "$USER"
fi

for port in 80 443; do
	sudo iptables -C INPUT -p tcp --dport "$port" -j ACCEPT 2>/dev/null ||
		sudo iptables -I INPUT 5 -p tcp --dport "$port" -j ACCEPT
done
sudo netfilter-persistent save
