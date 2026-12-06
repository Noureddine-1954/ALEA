# Security

Report vulnerabilities privately to the maintainer through GitHub’s
private vulnerability reporting if enabled. Otherwise use an existing
private contact channel. Include affected versions, impact and a
sanitized reproduction. Keep credentials and private prompts out of
public issues and attachments.

## Credentials and public gateway

The gateway operator stores the fresh Groq key as a Cloudflare Worker
secret. Browser and terminal users of that profile send no API key.
Direct providers use separate personal credentials. The default web
server binds to loopback, checks the Host and POST Origin, and exposes
fixed verification commands. Its subprocess interface accepts no shell
command from a browser request.

An anonymous gateway can still be abused. Clients can distribute
traffic or exhaust the shared quota, and users behind a shared IP may
be throttled together. Admission reserves bounded global capacity before
contacting Groq. Failed calls retain their allocation. See the
[gateway runbook](docs/gateway.md) for the limits, emergency switch and
operator actions. Do not send confidential course content or private
conversation context through the shared endpoint.

## Historical findings and remediation

The scan of current publishable files and the index found no patterns
covered by the release scanner. Reachable commits
`09e0f1cf20a0b8d147298a16a708f2af89b8335b` and
`68a572e08a1242a554410a4a9f9e7274eca0ea` contain exposed Groq material
in `.env.example` and `.grok_api_key`. Both commits are reachable from
local `main`, cached `origin/main` and cached `origin/HEAD`. No local
tags were present. The scan did not query remote-only refs or forks.

1. Revoke every affected key in the provider dashboard. Confirm revocation
   privately and review usage and billing since exposure.
2. Keep the clean current tree. Before publication, authorize either a
   new public history built from that reviewed tree or a coordinated
   history cleanup. For a rewrite, use a private backup and disposable
   mirror. Remove `.grok_api_key` and replace the earlier
   `.env.example` with a sanitized template across affected refs.
   Re-scan the candidate refs before any authorized force update.
3. Coordinate cache and pull-request cleanup with the hosting service,
   and ask collaborators to reclone. Copies in other clones or forks can
   remain. The current deletion and redaction do not change history.

Run `python3 scripts/check_release_secrets.py` to scan the index and
publishable working files. Add `--history` to audit local refs after
any authorized cleanup. The script reports paths, commit IDs and
pattern names. Use its limited signatures alongside hosted and manual secret scanning.

KaTeX is vendored under its upstream notice and was updated to 0.18.2
to address the advisory covering earlier versions.
[Upstream advisory](https://github.com/KaTeX/KaTeX/security/advisories/GHSA-238p-pmpm-9mq7)
