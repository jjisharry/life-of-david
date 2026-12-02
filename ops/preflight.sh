#!/bin/sh
# Read-only inventory. Run over an authenticated SSH session on the intended VPS.
set -eu
printf '\n--- identity and OS ---\n'
id; printf 'Host: '; hostname
sed -n '/^PRETTY_NAME=/p' /etc/os-release
printf '\n--- filesystem ---\n'; df -h /
printf '\n--- listening web ports ---\n'; ss -ltn '( sport = :80 or sport = :443 )'
printf '\n--- active web/container services ---\n'
systemctl --type=service --state=running --no-pager --no-legend | grep -Ei 'nginx|apache|httpd|caddy|traefik|docker|podman|haproxy|certbot' || true
printf '\n--- installed web commands ---\n'
for cmd in nginx caddy apache2ctl certbot docker podman; do command -v "$cmd" || true; done
printf '\n--- existing site paths (names only) ---\n'
for p in /etc/nginx/sites-enabled /etc/apache2/sites-enabled /etc/caddy /srv/life-of-david; do
 if [ -d "$p" ]; then printf '%s\n' "$p"; ls -1A "$p"; fi
done
printf '\n--- matching hostname references (file paths only) ---\n'
grep -rlF 'bible.jjisharry.dev' /etc/nginx /etc/apache2 /etc/caddy 2>/dev/null || true
