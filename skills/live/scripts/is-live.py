#!/usr/bin/env python3
"""is-live: which of the three steps a change is at, in one line (/live).

Why: in one measured night audit the question "is it live?" came up 18 times, because "on a
branch", "merged" and "live" all sounded the same in agent replies. This prints the step with
the check behind it:

  1. On a branch     not on main, not live  (gh pr view says OPEN, or the ancestry check fails)
  2. On main         as <sha>, not live yet (git merge-base --is-ancestor <sha> origin/main)
  3. Live            production serves a sha that contains it (read the version URL, then
                     git merge-base --is-ancestor <sha> <served sha>), checked HH:MM

A merge queue that rebases means a branch commit is never itself on main. Its landed twin is
found by a PR comment like "Shipped to main as <sha>", or by the same subject and author time on
origin/main. A sha that does not resolve is reported as unknown, never as "not landed".

Local services (things with no deploy, run by launchd or a plain process) are "live" only when
the build artifact is newer than the change, the process started after that build, and the port
answers a real request. All three are printed as evidence.

Every product and service fact comes from a JSON config: $LIVE_CONFIG, else
~/.config/neocortex/live.json (or --config). With no config the app repo is the git repo of the
cwd (or --repo), steps 1 and 2 work from git alone, step 3 says no version URL is configured,
and there are no services. Example config (all keys optional):

  {"timezone": "America/New_York",
   "app": {"name": "example.com", "repo": "~/code/app", "github": "owner/repo",
           "main_branch": "main", "version_url": "https://example.com/api/version",
           "sha_field": "sha", "deploy_delay": "1 to 2 minutes",
           "shipped_comment_regex": "Shipped to main as ([0-9a-f]{7,40})"},
   "services": {"web": {"name": "Web app", "words": ["web", "3000"],
                        "launchd_label": "com.example.web", "port": 3000,
                        "repo": "~/code/web", "paths": ["src/", "package.json"],
                        "artifact": "~/code/web/.next/BUILD_ID", "artifact_word": "built",
                        "urls": ["http://127.0.0.1:3000/"]}}}

  is-live.py                      newest commit of the current branch or worktree (cwd)
  is-live.py 123 | '#123'         a PR number (needs gh, logged in)
  is-live.py feat/my-change | 362e03347 | a few words of the subject
  is-live.py web [sha]            a configured service: the newest commit touching its source, or <sha>
  is-live.py --repo <worktree>    default target taken from that repo or worktree
  is-live.py --json               the evidence as JSON (the line is in "line")
  is-live.py --no-fetch           skip the `git fetch origin main` (read-only either way)

Read-only: git fetch, git log/rev-parse/merge-base/reflog, gh pr view/list, curl, launchctl
list, pgrep, ps. Python 3.9+ standard library only; needs git, plus curl for HTTP checks, gh
for PR numbers, and launchctl (macOS) or pgrep for service start times.
"""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
except ImportError:  # Python older than 3.9
    ZoneInfo = None

HOME = Path.home()
DEFAULT_CONFIG = HOME / ".config" / "neocortex" / "live.json"
DEFAULT_SHIPPED = r"Shipped to main as ([0-9a-f]{7,40})"
SHA_RE = re.compile(r"^[0-9a-f]{7,40}$")
PR_RE = re.compile(r"^(?:#|pr\s*#?)?(\d{1,6})$", re.I)
GH_RE = re.compile(r"github\.com[:/]+([^/\s]+/[^/\s]+?)(?:\.git)?/?$", re.I)

# Filled from the config by setup().
TZ = None
CONFIG_PATH = None
APP = {}
SERVICES = {}
SERVICE_WORDS = {}


class ConfigError(Exception):
    pass


# ---------------------------------------------------------------------------- config

def expand(p):
    return Path(os.path.expandvars(str(p))).expanduser() if p else None


def load_config(arg):
    """(config dict, path or None). A path named explicitly must exist and parse."""
    explicit = arg or os.environ.get("LIVE_CONFIG")
    path = expand(explicit) if explicit else DEFAULT_CONFIG
    if not path.exists():
        if explicit:
            raise ConfigError(f"the config {path} does not exist")
        return {}, None
    try:
        cfg = json.loads(path.read_text())
    except (OSError, ValueError) as e:
        raise ConfigError(f"the config {path} is not readable JSON ({str(e)[:60]})")
    if not isinstance(cfg, dict):
        raise ConfigError(f"the config {path} is not a JSON object")
    return cfg, path


def local_tz(name):
    if name and ZoneInfo:
        try:
            return ZoneInfo(name)
        except Exception:  # noqa: BLE001 (unknown zone or no tz database)
            pass
    return dt.datetime.now().astimezone().tzinfo


def setup(cfg, path):
    global TZ, CONFIG_PATH
    TZ = local_tz(cfg.get("timezone"))
    CONFIG_PATH = path
    a = cfg.get("app") or {}
    url = a.get("version_url") or None
    host = re.sub(r"^[a-z]+://", "", url).split("/")[0] if url else None
    APP.update(
        repo=expand(a.get("repo")),
        name=a.get("name") or host,
        github=a.get("github") or None,
        main=a.get("main_branch") or "main",
        version_url=url,
        sha_field=a.get("sha_field") or "sha",
        deploy_delay=a.get("deploy_delay") or None,
        shipped=re.compile(a.get("shipped_comment_regex") or DEFAULT_SHIPPED),
    )
    for key, s in (cfg.get("services") or {}).items():
        port = s.get("port")
        repo = expand(s.get("repo")) or APP["repo"]
        if repo is None:
            rc, top, _ = git(Path.cwd(), "rev-parse", "--show-toplevel")
            repo = Path(top) if rc == 0 else Path.cwd()
        urls = s.get("urls") or ([f"http://127.0.0.1:{port}/"] if port else [])
        name = s.get("name") or key
        SERVICES[key] = {
            "name": name, "label": s.get("launchd_label") or None, "process": s.get("process") or None,
            "port": port, "repo": repo, "repo_word": s.get("repo_word") or f"the {repo.name} repo",
            "main": s.get("main_branch") or "main", "urls": urls,
            "paths": tuple(s.get("paths") or ("",)),
            "ignore_suffixes": tuple(s.get("ignore_suffixes") or ()),
            "artifact": expand(s.get("artifact")), "artifact_word": s.get("artifact_word") or "built",
        }
        words = [key, name, *(s.get("words") or [])]
        if port:
            words += [str(port), f":{port}"]
        for w in words:
            SERVICE_WORDS[str(w).lower()] = key


# ---------------------------------------------------------------------------- helpers

def run(cmd, timeout=25, cwd=None, env=None):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd, env=env)
        return r.returncode, r.stdout.strip(), r.stderr.strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return 124, "", str(e)


def git(repo, *args, timeout=25):
    return run(["git", "-C", str(repo), *args], timeout=timeout)


def resolve(repo, ref):
    """Full sha of a commit, or None when it does not resolve (never read that as 'not landed')."""
    rc, out, _ = git(repo, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
    return out if rc == 0 and out else None


def is_ancestor(repo, a, b):
    """True / False, or None when either side does not resolve."""
    if not resolve(repo, a) or not resolve(repo, b):
        return None
    rc, _, _ = git(repo, "merge-base", "--is-ancestor", a, b)
    return rc == 0 if rc in (0, 1) else None


def info(repo, sha):
    """(subject, author epoch, committer epoch) of a commit."""
    rc, out, _ = git(repo, "show", "-s", "--format=%s%x00%at%x00%ct", sha)
    if rc != 0:
        return "", 0, 0
    s, at, ct = out.split("\x00")
    return s, int(at), int(ct)


_COMMON = {}


def common_dir(repo):
    """The shared .git folder, so a worktree and its main checkout count as one repo."""
    k = str(repo)
    if k not in _COMMON:
        rc, out, _ = git(repo, "rev-parse", "--git-common-dir")
        _COMMON[k] = (Path(repo) / out).resolve() if rc == 0 and out else None
    return _COMMON[k]


def same_repo(a, b):
    if not a or not b:
        return False
    ca, cb = common_dir(a), common_dir(b)
    return ca is not None and ca == cb


def origin_url(repo):
    rc, out, _ = git(repo, "remote", "get-url", "origin")
    return out if rc == 0 else None


def gh_slug(repo):
    """owner/repo for gh: the configured one, else read off a GitHub origin remote."""
    if APP["github"]:
        return APP["github"]
    m = GH_RE.search(origin_url(repo) or "")
    return m.group(1) if m else None


_MREF = {}


def main_ref(repo):
    """origin/<main> when it resolves, else the local <main> branch (a repo with no remote)."""
    k = str(repo)
    if k not in _MREF:
        m = APP["main"]
        _MREF[k] = next((r for r in (f"origin/{m}", m) if resolve(repo, r)), None)
    return _MREF[k]


def short(sha):
    return (sha or "")[:9]


def hm(t):
    return f"{t:%H:%M}"


def when(epoch, now):
    t = dt.datetime.fromtimestamp(epoch, TZ)
    d = (now.date() - t.date()).days
    return hm(t) if d == 0 else (f"yesterday {hm(t)}" if d == 1 else f"{t:%a} {t.month}/{t.day} {hm(t)}")


def plain(subject, n=60):
    """A commit subject in plain words: area without its tags, then the first clause."""
    s = re.sub(r"\s+", " ", subject or "").replace('"', "'").strip()
    area, sep, rest = s.partition(": ")
    if sep and len(area) <= 70:
        area = re.sub(r"\s*\([^)]*\)", "", area).strip()
        rest = re.split(r"(?<=[a-z0-9)'])[.;] ", rest, maxsplit=1)[0]
        s = f"{area}: {rest}" if area else rest
    s = re.sub(r"\s*\(#\d+\)", "", s)
    return s if len(s) <= n else s[:n - 1].rsplit(" ", 1)[0].rstrip(",;:") + "..."


def app_word(repo):
    return APP["name"] or f"the {Path(repo).name} repo"


def is_app_repo(top):
    if APP["repo"] and same_repo(top, APP["repo"]):
        return True
    url = (origin_url(top) or "").lower()
    return bool(APP["github"]) and APP["github"].lower() in url


def fetch_app(repo, no_fetch):
    if no_fetch:
        return "skipped"
    if origin_url(repo) is None:
        return "no remote"
    rc, _, err = git(repo, "fetch", "--quiet", "origin", APP["main"], timeout=30)
    return "ok" if rc == 0 else f"failed ({(err.splitlines() or ['?'])[-1][:60]})"


def served():
    """(served sha or None, checked-at datetime, error). The URL answers JSON with the sha in
    sha_field (a dotted path works), or the bare sha as plain text."""
    now = dt.datetime.now(TZ)
    rc, out, err = run(["curl", "-s", "-m", "10", APP["version_url"]], timeout=15)
    text = out.strip()
    try:
        d = json.loads(text)
    except ValueError:
        d = None
    sha = None
    if isinstance(d, dict):
        for k in APP["sha_field"].split("."):
            d = d.get(k) if isinstance(d, dict) else None
        sha = d.strip().lower() if isinstance(d, str) else None
    elif SHA_RE.match(text.lower()):
        sha = text.lower()
    if sha and SHA_RE.match(sha):
        return sha, now, None
    return None, now, (err or text or "no answer")[:80]


# ---------------------------------------------------------------------------- the app

def landed_twin(repo, sha, mref):
    """The commit on main that carries this change: itself if it is an ancestor, else the
    rebased twin with the same subject and author time (a merge queue rebases)."""
    if is_ancestor(repo, sha, mref):
        return sha
    subj, at, _ = info(repo, sha)
    if not at:
        return None
    since = dt.datetime.fromtimestamp(at - 60, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rc, out, _ = git(repo, "log", mref, f"--since={since}", "--format=%H%x00%at%x00%s", timeout=40)
    for ln in out.splitlines() if rc == 0 else []:
        h, a, s = ln.split("\x00", 2)
        if int(a) == at and s == subj:
            return h
    return None


def branches_holding(repo, sha, limit=2):
    m = APP["main"]
    rc, out, _ = git(repo, "for-each-ref", "--contains", sha, "--sort=-committerdate",
                     "--format=%(refname:short)", "refs/heads", "refs/remotes/origin")
    names = [b for b in out.splitlines() if b not in (m, f"origin/{m}", "origin/HEAD", "origin")] if rc == 0 else []
    seen, out_ = set(), []
    for b in names:
        k = b.removeprefix("origin/")
        if k not in seen:
            seen.add(k)
            out_.append(k)
    return out_[:limit]


def no_own_commits(repo, branch, sha):
    """True when a local branch's tip is still the main commit it was made from: its newest
    reflog entry is the creation or a reset, not a commit, rebase or cherry-pick. A branch whose
    commits landed on main as they are (a fast-forward) is an ancestor of main too, so the
    ancestry check alone cannot tell the two apart. No reflog (a remote-only branch): False."""
    mref = main_ref(repo)
    if not mref or not is_ancestor(repo, sha, mref):
        return False
    rc, out, _ = git(repo, "reflog", "show", "-n", "1", "--format=%H %gs", f"refs/heads/{branch}")
    if rc != 0 or not out:
        return False
    h, _, msg = out.partition(" ")
    return h == sha and msg.startswith(("branch: Created from", "reset: moving to"))


def open_pr_for(repo, branch):
    slug = gh_slug(repo)
    if not slug:
        return None
    rc, out, _ = run(["gh", "pr", "list", "--repo", slug, "--head", branch, "--state", "open",
                      "--json", "number", "--limit", "1"], timeout=20)
    try:
        prs = json.loads(out) if rc == 0 else []
        return prs[0]["number"] if prs else None
    except (ValueError, KeyError, IndexError):
        return None


def verdict(repo, sha, what, ev, branch=None, pr=None, main_sha=None):
    """The one line, steps 1 to 3, from a commit that resolves in the app repo."""
    now = dt.datetime.now(TZ)
    m = APP["main"]
    subj, _, _ = info(repo, sha)
    ev.update(sha=sha, subject=subj)
    mref = main_ref(repo)
    label = f'{short(sha)} "{plain(subj)}"'
    if not mref:
        return f"Unknown: neither origin/{m} nor {m} exists in {app_word(repo)}, so {what}{label} has no step."
    ev["main_ref"] = mref
    main_sha = main_sha or landed_twin(repo, sha, mref)
    fetch_note = "" if ev.get("fetch") in ("ok", "skipped", "no remote") else f" (git fetch {ev.get('fetch')}; local view)"
    if not main_sha:
        ev["step"] = 1
        if mref == f"origin/{m}" and is_ancestor(repo, sha, m):
            return f"On local {m}, not pushed to origin/{m}, not live: {what}{label}.{fetch_note}"
        held = [branch] if branch else branches_holding(repo, sha)
        if pr is None and held:
            pr = open_pr_for(repo, held[0])
        where = f" on {held[0]}" if held else ""
        prs = f", PR #{pr} open" if pr else (", no open PR" if held and gh_slug(repo) else "")
        return f"On a branch, not on {m}, not live: {what}{label}{where}{prs}.{fetch_note}"
    ev["main_sha"] = main_sha
    m_subj, _, m_ct = info(repo, main_sha)
    twin = "" if main_sha == sha else f" (landed as {short(main_sha)})"
    if not APP["version_url"]:
        ev["step"] = 2
        return (f"On {m} as {short(main_sha)}, live unproven: no version URL is configured (app.version_url), "
                f"so nothing shows what production serves. {what}{label}{twin}.{fetch_note}")
    srv, at, err = served()
    ev.update(served=srv, checked=at.isoformat(timespec="seconds"))
    name = APP["name"]
    if not srv:
        ev["step"] = 2
        return (f"On {m} as {short(main_sha)}, live check failed: {APP['version_url']} did not answer at {hm(at)} "
                f"({err}). {what}{label}.")
    if not resolve(repo, srv):
        ev["step"] = 2
        return (f"On {m} as {short(main_sha)}; {name} serves {short(srv)} (checked {hm(at)}), which is not in the "
                f"local repo yet, so live is unproven.{fetch_note}")
    if is_ancestor(repo, main_sha, srv):
        ev["step"] = 3
        return (f"Live: {name} serves {short(srv)}, which contains {what}{label}{twin} "
                f"(on {m} since {when(m_ct, now)}, checked {hm(at)}).")
    ev["step"] = 2
    soon = ""
    if now.timestamp() - m_ct < 600:
        soon = (f" The deploy usually follows in {APP['deploy_delay']}." if APP["deploy_delay"]
                else " A deploy may still be running; run it again shortly.")
    return (f"On {m} as {short(main_sha)}, not live yet: {name} serves {short(srv)} (checked {hm(at)}), "
            f"which does not contain {what}{label}{twin}.{soon}{fetch_note}")


def by_pr(repo, n, ev):
    slug = gh_slug(repo)
    if not slug:
        return (f"Unknown: no GitHub repo is configured (app.github) or found on origin, so PR #{n} "
                f"cannot be looked up.")
    rc, out, err = run(["gh", "pr", "view", str(n), "--repo", slug, "--json",
                        "number,state,headRefName,headRefOid,mergeCommit,comments,title"], timeout=30)
    if rc != 0:
        return f"Unknown: gh pr view {n} failed ({(err.splitlines() or ['?'])[-1][:80]})."
    d = json.loads(out)
    ev.update(pr=n, pr_state=d["state"], branch=d["headRefName"])
    shipped = [m.group(1) for c in d.get("comments") or [] for m in [APP["shipped"].search(c.get("body") or "")] if m]
    head = d.get("headRefOid")
    what = f"PR #{n} "
    mref = main_ref(repo)
    if shipped:
        ev["shipped_comment"] = shipped[-1]
        main_sha = resolve(repo, shipped[-1])
        if main_sha and mref and is_ancestor(repo, main_sha, mref):
            tip = head if head and resolve(repo, head) else main_sha
            return verdict(repo, tip, what, ev, main_sha=main_sha)
        return (f"Unknown: PR #{n} says it shipped to {APP['main']} as {short(shipped[-1])}, but that sha is not on "
                f"{mref or APP['main']} here (fetch {ev.get('fetch')}).")
    if d["state"] == "OPEN":
        ev["step"] = 1
        tip = resolve(repo, head) if head else None
        subj = f' "{plain(info(repo, tip)[0])}"' if tip else ""
        return f"On a branch, not on {APP['main']}, not live: PR #{n} ({d['headRefName']}{subj}) is open."
    merge = (d.get("mergeCommit") or {}).get("oid")
    if merge and resolve(repo, merge):
        return verdict(repo, merge, what, ev)
    if head and resolve(repo, head) and mref:
        twin = landed_twin(repo, head, mref)
        if twin:
            return verdict(repo, head, what, ev, main_sha=twin)
    ev["step"] = 1
    return f"Not on {APP['main']}, not live: PR #{n} ({d['headRefName']}) was {d['state'].lower()} without reaching {APP['main']}."


def by_words(repo, words, ev):
    """Newest commit whose subject holds every word, on main or any branch (60 days)."""
    toks = [w.lower() for w in words.split() if w]
    mref = main_ref(repo)
    refs = [mref] if mref else []
    rc, out, _ = git(repo, "log", *refs, "--branches", "--remotes=origin", "--since=60.days",
                     "--format=%H%x00%at%x00%s", timeout=40)
    hits = []
    for ln in out.splitlines() if rc == 0 else []:
        h, a, s = ln.split("\x00", 2)
        if all(t in s.lower() for t in toks):
            hits.append((int(a), h, s))
    if not hits:
        return None, 0
    hits.sort(reverse=True)
    # A rebased twin and its branch original share the author time: keep the one on main.
    a, h, s = hits[0]
    for a2, h2, s2 in hits:
        if a2 == a and s2 == s and mref and is_ancestor(repo, h2, mref):
            h = h2
            break
    return h, len({(x[0], x[2]) for x in hits})


# ---------------------------------------------------------------------------- local services

def proc_start(svc):
    """(pid, start epoch) of the service's process, or (None, None)."""
    pid = None
    if svc["label"]:
        rc, out, _ = run(["launchctl", "list", svc["label"]], timeout=10)
        m = re.search(r'"PID"\s*=\s*(\d+)', out) if rc == 0 else None
        pid = int(m.group(1)) if m else None
    elif svc["process"]:
        rc, out, _ = run(["pgrep", "-o", "-f", svc["process"]], timeout=10)
        first = out.split()[0] if rc == 0 and out.split() else ""
        pid = int(first) if first.isdigit() else None
    if not pid:
        return None, None
    rc, out, _ = run(["ps", "-o", "lstart=", "-p", str(pid)], timeout=10, env={**os.environ, "LC_ALL": "C"})
    try:
        # ps prints the start in the machine's local time; a naive datetime reads as local.
        return pid, dt.datetime.strptime(" ".join(out.split()), "%a %b %d %H:%M:%S %Y").timestamp()
    except ValueError:
        return pid, None


def answers(urls):
    for u in urls:
        rc, out, _ = run(["curl", "-s", "-o", "/dev/null", "-m", "5", "-w", "%{http_code}", u], timeout=10)
        if rc == 0 and out.isdigit() and 0 < int(out) < 500:
            return u, int(out)
    return None, None


def touched(repo, sha):
    rc, out, _ = git(repo, "show", "--name-only", "--format=", sha)
    return [p for p in out.splitlines() if p] if rc == 0 else []


def source_files(svc, sha):
    ign = svc["ignore_suffixes"]
    return [p for p in touched(svc["repo"], sha) if p.startswith(svc["paths"]) and not (ign and p.endswith(ign))]


def service_verdict(key, sha, ev):
    svc = SERVICES[key]
    now = dt.datetime.now(TZ)
    repo, rw, m, name = svc["repo"], svc["repo_word"], svc["main"], svc["name"]
    subj, _, ct = info(repo, sha)
    label = f'{short(sha)} "{plain(subj)}"'
    ev.update(service=name, sha=sha, subject=subj, repo=str(repo))
    if not is_ancestor(repo, sha, m):
        ev["step"] = 1
        return f"On a branch of {rw}, not on its {m}, so not in {name}: {label}."
    files = [repo / p for p in source_files(svc, sha)]
    mt = [f.stat().st_mtime for f in files if f.exists()]
    # The change was on disk by the commit time, or by the last write if that came first.
    changed = min(ct, max(mt)) if mt else ct
    art, aw = svc["artifact"], svc["artifact_word"]
    built = art.stat().st_mtime if art and art.exists() else None
    pid, started = proc_start(svc)
    url, code = answers(svc["urls"])
    ev.update(changed=changed, built=built, pid=pid, started=started, http=code, url=url)
    port = f":{svc['port']}" if svc["port"] else (url or "its URL")
    if art is not None and (built is None or built + 1 < changed):
        ev["step"] = 2
        b = f"last {aw} {when(built, now)}" if built else f"no {art.name} found"
        return (f"On {rw} {m} as {label}, not live in {name}: {b}, before this change "
                f"(it needs a rebuild and a restart).")
    after = f", {aw} after it ({when(built, now)})," if built else ","
    if not svc["label"] and not svc["process"]:
        ev["step"] = 2
        return (f"On {rw} {m} as {label}{after} but whether {name} restarted is unproven: no launchd_label or "
                f"process is configured for it.")
    floor = built if built is not None else changed
    if not started or started + 1 < floor:
        ev["step"] = 2
        if not started:
            return f"On {rw} {m} as {label}{after} but not live: no {name} process is running."
        before = f"before that {aw.split()[-1]}" if built else "before this change"
        return f"On {rw} {m} as {label}{after} but not live: its process started {when(started, now)}, {before}."
    if not code:
        ev["step"] = 2
        if not svc["urls"]:
            return (f"Not proven live: {name} restarted after {label} ({when(started, now)}) but no port or URL is "
                    f"configured to check that it answers.")
        return (f"Not live: {name} restarted after {label} ({when(started, now)}) but does not answer on "
                f"{port} (checked {hm(now)}).")
    ev["step"] = 3
    b = f"{aw} {when(built, now)}, " if built else ""
    return (f"Live: {name} restarted after {label} ({b}started {when(started, now)}) and answers on {port} "
            f"(HTTP {code}, checked {hm(now)}).")


def repo_verdict(repo, sha, ev):
    """A commit in a service repo: a service check when it changes one, else on main or not."""
    for k, svc in SERVICES.items():
        if same_repo(svc["repo"], repo) and source_files(svc, sha):
            return service_verdict(k, sha, ev)
    mine = [s for s in SERVICES.values() if same_repo(s["repo"], repo)]
    rw = mine[0]["repo_word"] if mine else str(repo)
    m = mine[0]["main"] if mine else "main"
    names = (" or ".join(s["name"] for s in SERVICES.values()) or "configured service") + " server"
    subj, _, _ = info(repo, sha)
    ev.update(sha=sha, subject=subj, repo=str(repo))
    on_main = is_ancestor(repo, sha, m)
    ev["step"] = 2 if on_main else 1
    if not on_main:
        return f'On a branch of {rw}, not on its {m}: {short(sha)} "{plain(subj)}".'
    return (f'{short(sha)} "{plain(subj)}" is on {rw} {m}. It changes no {names} source, so '
            f"there is no live check: a script runs it on its next start, an app needs its own rebuild.")


# ---------------------------------------------------------------------------- main

def git_top(here):
    rc, top, _ = git(here, "rev-parse", "--show-toplevel")
    return Path(top) if rc == 0 and top else None


def answer(args, ev):
    toks = " ".join(args.target).split()
    target = " ".join(toks)
    first = toks[0].lower() if toks else ""
    if first in SERVICE_WORDS or args.service:
        key = SERVICE_WORDS.get((args.service or first).lower())
        if key not in SERVICES:
            if not SERVICES:
                return f"No local services are configured (services in {CONFIG_PATH or DEFAULT_CONFIG}), so {args.service} has no check."
            return f"Unknown service {args.service}; use {' or '.join(SERVICES)}."
        svc = SERVICES[key]
        rest = toks[1:] if first in SERVICE_WORDS else toks
        if rest:
            sha = resolve(svc["repo"], rest[0])
            if not sha:
                return f"Unknown: {rest[0]} is not a commit in {svc['repo_word']}."
        else:
            spec = ["--", *svc["paths"]] if svc["paths"] != ("",) else []
            rc, out, _ = git(svc["repo"], "log", "-1", "--format=%H", svc["main"], *spec)
            sha = out if rc == 0 and out else None
            if not sha:
                return f"No commit in {svc['repo_word']} touches {svc['name']} source."
        return service_verdict(key, sha, ev)

    here = Path(args.repo).expanduser() if args.repo else Path.cwd()
    if not target:
        top = git_top(here)
        if not top:
            return "Not in a git repo: give a PR number, a branch, a sha or a few words of the commit subject."
        configured = bool(APP["repo"] or APP["github"])
        if not is_app_repo(top):
            if any(same_repo(top, s["repo"]) for s in SERVICES.values()):
                return repo_verdict(top, resolve(top, "HEAD"), ev)
            if configured:
                return (f"{top} is neither {app_word(APP['repo'] or top)} nor a configured service repo; "
                        f"give a PR, branch, sha or words.")
        repo = top
    else:
        repo = APP["repo"] or git_top(here)
        if not repo:
            return ("Not in a git repo and no app repo is configured (app.repo): run it inside the app's repo "
                    "or set app.repo in the config.")
    ev["fetch"] = fetch_app(repo, args.no_fetch)
    ev["repo"] = str(repo)

    if not target:
        rc, br, _ = git(repo, "branch", "--show-current")
        sha = resolve(repo, "HEAD")
        if not sha:
            return f"{repo} has no commits yet, so nothing from it is on {APP['main']} or live."
        dirty = len([x for x in git(repo, "status", "--porcelain")[1].splitlines() if x.strip()])
        note = (f" {dirty} changed file{'s' if dirty > 1 else ''} here {'are' if dirty > 1 else 'is'} not committed, so on no branch.") if dirty else ""
        if br and br != APP["main"] and no_own_commits(repo, br, sha):
            ev["step"] = 0
            return (f"{br} has no commits of its own: its newest commit {short(sha)} is {APP['main']}'s.{note} "
                    f"Nothing from this branch is on {APP['main']} or live.")
        return verdict(repo, sha, "", ev, branch=br if br and br != APP["main"] else None) + note

    m = PR_RE.match(target)
    if m:
        return by_pr(repo, int(m.group(1)), ev)
    if SHA_RE.match(target.lower()):
        sha = resolve(repo, target)
        if sha:
            return verdict(repo, sha, "", ev)
        for other in {str(s["repo"]): s["repo"] for s in SERVICES.values()}.values():
            if same_repo(other, repo):
                continue
            osha = resolve(other, target)
            if osha:
                return repo_verdict(other, osha, ev)
        return (f"Unknown: {target} is not a commit in {app_word(repo)}"
                f"{' or any configured service repo' if SERVICES else ''} (after git fetch {ev['fetch']}).")
    for ref in (f"refs/heads/{target}", f"refs/remotes/origin/{target}"):
        sha = resolve(repo, ref)
        if sha:
            if target != APP["main"] and ref.startswith("refs/heads/") and no_own_commits(repo, target, sha):
                ev["step"] = 0
                return (f"{target} has no commits of its own: its newest commit {short(sha)} is {APP['main']}'s. "
                        f"Nothing from this branch is on {APP['main']} or live.")
            return verdict(repo, sha, f"{APP['main']}'s newest commit " if target == APP["main"] else "", ev,
                           branch=target if target != APP["main"] else None)
    sha, n = by_words(repo, target, ev)
    if sha:
        line = verdict(repo, sha, "", ev)
        return line[:-1] + f" (newest of {n} matching subjects)." if n > 1 and line.endswith(".") else line
    return f'No commit, branch or PR in {app_word(repo)} matches "{target}" (last 60 days, after git fetch {ev["fetch"]}).'


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("target", nargs="*", help="PR number, branch, sha, words of a subject, or a service word [sha]")
    ap.add_argument("--repo", help="take the default target from this repo or worktree instead of the cwd")
    ap.add_argument("--service", help="a configured service key or word")
    ap.add_argument("--config", help="config file (default $LIVE_CONFIG, else ~/.config/neocortex/live.json)")
    ap.add_argument("--no-fetch", action="store_true", help="skip git fetch origin main")
    ap.add_argument("--json", action="store_true", help="print the evidence as JSON")
    a = ap.parse_args()
    ev = {}
    try:
        cfg, path = load_config(a.config)
        setup(cfg, path)
        ev["config"] = str(path) if path else None
        line = answer(a, ev)
    except ConfigError as e:
        line = f"Unknown: {e}."
    except Exception as e:  # noqa: BLE001
        line = f"Unknown: the check failed ({type(e).__name__}: {str(e)[:80]})."
    ev["line"] = line
    print(json.dumps(ev, indent=1, default=str) if a.json else line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
