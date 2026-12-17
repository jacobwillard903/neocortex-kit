# How `/env` protects your API keys (plain English)

`/env` stores your API keys and secrets in the **macOS Keychain** — the same
encrypted vault macOS uses for your saved passwords. This page explains, honestly,
what that protects you from and what it doesn't, so you can decide if it's right
for you.

## What `/env` does for you

- **Your keys never leave your Mac.** `/env` makes no internet connection. Nothing
  is uploaded, synced to a server, or sent to anyone. Everything happens on your
  computer.
- **Your keys are never shown to the AI.** You type your key into a small popup
  window, not into the chat. The AI only ever sees the key's *name* (like
  `OPENAI_API_KEY`), never the key itself.
- **Your keys are never saved in a plain file.** Unlike a `.env` file (which is
  readable text sitting in your project folder), your key is encrypted inside the
  Keychain.
- **Your keys can't be accidentally posted to GitHub.** Because they're not in
  your project folder, there's no way to accidentally commit and publish them —
  which is the single most common way people leak API keys.

## What protects them (verified)

- **Encrypted at rest.** If someone copies the Keychain file off your Mac (a stolen
  laptop that's powered off, a backup, a synced folder), they get scrambled data,
  not your keys.
- **Locked to your login.** When your Mac is locked or logged out, the Keychain is
  locked. Your keys can't be read without your Mac login password.

## What `/env` does NOT protect against (be honest with yourself)

- **Malicious software already running on your Mac, as you, while you're logged in.**
  If your computer is already infected with malware running under your account, that
  malware can read your Keychain — *and it could also read a `.env` file, your saved
  browser passwords, or record your keystrokes.* No tool that lets an app use your
  keys automatically can prevent this. This isn't unique to `/env`; it's true of any
  secret stored on a compromised machine.
- **Someone with your unlocked Mac in front of them.** Physical access to an
  unlocked, logged-in computer beats almost every protection.

## Honest comparison

`/env` is **more secure than the two things most people do today**:
- More secure than a `.env` file (which is unencrypted text that can be copied,
  backed up, or accidentally pushed to GitHub).
- More secure than pasting your key into ChatGPT or Claude (which records it).

It is **not** "unhackable." Nothing is. It protects your keys everywhere except on a
computer that's already compromised or physically in someone else's hands while
unlocked.

## Requirements / limits

- **macOS only.** It uses Apple's Keychain. It will not run on Windows or Linux, and
  it will refuse to store anything there rather than fall back to something less safe.
- Needs a desktop session for the popup (won't work over a remote SSH connection).

## No warranty

`/env` is provided as-is, with no warranty. You are responsible for the security of
your own computer (keeping macOS updated, not running untrusted software, using a
strong login password and FileVault). Use of this tool is at your own risk.
