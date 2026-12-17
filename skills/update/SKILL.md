---
name: update
description: "Update the whole NeoCortex package with one command: the chat app, the agents, the kit's skills and template, Neo Router, NeoSpeak, NeoVault, Neo Browser, NeoTracker and Tailscale, each to the tested version. The chat app restarts only when no chat is running; while one runs, it waits and updates by itself after. Never overwrites a file the person changed. Use when the user types /update, or says update everything, update the fleet, are there updates, check for updates, is everything up to date, update T3, update the chat app, install the latest."
---

# update

One command updates every piece of the package that is installed on this Mac. Pieces that are not
installed are skipped. Everyone gets the tested set of versions (the known-good set); a version
reaches that set only after it ran a day on the test Mac with no trouble.

## Who you are talking to

Someone who may only know AI chat apps. Plain words, short messages. Do every step yourself; never
hand them a command. Never send a message to anyone.

## 1. Find the updater

```bash
u="$(command -v neocortex-update || true)"
[ -n "$u" ] || u="$HOME/.neocortex/bin/neocortex-update"
[ -x "$u" ] || u="$(ls "$NEOCORTEX_KIT"/setup/update.sh 2>/dev/null || true)"
[ -x "$u" ] || u="$(find "$HOME" -maxdepth 5 -path '*/setup/update.sh' -not -path '*/node_modules/*' 2>/dev/null | head -1)"
echo "$u"
```

Nothing found means the kit is not set up on this Mac: say so in one line and stop.

## 2. Check

```bash
"$u" --check --json
```

One row per installed piece: `installed` (what they have), `available` (what they will get),
`update` (true when there is one), `restart` (true when that piece restarts). Tell them in one or
two lines what will update. If nothing has an update, say "everything is up to date" and stop.

## 3. Apply

Do not ask first when they asked you to update; just run it. If they only asked whether there are
updates, show step 2 and ask one yes or no question.

```bash
"$u" --apply --json            # everything
"$u" --apply --only t3 --json  # one piece; names: "$u" --list
```

One line per event: `piece`, `state`, `message`.

- `done`: updated. `skipped`: up to date, not installed, or nothing tested yet.
- `waiting`: chats are still running, so the chat app did not restart. It updates by itself when
  they finish. This includes the chat you are in: say "the chat app updates itself after this chat
  finishes" and carry on. Never stop or close a running chat to make room for an update.
- `needs-you`: the message says what the person must click (for example their Mac password once).
  Pass it on in plain words.
- `failed`: say what failed in one line. A failed piece never stops the others.

The kit piece reports which of their files it kept because they changed them. Mention those by
name; never overwrite them.

After the kit piece is `done`, run the finish-setup skill's helper (`scripts/steps.mjs` in that
skill's folder). A plan row with `"question": true` and status `todo` is a setup question this
update added. Ask it now, the way the finish-setup skill's step 3d says, once. Rows that are not
questions wait for "finish setup".

## 4. Night updates (only if they ask)

"Update by itself at night": `"$u" --nightly on` (off: `--nightly off`). It runs at 3:30 and still
waits for running chats.

Night brain updates are a different switch: they keep the brain current, not the apps. On or off:
`NEOCORTEX_BRAIN_NIGHTLY=on|off bash <kit>/setup/setup.sh --step brain-nightly --json` (the
finish-setup skill, step 3d). Only on a clear yes.

## The test Mac (the kit's owner only)

On the test Mac, `~/.neocortex/update.json` says `"canary": true`: it takes each new version first.

- `"$u" --promote --dry-run`, then `"$u" --promote`: move every version that ran a day with no
  trouble into `release.json`, the known-good set, then publish the kit as usual.
- `"$u" --trouble <piece> --note "what went wrong"`: keep that version out of the set.
