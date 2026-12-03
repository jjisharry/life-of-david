# The Life of David

A static, no-account, mobile-first Bible study. The 40 sessions and seven acts follow the supplied plan without rearranging its readings. It includes each of the 73 traditionally Davidic Psalms exactly once, plus the original supplemental Psalms 2 and 89. Readings display licensed NLT text on demand, with Bible Gateway links as fallback.

## Edit and preview

- `supplied-plan.md`: the original plan, including placement notes and themes.
- `src/commentary.txt`: one UTF-8 line per session, `number|historical context|theology|reflection`.
- `src/template.html`: reading-plan page; src/guide.html and src/menu.html define the Study Guide and shared left menu. `public/style.css` and `public/study.js`: layout and interaction.
- Run `python3 src/build.py` (standard library only). The build checks all session IDs, act count, and the Psalm set and rejects duplicate entries.
- Run `python3 tests/verify.py` and `node --check public/study.js`. Preview with `python3 -m http.server 8000 --directory public` and open `http://localhost:8000`. Use this rather than relying on browser-specific storage behavior for `file:` URLs.
- Preserve existing session IDs. Progress and theme use local storage on the site origin; there is no account, database, analytics, or cross-device sync. Clearing site data will erase progress.

## Initial deployment: OVH VPS and Cloudflare

The instructions below are a runbook, not a record of changes already made. Do not host the site on your home Server. Use an existing authenticated OVH console or SSH from a trusted device such as your Mac. Keep any passwords, private SSH keys, and API tokens out of chat. For a new SSH trust decision, compare the host fingerprint with an independently verified value from your existing records or OVH console before accepting. Do not disable host-key verification.

1. **Inspect first.** Run `sh ops/preflight.sh` on the VPS and confirm it is the intended host. Before changes, identify the service actually bound to 80/443 (including container mappings or an externally managed proxy), active virtual hosts, any existing `bible.jjisharry.dev` route, and how certificates are currently issued. Check the current Cloudflare record for `bible`; do not overwrite a pre-existing record or take over an existing site. Record baseline HTTP status for known existing sites. Do not paste raw config dumps containing credentials or secrets.
2. **Isolate the site files.** Transfer only `public/` to a staging directory owned by the authenticated deployment account, for example with `scp -r public VERIFIED_USER@VERIFIED_OVH_HOST:~/life-of-david-upload/`. Check the staged files. With administrator access if needed, copy them to a new versioned `/srv/life-of-david/releases/<release-id>` directory. The web service needs read/traverse access, not write access. Set `/srv/life-of-david/current` to point to this release. Never deploy the source, test files, or credentials under the web root.
3. **Reuse the existing web entry point.** Add only a dedicated host route for `bible.jjisharry.dev` pointing at `/srv/life-of-david/current`. Do not edit a shared default host or start another process on occupied ports. If no web server is installed, choose a distro-supported static server only after confirming ports and firewall policy. Do not change existing services, shared TLS settings, or firewall rules without reviewing the impact. If the active entry point is Caddy, a site block with `root * /srv/life-of-david/current` and `file_server` can use Caddy's normal automatic HTTPS. Run the existing deployment's config validation before any graceful reload. For Nginx/Apache, follow the current certificate workflow; a webroot cert-only ACME issuance avoids Certbot rewriting unrelated virtual hosts. Use one host-specific HTTP challenge route and redirect ordinary HTTP requests to HTTPS after issuing the certificate.
4. **Set DNS only for this hostname.** In Cloudflare, add an A record for `bible` pointing to the verified OVH IPv4 if the name is unused. DNS-only with a publicly trusted certificate is sufficient. Don't add AAAA unless IPv6 has been verified, and don't change apex or zone-wide SSL settings. If deliberately enabling Cloudflare proxy later, verify the origin certificate and Full (strict) without impacting other names; do not use Flexible SSL.
5. **Verify end to end.** From outside the VPS, resolve the hostname, request HTTP and HTTPS, check the HTTPS certificate with normal trust validation and hostname checking, and open the site on iPhone/iPad. Confirm the plan loads without authentication, a checkbox and theme survive reload, and existing site health matches baseline. Test a few representative Scripture links (including Session 17). Don't declare it live based on an origin-only test or a Cloudflare success screen. Record the release ID, DNS mode, cert-management mechanism and renewal check.

## Updates and rollback

Build and verify locally, transfer a **new** release, then switch only this site's `current` symlink atomically: stage a new symlink beside it and use `mv -Tf` on GNU/Linux, verifying both paths first. A content-only update should not require a proxy reload. Recheck HTTPS and a completed session on the same browser. To roll back, repoint `current` to the previous tested release. If the first rollout needs to be removed, remove only this hostname's new route and DNS record, validate and gracefully reload, then recheck existing hosts. Keep the previous release while the new one is being verified.

## Inline NLT reader

The reading plan builds an allowlist at `src/readings.json`. Readings load only
when opened; each has a Bible Gateway fallback. The browser reports passage views
with the official API.Bible FUMS script. No account is required and progress stays
in the browser.

Run `python3 -B tests/nlt.py` and `node tests/reader.cjs` along with the existing build and interaction tests.
Deploy the static `public/` assets as a separate versioned release. Install
`src/nlt_server.py` and `src/readings.json` in `/srv/life-of-david/nlt` outside
the document root. Enable `ops/life-of-david-nlt.service` in systemd. The unit
loads the API key from a root-only credential file via systemd; never place the
key in this repo or the public directory. On Caddy, route `/api/nlt/*` to
`127.0.0.1:18844` and permit `pkg.api.bible` for scripts and `fums.api.bible`
for usage reporting. Confirm the provider content, attribution and reporting
end to end before activating the new release. Rollback: repoint the public
symlink to the previous release, restore the original Caddy site block,
validate and reload Caddy, and stop the NLT service if no release uses it.
