#!/usr/bin/env bash
# Run on the production server after pulling and applying migrations.
set -euo pipefail
repo_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ $EUID -ne 0 ]]; then
    echo 'Run this installer as root.' >&2
    exit 1
fi
if [[ ! -x "$repo_dir/venv/bin/python" ]]; then
    echo "Missing $repo_dir/venv/bin/python" >&2
    exit 1
fi
service_user="$(systemctl show autoterra.service --property=User --value)"
service_group="$(systemctl show autoterra.service --property=Group --value)"
# Match the existing backend account; an empty systemd User means root.
service_user="${service_user:-root}"
for value in "$repo_dir" "$service_user" "$service_group"; do
    if [[ "$value" == *$'\n'* || "$value" == *'%'* || "$value" == *'"'* || "$value" == *' '* || "$value" == *$'\t'* ]]; then
        echo 'Unsupported installation path or service account.' >&2
        exit 1
    fi
done
unit_file=/etc/systemd/system/autoterra-registration-emails.service
if [[ -f "$unit_file" ]]; then
    cp -p -- "$unit_file" "$unit_file.backup-$(date +%Y%m%d-%H%M%S)"
fi
cat > "$unit_file" <<EOF
[Unit]
Description=AutoTerra registration notification retry
Wants=network-online.target
After=network-online.target

[Service]
Type=oneshot
User=$service_user
Group=$service_group
WorkingDirectory=$repo_dir
ExecStart=$repo_dir/venv/bin/python manage.py retry_registration_emails
TimeoutStartSec=5min
EOF
# Django loads the same .env as the main backend; no shell/systemd reinterpretation.
install -m 644 "$repo_dir/deploy/autoterra-registration-emails.timer" /etc/systemd/system/autoterra-registration-emails.timer
systemctl daemon-reload
systemctl enable --now autoterra-registration-emails.timer
systemctl start autoterra-registration-emails.service
systemctl is-active autoterra-registration-emails.timer
