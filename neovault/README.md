# NeoVault

Your passwords in one vault that lives on your own Mac. Your agents sign in to
websites for you, and they never see a password.

## What it is

- **The safe.** An open source vault server (Vaultwarden, unchanged, at a
  pinned version) runs in the background on this Mac. It only listens to this
  Mac. Everything in it is locked with keys that never leave the Mac.
- **Hats.** A hat is one identity: you, or one of your businesses. Each hat is
  its own folder in the vault with its own read-only robot account. An agent
  working in one business's folder can open that hat only.
- **The import page.** One page gathers every password saved on this Mac:
  every browser profile (Chrome, Brave, Edge, Arc, Vivaldi, Opera), Apple
  Passwords, and exports from Google or other password managers. It sorts them
  into hats, merges duplicates, and waits for you to press Import. Export files
  are erased after.
- **The agent door.** The `neovault` command. It types a login into a browser
  tab by itself, so the agent never reads the password.
- **Your phone and Chrome.** The free Bitwarden apps fill passwords from this
  vault over your private Tailscale link, and keep a copy for when the Mac sleeps.
- **Backups.** Every night a locked copy goes to iCloud Drive, in a folder
  called NeoVault Backups. Your passphrase unlocks it.

## Setup

The setup step does it all: `setup/setup.sh --step neovault`. By hand:

```
bash neovault/scripts/install.sh
neovault init --hats ~/.neocortex/neovault/hats.json --root ~/NeoCortex
neovault import
```

To see your vault sign-in for the phone app: `neovault owner-password --window`.

## Commands

```
neovault has  --hat <hat> --origin <https://site>
neovault fill --hat <hat> --cdp <http://127.0.0.1:PORT> --target <tabId> [--otp] [--username <u>] [--submit]
neovault list [--hat <hat>]
neovault get  [--hat <hat>] <name or site> [--field password|username|otp|notes|<field>]
neovault run  [--hat <hat>] --env NAME=<name or site>[:field] -- <command>
neovault add-card --section <person> --name <name> --exp MM/YY [--zip <z>]   (number, code, PIN from NEOVAULT_CARD_NUMBER, _CODE, _PIN)
neovault import | init | status | hat | backup | owner-password --window
```

`--hat` defaults to the hat of the folder you are in, and a folder may use only
its own hat.

`get` hands a secret to another program only: inside `$( )`, or piped into a
command. A bare call whose output would land on a screen or in an agent's chat
prints nothing secret. A person can see a value with `--reveal` in a terminal
they typed in.

## Where things are

| What | Where |
|------|-------|
| Vault data, settings (no secrets) | `~/.neocortex/neovault/` |
| Passphrase, robot passwords, admin token | the Keychain, as `ccenv.NEOVAULT_*` |
| Server log | `~/Library/Logs/neocortex/com.neocortex.neovault.log` |
| Backups | iCloud Drive, `NeoVault Backups` |

Restore a backup into an empty folder:
`openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -in <file> | tar xz -C <folder>`
(it asks for the passphrase).

## Test

`node test/e2e.mjs` runs a throwaway vault with its own port and Keychain names:
setup, import, the walls, the output guard, and a real browser sign-in with a
2FA code.

## Licenses

NeoVault's own code is under the kit's license. The vault server is
Vaultwarden (AGPL-3.0) and the web vault is Bitwarden's web client
(GPL-3.0), both used unchanged. See `NOTICE`.
