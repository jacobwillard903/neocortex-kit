"""Folder backup: a daily copy of your NeoCortex folder in a private repository on your own GitHub.

Your whole brain (every note, rule and plan) sits on one Mac. This keeps a copy off it. Each day the
job takes a snapshot of the folder and pushes it to <your GitHub name>/neocortex-backup, a PRIVATE
repository that only you can see. Your own git history, branches and staged files are never touched:
the snapshot is built in a separate index and kept on its own ref (refs/neocortex/backup), so it is
pushed as that repository's main branch without changing anything you do in the folder.

Never copied: secrets (.env files, keys, certificates, files named like credentials or secrets), raw
chat notes (_harvest), the built brain (graphify-out, rebuilt from the notes), node_modules, and any
file over 50 MB. A file whose new lines look like a password or a key is held back (the last copy of it
stays) and named in the log, until it no longer does.

  backup.sh --setup            make the private repository on your GitHub and push the first copy
  backup.sh --run              push today's copy (only when something changed)
  backup.sh --daily on|off|status [--at 03:30]   the daily job
  backup.sh --check            is GitHub signed in, and where the copy goes

Needs the GitHub command line signed in to your account (gh). Never asks for a token: the sign-in
happens on GitHub's own page. Log: ~/.neocortex/logs/backup.log. Sends nothing to anyone.
Tests: NEOCORTEX_BACKUP_REMOTE (a git URL to push to instead of GitHub), NEOCORTEX_GH (the gh program),
NEOCORTEX_NO_LAUNCHD=1, NEOCORTEX_BACKUP_LABEL.
"""
import argparse
import os
import platform
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SETUP = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(SETUP, "brain"))
import paths  # noqa: E402

CONF = os.path.join(paths.NC_HOME, "backup.json")
LOG = os.path.join(paths.LOGS, "backup.log")
DEFAULT_LABEL = "com.neocortex.backup"
LABEL = os.environ.get("NEOCORTEX_BACKUP_LABEL") or DEFAULT_LABEL
PLIST = os.path.join(paths.HOME, "Library", "LaunchAgents", LABEL + ".plist")
CRON_TAG = "# neocortex-backup" + ("" if LABEL == DEFAULT_LABEL else ":" + LABEL)
BACKUP_SH = os.path.join(SETUP, "backup.sh")
SCANNER = os.path.join(SETUP, "brain", "secret-scan.pl")
REF = "refs/neocortex/backup"
REPO_NAME = "neocortex-backup"
DEFAULT_AT = "03:30"
MAX_BYTES = 50 * 1024 * 1024
BEGIN = "# >>> neocortex backup: never copied (managed) >>>"
END = "# <<< neocortex backup (managed) <<<"
EXCLUDE = [
    "_harvest/", "graphify-out/", "node_modules/", ".DS_Store",
    ".env", ".env.*", "*.env", "*.pem", "*.key", "*.p12", "*.pfx", "*.keychain", "*.keychain-db",
    "id_rsa*", "id_ed25519*", "id_ecdsa*", "*credentials*.json", "*secret*.json", "secrets/", ".secrets/",
    "*.kdbx", "*.ovpn",
]


def log(msg):
    os.makedirs(paths.LOGS, exist_ok=True)
    with open(LOG, "a") as f:
        f.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg))


def conf():
    return paths.read_json(CONF, {}) or {}


def folder():
    return conf().get("folder") or paths.estate()


def git(args, cwd, env=None, check=True, inp=None):
    e = dict(os.environ)
    e.update(env or {})
    p = subprocess.run(["git"] + args, cwd=cwd, env=e, input=inp, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, universal_newlines=True)
    if check and p.returncode != 0:
        raise RuntimeError("git %s: %s" % (args[0], (p.stderr or p.stdout).strip()[:300]))
    return p


def gh_path():
    g = os.environ.get("NEOCORTEX_GH")
    if g:
        return g if os.path.isfile(g) and os.access(g, os.X_OK) else None
    for d in [os.path.join(paths.HOME, ".local", "bin"), "/opt/homebrew/bin", "/usr/local/bin"] + \
            os.environ.get("PATH", "").split(os.pathsep):
        p = os.path.join(d, "gh")
        if os.path.isfile(p) and os.access(p, os.X_OK):
            return p
    return None


def gh(args, check=False):
    g = gh_path()
    if not g:
        return None
    return subprocess.run([g] + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True,
                          check=check)


def github_login():
    """Your GitHub name when gh is signed in, else None."""
    p = gh(["api", "user", "--jq", ".login"])
    if p is None or p.returncode != 0:
        return None
    return p.stdout.strip() or None


def remote_url():
    r = os.environ.get("NEOCORTEX_BACKUP_REMOTE")
    if r:
        return r
    repo = conf().get("repo")
    return "https://github.com/%s.git" % repo if repo else None


def write_excludes(f):
    """The never-copied list, as a managed block in the folder's own .git/info/exclude (local, never shared)."""
    path = os.path.join(f, ".git", "info", "exclude")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        text = open(path).read()
    except OSError:
        text = ""
    text = re.sub(r"\n?%s\n.*?%s\n?" % (re.escape(BEGIN), re.escape(END)), "\n", text, flags=re.S).rstrip("\n")
    block = "%s\n%s\n%s\n" % (BEGIN, "\n".join(EXCLUDE), END)
    new = (text + "\n\n" if text.strip() else "") + block
    if new != (open(path).read() if os.path.exists(path) else None):
        with open(path, "w") as fh:
            fh.write(new)


def snapshot(f):
    """Build today's snapshot on REF. Returns (commit or None when nothing changed, held files)."""
    if not os.path.isdir(os.path.join(f, ".git")):
        git(["init", "-q"], f)
    write_excludes(f)
    last = git(["rev-parse", "-q", "--verify", REF + "^{commit}"], f, check=False).stdout.strip() or None
    fd, idx = tempfile.mkstemp(prefix="neocortex-backup-index.")
    os.close(fd)
    os.remove(idx)
    env = {"GIT_INDEX_FILE": idx}
    held = []
    try:
        if last:
            git(["read-tree", last], f, env)
        git(["add", "-A", "--", "."], f, env)
        # Too big for GitHub: hold back.
        listing = git(["ls-files", "-s", "-z"], f, env).stdout.split("\0")
        objs = [(l.split("\t", 1)[1], l.split()[1]) for l in listing if "\t" in l]
        if objs:
            sizes = git(["cat-file", "--batch-check=%(objectsize)"], f, env,
                        inp="\n".join(o for _, o in objs) + "\n").stdout.split()
            for (name, _), size in zip(objs, sizes):
                if size.isdigit() and int(size) > MAX_BYTES:
                    held.append((name, "over 50 MB"))
        # New lines that look like a password or a key: hold the file back.
        if os.path.exists(SCANNER):
            diff = git(["diff", "--cached", "-U0", "--no-color", "--no-ext-diff"] + ([last] if last else
                       ["4b825dc642cb6eb9a060e54bf8d69288fbee4904"]), f, env).stdout
            p = subprocess.run(["/usr/bin/perl", SCANNER, "--diff", "--tsv"], input=diff,
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True)
            for line in p.stdout.splitlines():
                name = line.split("\t", 1)[0].strip()
                if name and name not in [h[0] for h in held]:
                    held.append((name, "looks like it holds a password or a key"))
        for name, _ in held:
            if last:
                git(["reset", "-q", last, "--", name], f, env, check=False)
            else:
                git(["rm", "-q", "--cached", "--ignore-unmatch", "--", name], f, env, check=False)
        tree = git(["write-tree"], f, env).stdout.strip()
        if last and git(["rev-parse", last + "^{tree}"], f).stdout.strip() == tree:
            return None, held
        stamp = time.strftime("%Y-%m-%d %H:%M")
        cenv = {"GIT_AUTHOR_NAME": "NeoCortex backup", "GIT_AUTHOR_EMAIL": "backup@neocortex.invalid",
                "GIT_COMMITTER_NAME": "NeoCortex backup", "GIT_COMMITTER_EMAIL": "backup@neocortex.invalid"}
        args = ["commit-tree", tree, "-m", "folder backup %s" % stamp] + (["-p", last] if last else [])
        commit = git(args, f, cenv).stdout.strip()
        git(["update-ref", REF, commit] + ([last] if last else []), f)
        return commit, held
    finally:
        for x in (idx, idx + ".lock"):
            try:
                os.remove(x)
            except OSError:
                pass


def push(f):
    url = remote_url()
    if not url:
        raise RuntimeError("no backup repository is set; run backup.sh --setup")
    cmd = ["push", "-q", url, "+%s:refs/heads/main" % REF]
    pre = []
    g = gh_path()
    if url.startswith("https://github.com/") and g:
        # GitHub's own sign-in through gh, for this one push; your git settings stay as they are.
        pre = ["-c", "credential.helper=", "-c", "credential.helper=!%s auth git-credential" % g]
    git(pre + cmd, f, {"GIT_TERMINAL_PROMPT": "0"})


def do_run():
    f = folder()
    if not os.path.isdir(f):
        print("There is no NeoCortex folder at %s; nothing to back up." % f)
        return 2
    try:
        commit, held = snapshot(f)
        for name, why in held:
            log("held back %s (%s)" % (name, why))
        if commit is None:
            head = git(["rev-parse", "-q", "--verify", REF], f, check=False).stdout.strip()
            if head and conf().get("pushed") != head:   # the last push did not go through: try again
                commit = head
            else:
                log("no changes since the last copy")
                print("Nothing changed since the last copy.")
                return 0
        push(f)
        c = conf()
        c.update({"pushed": commit, "last": time.strftime("%Y-%m-%dT%H:%M:%S")})
        paths.write_json(CONF, c)
        log("pushed %s%s" % (commit[:10], " (held back %d file(s))" % len(held) if held else ""))
        print("Backed up your folder%s." % (" (%d file(s) held back, see %s)" % (len(held), LOG) if held else ""))
        return 0
    except Exception as e:  # noqa: BLE001
        log("failed: %s" % e)
        print("The backup did not go through: %s" % e)
        return 1


def do_setup():
    f = folder()
    if not os.path.isdir(f):
        print("There is no NeoCortex folder at %s, so there is nothing to back up yet." % f)
        return 2
    c = conf()
    c["folder"] = f
    if not os.environ.get("NEOCORTEX_BACKUP_REMOTE"):
        if not gh_path():
            print("GitHub is not set up on this Mac (no gh), so the backup was not turned on.")
            return 4
        login = github_login()
        if not login:
            print("GitHub is not signed in on this Mac, so the backup was not turned on.")
            return 4
        repo = "%s/%s" % (login, REPO_NAME)
        v = gh(["repo", "view", repo, "--json", "visibility", "--jq", ".visibility"])
        if v.returncode == 0:
            if v.stdout.strip().upper() != "PRIVATE":
                print("%s exists on GitHub and is not private, so nothing was pushed to it." % repo)
                return 1
        else:
            mk = gh(["repo", "create", repo, "--private", "--description", "Daily backup of my NeoCortex folder"])
            if mk.returncode != 0:
                print("Could not make the private repository %s: %s" % (repo, (mk.stderr or mk.stdout).strip()[:200]))
                return 1
        c["repo"] = repo
    paths.write_json(CONF, c)
    rc = do_run()
    if rc == 0:
        print("Your folder is copied to %s (private)." % (c.get("repo") or remote_url()))
    return rc


def job_is_on():
    if platform.system() == "Darwin":
        return os.path.exists(PLIST)
    p = subprocess.run(["crontab", "-l"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True)
    return any(l.rstrip().endswith(CRON_TAG) for l in p.stdout.splitlines())


def _q(s):
    return "'" + s.replace("'", "'\\''") + "'"


def _cron(line):
    p = subprocess.run(["crontab", "-l"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True)
    keep = [l for l in p.stdout.splitlines() if not l.rstrip().endswith(CRON_TAG)]
    if line:
        keep.append(line)
    subprocess.run(["crontab", "-"], input="\n".join(keep) + "\n", universal_newlines=True, check=True)


def do_daily(mode, at=None):
    c = conf()
    if mode == "status":
        print("on, every day at %s, to %s" % (c.get("at", DEFAULT_AT), c.get("repo") or "?") if job_is_on() else "off")
        if c.get("last"):
            print("last copy: " + c["last"])
        return 0
    uid = os.getuid()
    darwin = platform.system() == "Darwin"
    if darwin and not os.environ.get("NEOCORTEX_NO_LAUNCHD"):
        subprocess.run(["/bin/launchctl", "bootout", "gui/%d/%s" % (uid, LABEL)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if mode == "off":
        if darwin:
            if os.path.exists(PLIST):
                os.remove(PLIST)
        elif not os.environ.get("NEOCORTEX_NO_LAUNCHD"):
            _cron(None)
        if os.path.exists(CONF):   # a "no" before any backup leaves nothing behind
            c["daily"] = False
            paths.write_json(CONF, c)
        print("The daily backup is off. The copy already on GitHub stays there.")
        return 0
    at = at or c.get("at") or DEFAULT_AT
    try:
        hour, minute = [int(x) for x in at.split(":")]
        assert 0 <= hour < 24 and 0 <= minute < 60
    except (ValueError, AssertionError):
        print("--at takes a time like 03:30")
        return 2
    c.update({"daily": True, "at": "%02d:%02d" % (hour, minute)})
    paths.write_json(CONF, c)
    os.makedirs(paths.LOGS, exist_ok=True)
    env = {"PATH": os.pathsep.join([os.path.join(paths.HOME, ".local", "bin"), "/opt/homebrew/bin", "/usr/local/bin",
                                    "/usr/bin", "/bin", "/usr/sbin", "/sbin"]),
           "HOME": paths.HOME, "NEOCORTEX_HOME": paths.NC_HOME}
    if LABEL != DEFAULT_LABEL:
        env["NEOCORTEX_BACKUP_LABEL"] = LABEL
    if darwin:
        os.makedirs(os.path.dirname(PLIST), exist_ok=True)
        with open(PLIST, "wb") as fh:
            plistlib.dump({"Label": LABEL, "ProgramArguments": ["/bin/bash", BACKUP_SH, "--run"],
                           "EnvironmentVariables": env, "StartCalendarInterval": {"Hour": hour, "Minute": minute},
                           "RunAtLoad": False, "StandardOutPath": os.path.join(paths.LOGS, "backup-launchd.log"),
                           "StandardErrorPath": os.path.join(paths.LOGS, "backup-launchd.log")}, fh)
        if not os.environ.get("NEOCORTEX_NO_LAUNCHD"):
            p = subprocess.run(["/bin/launchctl", "bootstrap", "gui/%d" % uid, PLIST],
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
            if p.returncode != 0:
                print("The daily job could not be loaded: %s" % p.stdout.strip()[:200])
                return 1
    elif not os.environ.get("NEOCORTEX_NO_LAUNCHD"):
        envs = " ".join("%s=%s" % (k, _q(v)) for k, v in env.items())
        _cron("%d %d * * * %s /bin/bash %s --run >/dev/null 2>&1 %s" % (minute, hour, envs, _q(BACKUP_SH), CRON_TAG))
    print("The daily backup is on: every day at %d:%02d, only when something changed." % (hour, minute))
    return 0


def do_check():
    c = conf()
    g = gh_path()
    login = github_login() if g else None
    print("GitHub: %s" % ("signed in as " + login if login else "gh is installed but not signed in" if g else "gh is not installed"))
    print("copy goes to: %s" % (c.get("repo") or os.environ.get("NEOCORTEX_BACKUP_REMOTE") or "not set up"))
    print("daily job: %s" % ("on" if job_is_on() else "off"))
    return 0 if login or os.environ.get("NEOCORTEX_BACKUP_REMOTE") else 1


def main():
    ap = argparse.ArgumentParser(prog="backup.sh", description="A daily copy of your folder on your own GitHub.")
    ap.add_argument("--setup", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--daily", choices=["on", "off", "status"])
    ap.add_argument("--at")
    a = ap.parse_args()
    if a.daily:
        return do_daily(a.daily, a.at)
    if a.setup:
        return do_setup()
    if a.run:
        return do_run()
    if a.check:
        return do_check()
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
