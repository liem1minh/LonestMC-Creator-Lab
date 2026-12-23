# CurseForge integration safeguards — V3.8.2

Independent, local-only Minecraft video planning tool. Not a mod launcher or affiliated with Overwolf. This is a conservative engineering review, not legal approval or a claim of certification.

## Scope and changes
- Official API only, HTTPS direct connection without HTTP proxies or redirects for the CurseForge host. No evasion of restrictions. Users must not use a VPN to conceal identity or location.
- Confirm approval for this project and use a personal, non-transferable key. The key is entered for each request and is not intentionally persisted, logged, sent to AI, published, or included in exported files.
- No server-side cache, reusable export token, database, persistent browser storage or downloadable report for CurseForge results. Temporary in-memory processing is necessary to resolve dependencies and display the current response; preview is discarded after two minutes, on leaving the builder or on manual dismissal. No reuse across requests.
- Third-party distribution restrictions are respected when exposed by the API. No JAR download, hosting, redistribution, or direct CDN links from CurseForge.
- CurseForge-derived manifest, TXT and JSON exports are disabled, including server-side export. Use the official CurseForge App to install mods and export the profile.
- Single concurrent lookup; local cooldown and per-lookup request ceiling; stop on an HTTP or network failure, including quota/access failures. These are local limits, not a guarantee of the provider's quota or billing.
- Modrinth fallback uses the original user inputs only. Modrinth export and unrelated creator tools remain available.
- Public repository must contain source and documentation only, never API keys, private backups, API responses or private modpack data.

## Ask Overwolf before enabling API use and before restoring exports
"LonestMC Creator Lab is a local personal Minecraft video planning tool. We intend to use the official API only to display live compatibility and dependency information, without retaining or caching API responses, and direct users to the official CurseForge App for installation. Is temporary in-memory processing and a short-lived on-screen preview permitted under the no-save/no-cache clause? Would generating a local CurseForge-compatible manifest.json containing only projectID and fileID for import into the official CurseForge App be permitted? No JARs would be downloaded, hosted or redistributed by our application. We will keep API-derived exports disabled until we receive your confirmation."

Follow any additional approval conditions and applicable documentation. If access is revoked or terminated, stop using the API and delete all copies of the key.

## Official references
- https://support.curseforge.com/support/solutions/articles/9000207405
- https://support.curseforge.com/support/solutions/articles/9000208346
- https://support.curseforge.com/support/solutions/articles/9000207877
- https://support.curseforge.com/support/solutions/articles/9000198501-exporting-modpacks
