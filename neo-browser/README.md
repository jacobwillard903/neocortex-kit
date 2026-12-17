# Neo Browser

Your agents browse websites in real Google Chrome. There is one agent Chrome, separate from your
everyday Chrome: one app, one Dock icon, ONE window. Every agent's page is a tab in that window,
opened in the background. When no agent has had a tab open for 10 minutes, the agent Chrome quits by
itself; the next agent that needs a page starts it again, hidden. Sign-ins survive the restart.

## What it does

- `neo-browser open --as <hat> [url]` opens a page in a new tab of the one window, for a person.
- The browser tool gives agents open, navigate, snapshot, text, click, type, press, select,
  screenshot, wait, login and tabs.
- One window means one Chrome profile. Every hat (one identity: you, a business, school) works in that
  profile as its own accounts. Google keeps every signed-in account in one browser session, so a
  Google page opens as the hat's own account by itself (`authuser=<email>`, `src/google.mjs`); an
  address naming another hat's Google account is refused. Other sites sign in from the vault with
  the hat's own login (the login hook below).
- The hat comes from the folder the agent works in. A hat walled off from that folder is refused.
- Each agent session owns its own tabs and never sees another session's tabs. Each agent keeps one
  tab and reuses it. Its tab closes when the agent closes it, when its chat ends, or after 15 minutes
  unused. A script's tab (`neo-browser tab`, or `src/script.mjs` `hatTab`) closes once the script is
  gone.
- Agents never take your keyboard and nothing ever comes to the front (measured on Chrome 158,
  macOS 26, `src/chrome.mjs`): the agent Chrome starts hidden through the Mac's app launcher
  (`open -n -g -j`) with no window; its one window is made by the remote control in the background
  and stays hidden with the app; every later tab is a background tab in that window and loads,
  runs and takes screenshots there. Click its Dock icon to see the window and its tabs.
- The agent Chrome quits by itself once nobody uses it (`src/idle.mjs`): no agent tab open, no tab
  kept for a person in the last 2 hours, and the agent Chrome not the app in front, for 10 minutes
  (`agentChrome.idleQuitMinutes`). It quits politely, so cookies are saved, and it starts with
  `--restore-last-session`, so sign-ins kept only for the browser session survive too (without that
  flag Chrome drops them at the next start; with it no old window or tab comes back).
- `neo-browser watch` (a login job) tidies and quits the agent Chrome when idle (`src/watch.mjs`). It
  never starts Chrome and never opens a window. Every tool server runs the same idle check every two
  minutes.
- A page a person uses is never closed under them. A tab opened with `neo-browser open`, a tab an
  agent keeps for a person (`keep: true` on `browser_open`, or `browser_tabs` action `keep`: for a
  captcha, a code typed by hand, a sign-in they finish) and a tab the person opened by hand are
  never closed by the tidy-up.
- The agent Chrome is started so that no agent owns it: on a Mac through the Mac's app launcher, so
  its parent is the system, not the agent. Agent apps kill what an agent started when they close that
  agent (T3 Code does, about two minutes after the agent's turn ends).
- Sign-in pages are handled by the tool. It asks NeoVault to fill the hat's login (the agent never
  sees the password), then presses Sign in. On Google's account chooser it picks the hat's own
  account, or "Use another account" and signs that one in. Chrome's own saved passwords live in the
  one shared profile, so only the hat they belong to (`agentChrome.savedLoginsHat`, default the
  default hat) may fall back to them. A 2FA code comes from NeoVault or from a texted code. A captcha,
  a passkey or a phone approval goes to you.
- A passkey, security key or Touch ID request never opens the Mac's passkey sheet from an agent tab:
  that sheet brings Chrome to the front and takes your keyboard. Each agent tab answers such requests
  with a made-up key that never responds (Chrome's remote control WebAuthn domain), so nothing shows
  and nothing is signed in or saved with it; the agent is told the step needs you. A tab kept for you
  gets your real passkey back once you are at that tab. Chrome's own "sign in to Chrome?" offers after
  a Google sign-in are switched off in the profile when the agent Chrome starts, and one that shows
  anyway is answered "no" by script (`src/quiet.mjs`).
- Previewing an app you are building on this computer stays in the chat app's own preview panel.

## How it drives Chrome

- The driver is `patchright-core` (pinned in `package.json`): Playwright with the signs of automation
  that bot checks look for taken out. It does not turn on Chrome's `Runtime` or `Console` reporting,
  and page scripts run in their own isolated world, so the page cannot see them.
- It moves and types like a person (`src/human.mjs`). A click is a curved mouse path to a random spot
  inside the target, a short pause, a short press; it takes well under a second. Typing is one key
  at a time with uneven gaps and an odd short pause, and the field ends with exactly the text. A part
  of the page out of view is reached with uneven scroll-wheel steps. The curve comes from
  `ghost-cursor`'s `path()`.
- All of it goes into the tab through Chrome's remote control. Your own mouse pointer and keyboard are
  never used, and Chrome is never brought to the front.
- The sign-in hook presses Sign in the same way. It still never types a password.
- A script of your own that drives a real website should do the same: `patchright-core` plus
  `src/human.mjs` (`clickLocator`, `typeInto`, `typeKeys`, `scrollBy`), never plain Playwright or
  Puppeteer.
- The launchers install the packages by themselves the first time they are missing
  (`bin/packages.sh`), so a copy that came without `node_modules` works on its next start.

## Commands

```
neo-browser open --as <hat> [url]    a page in a new background tab of the one window, for a person
neo-browser tab --as <hat> [url]     a tab for a script (--json: its remote control address and tab id)
neo-browser status                   the agent Chrome: running, hidden, windows, tabs, idle time
neo-browser accounts                 the Google accounts signed in now, and each hat's (asks Google)
neo-browser which [folder]           the hat a folder may use
neo-browser signin --as <hat>        open Google's sign-in for the hat's account, to add it
neo-browser watch                    the watch job (run it at login): tidy, quit when idle
neo-browser stop                     quit the agent Chrome (its sign-ins stay saved)
neo-browser hats                     the hats and the walls
```

## Settings

`~/.neocortex/neo-browser/config.json`:

```json
{
  "home": "~/NeoCortex",
  "hatsFile": "~/.neocortex/neovault/hats.json",
  "defaultHat": "me",
  "agentChrome": { "folder": "~/.neocortex/neo-browser/chrome", "profile": "Default", "port": 9300, "idleQuitMinutes": 10 },
  "hats": [{ "id": "me", "account": "me@example.com" }, { "id": "work", "account": "me@work.example" }],
  "walls": { "work/": "work" }
}
```

- `hatsFile` is NeoVault's hat list. When it exists, it decides the hats, their accounts and the
  walls; this file then only adds each hat's account.
- `agentChrome`: the one Chrome. `profile` is its one profile folder. `port` is the one it tries
  first; a free one is picked when it is taken. `program` is the Chrome program (default: the usual
  Mac path). `idleQuitMinutes`: how long it may sit with no agent tab before it quits.
  `savedLoginsHat`: the hat whose logins Chrome's own password store holds.
- `program` is read before the older `app` and `chrome` settings: a setup that changes its Chrome
  layout points those at a path that does not exist, and tool servers still running older code
  refuse to start Chrome instead of starting the old layout.
- The remote control port only listens on this computer (127.0.0.1).

## The walls

1. The working folder picks the hat (longest match in the wall map; anything else is the default hat).
2. A session may name a narrower folder (`folder`), never a wider one or a sibling.
3. A session that edited files in one walled folder cannot use another walled hat.
4. Once a session uses a hat, it keeps it.
5. In the shared profile, a Google page opens as the hat's own account and another hat's account is
   refused; the vault fills only the hat's own logins. A site already signed in as someone else is
   signed out and in again by the agent on demand.

## Test

`npm test` runs `test/front.test.mjs` (no browser: front.mjs can hide the agent Chrome but never show
or raise it), the human input tests (`test/human.test.mjs`, no browser), `test/quiet.test.mjs` (no
browser: the passkey guard and the sign-in offers), the driver tests (`test/driver.test.mjs`, a
headless Chrome in a throwaway folder and a local page), the tidy tests (`test/tidy.test.mjs`, a
throwaway headless agent Chrome started the way the real one starts: one window for every tab, person
tabs, script tabs, the Google account rule, the idle quit with a session sign-in kept across the
restart) and the smoke test. `node test/onewindow.live.mjs`, run on a Mac with a screen session,
drives the real agent Chrome through three hats' tool servers and fails if the app in front changes,
a second Chrome or window appears, or a window shows on a screen. `node test/passkey.live.mjs`, run
from a hat's folder while nobody uses the Mac, makes real passkey requests in one background agent tab
and fails if the app in front changes at any moment.
`node test/smoke.mjs --cwd <folder> --url <url> --text` talks to the tool the way an agent app does.
