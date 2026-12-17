---
name: t3
description: "Operate the T3 Code server on your Mac: pair a phone or browser, mint a pairing link, restart or update the service, add a project, list or revoke devices, check status. Use when the user types /t3 or says pair my phone, t3 link, t3 restart, add this repo to t3, t3 status."
---

# t3

Needs T3 Code (the desktop app or its background service) on this Mac. Without it, say so in one
line and stop.

Local facts: if `~/neocortex/system/references/skill-local/t3.md` exists, read it first; it holds
this machine's server address, launchd label, plist path, Node path and pairing host. Without it,
use the defaults below and the address the T3 app shows under Settings, Connections.

Defaults: data in `~/.t3`, log `~/.t3/userdata/logs/boot-service.log`, the server address is
`T3_HOST` below (whatever host and port this Mac's T3 server listens on).

Every command needs Node 22 or newer in front. If `node -v` is older, put a Node 22 bin folder
first on PATH (for nvm: `export PATH="$HOME/.nvm/versions/node/<v22.x>/bin:$PATH"`).

## Pin the CLI to the server's version, never `t3@latest`

`t3@latest` can be newer than the server that runs. A newer CLI can write pairing codes and
sessions to a database the server does not read, so every code fails with 401
`invalid_credential` while `auth pairing list` still shows it (seen 2026-10-16). Read the version
the server runs, and put this line in the same command as every `t3` call below (shell state
does not carry between tool calls):

```
T3V=$(curl -s <T3_HOST>/.well-known/t3/environment | sed -n 's/.*"serverVersion":"\([^"]*\)".*/\1/p')
```

No answer from the server: use the app's version,
`defaults read "/Applications/<the T3 Code app>.app/Contents/Info.plist" CFBundleShortVersionString`.

## Pair a device

Codes are one-time and per device. Mint one, label it, hand the user only that one.

```
npx -y t3@$T3V pair --ttl 24h --label "<owner> iPhone"
```

If the printed URL carries a host the device cannot reach (a public IP behind a router, for
example), hand the user the same token on a host it can reach: `<T3_HOST>/pair#token=<TOKEN>`.
Phone: T3 Code app, Settings, Environments, Add environment, Host `<T3_HOST>`, Pairing code = the
token. Browser: open the printed URL. "The environment credential is invalid" means a code that
was already used; mint a fresh one.

## Status, devices, revoke

```
npx -y t3@$T3V service status
npx -y t3@$T3V auth session list
npx -y t3@$T3V auth session revoke <id>
npx -y t3@$T3V auth pairing list
```

## Restart, and any change to the plist

`launchctl kickstart -k` restarts with the OLD plist. After editing the service plist (for example
`T3CODE_HOST`, `T3CODE_PORT`, `T3CODE_LOG_LEVEL`, whose valid values are
`All Fatal Error Warn Info Debug Trace None`, capitalized) do:

```
launchctl bootout gui/$(id -u)/<label>; sleep 2
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/<label>.plist
```

Then curl `<T3_HOST>/` for a 200. A wrong env value makes the child exit in a loop; the log shows
`SchemaError`.

## Update

An update is the one time the CLI runs ahead of the server: name the version you move to,
`npx -y t3@<new version> service update`, never `@latest`. It may rewrite the plist and drop
`T3CODE_HOST`. After an update:
check `plutil -p` on the plist, re-add the host, bootout + bootstrap.

## Projects

```
npx -y t3@$T3V project add <repo root> --title <Name>
```

Add the repo root (the folder holding `.git`), not a parent folder.

## Do not

- Do not install the desktop app while the service runs on the same data folder: it starts a
  second engine on the same database (issue #820).
- Do not use `--tailscale-serve` or `pair --tailscale` unless the Tailscale network has HTTPS certificates turned on.
- Do not put a pairing URL in a file that is committed.
