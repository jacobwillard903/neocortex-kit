# Shared skills

Skills built for one person's real work, cleaned of their names, data and keys, then shared with everyone who has the kit. When a skill helps one business, every other one gets it too.

## What you get

- Every shared skill shows up in your skills folder by itself, the same way the kit's own skills do. Start one by typing `/` and its name.
- They arrive with the normal update. If you have the NeoCortex updater, its nightly run (or the Update button) brings new shared skills, new versions and rollbacks. Nothing to do.
- Your own skills are never changed or removed. A shared skill arrives as a link to a read-only copy in `~/.neocortex/shared-skills/`. Updates only ever change those links. A real folder in your skills folder is yours and is never touched.
- If you already have a skill with the same name, yours wins and the shared one is skipped.

## Your choices

Run these from the kit folder:

```bash
setup/library.sh status                      # every shared skill: on, off, pinned, or "yours wins"
setup/library.sh off <name>                  # turn one off on this computer
setup/library.sh on <name>                   # turn it back on
setup/library.sh pin <name> v2               # hold one at a version you like
setup/library.sh unpin <name>                # follow the newest again
setup/library.sh fork <name>                 # make it your own editable copy
```

Your choices live in `~/.neocortex/shared-skills.json`. Updates read them and never overwrite them.

## Versions

Every shared skill keeps every version it ever had: `skills/<name>/v1/`, `v2/`, and so on. The index (`index.json`) says which one is current. If a new version turns out bad, it is pulled and everyone goes back to the last good one at their next update. A pulled version is never used, even on a computer pinned to it.

## Only the skills, without the full kit

Two commands, then it keeps itself up to date every day at 4:15:

```bash
git clone https://github.com/neocortex-starter/neocortex.git ~/.neocortex/kit
~/.neocortex/kit/setup/library.sh sync && ~/.neocortex/kit/setup/library.sh schedule on
```

## How a skill gets in

A skill is built for one person first. Before it is shared, it goes through a check that fails loudly and shares nothing if it finds the name of any client or contact, an email, a phone number, a network address, a password or a key. Names are swapped for generic ones (a real company becomes "Acme"), and a person reads every change before the new version is published. Nothing ever flows the other way: your computer only reads the library and never sends it anything.
