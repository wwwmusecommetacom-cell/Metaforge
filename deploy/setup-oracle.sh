#!/usr/bin/env bash
# MetaForge on an Oracle Cloud Always Free ARM VM (Ubuntu 24.04 aarch64).
# Run ON the VM as a sudo-capable user, after cloning/copying this repo
# to /opt/metaforge. Idempotent. Installs nothing beyond python3 (stdlib
# only) and a systemd unit. See DEPLOYMENT.md for the full walkthrough.
set -euo pipefail
sudo apt-get update -y
sudo apt-get install -y python3 git
id metaforge >/dev/null 2>&1 || sudo useradd -m metaforge
sudo mkdir -p /opt/metaforge/state
sudo chown -R metaforge:metaforge /opt/metaforge
sudo cp /opt/metaforge/deploy/metaforge.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now metaforge
sleep 2
curl -s http://localhost:7860/health && echo
echo "MetaForge is alive. Status: curl http://localhost:7860/status"
echo "Logs: journalctl -u metaforge -f"
# Oracle VMs also need the port opened in TWO places for outside access:
#  1) OCI console: VCN security list ingress rule TCP 7860 (or use 80/443
#     behind a reverse proxy -- recommended before any public exposure).
#  2) VM firewall: sudo iptables -I INPUT -p tcp --dport 7860 -j ACCEPT
#     (then persist per your image's tooling).
