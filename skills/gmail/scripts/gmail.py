#!/usr/bin/env python3
"""Multi-account Google CLI for Claude Code and Codex: Gmail, Calendar, Drive.

Accounts are short names you pick. List them in ~/.config/gmail/accounts.json, either a
JSON list ["personal", "work"] or an object {"accounts": ["personal", "work"]}. Without that
file the only account is "personal". Each account keeps its own token at
~/.config/gmail/token-<name>.json; the shared OAuth client is ~/.config/gmail/credentials.json.
"""

import warnings
warnings.filterwarnings("ignore")

import argparse
import base64
import json
import sys
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import mimetypes
import os
from pathlib import Path

CONFIG_DIR = Path.home() / ".config" / "gmail"
def _load_accounts():
    """Account names from ~/.config/gmail/accounts.json; ["personal"] when it is missing."""
    f = CONFIG_DIR / "accounts.json"
    try:
        data = json.loads(f.read_text())
        names = data.get("accounts", []) if isinstance(data, dict) else data
        names = [n["name"] if isinstance(n, dict) else str(n) for n in names]
        return [n for n in names if n] or ["personal"]
    except (OSError, ValueError, KeyError, TypeError):
        return ["personal"]


ACCOUNTS = _load_accounts()
SCOPES = [
    "https://mail.google.com/",
    "https://www.googleapis.com/auth/calendar",
    "https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/contacts",
]


def get_creds(account):
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request

    token_file = CONFIG_DIR / f"token-{account}.json"
    creds_file = CONFIG_DIR / "credentials.json"
    creds = None

    if token_file.exists():
        creds = Credentials.from_authorized_user_file(str(token_file), SCOPES)

    if not creds or not creds.valid:
        refreshed = False
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                refreshed = True
            except Exception:
                # Token revoked/expired beyond refresh: fall through to a fresh consent flow.
                creds = None
        if not refreshed:
            # Only launch the interactive browser consent flow from a real
            # terminal. Headless callers (launchd jobs, cron, agents) must
            # fail loudly instead of popping Safari on whoever is at the Mac.
            if not sys.stdin.isatty():
                print(
                    f"ERROR: token for account '{account}' is expired/revoked and "
                    f"needs interactive re-auth. Run from a terminal: "
                    f"python3 {CONFIG_DIR / 'gmail.py'} --account {account} gmail list --max 1",
                    file=sys.stderr,
                )
                sys.exit(3)
            flow = InstalledAppFlow.from_client_secrets_file(str(creds_file), SCOPES)
            creds = flow.run_local_server(port=0)
        token_file.write_text(creds.to_json())

    return creds


# ── Gmail ────────────────────────────────────────────────────────────────────

def gmail_list(svc, args):
    res = svc.users().messages().list(
        userId="me", q=args.query or "", maxResults=args.max
    ).execute()
    msgs = res.get("messages", [])
    out = []
    for m in msgs:
        full = svc.users().messages().get(
            userId="me", id=m["id"], format="metadata",
            metadataHeaders=["Subject", "From", "Date"]
        ).execute()
        h = {x["name"]: x["value"] for x in full["payload"]["headers"]}
        out.append({
            "id": full["id"],
            "thread_id": full["threadId"],
            "subject": h.get("Subject", ""),
            "from": h.get("From", ""),
            "date": h.get("Date", ""),
            "snippet": full.get("snippet", ""),
        })
    print(json.dumps(out, indent=2))


def _walk_attachment_parts(payload, out):
    """Collect attachment parts (filename + attachmentId/data), recursively.

    Marks inline images (Content-Disposition: inline + image/*) so callers can
    skip signature logos and pasted screenshots while keeping real files.
    """
    for part in payload.get("parts") or []:
        filename = part.get("filename") or ""
        body = part.get("body") or {}
        if filename and (body.get("attachmentId") or body.get("data")):
            headers = {x["name"].lower(): x["value"] for x in part.get("headers") or []}
            disposition = headers.get("content-disposition", "").lower()
            mime = part.get("mimeType", "")
            out.append({
                "filename": filename,
                "mime_type": mime,
                "size": body.get("size", 0),
                "attachment_id": body.get("attachmentId", ""),
                "part_data": body.get("data", ""),
                "inline": disposition.startswith("inline") and mime.startswith("image/"),
            })
        if "parts" in part:
            _walk_attachment_parts(part, out)


def gmail_read(svc, args):
    m = svc.users().messages().get(userId="me", id=args.id, format="full").execute()
    h = {x["name"]: x["value"] for x in m["payload"]["headers"]}

    # RFC Message-ID header (case-insensitive lookup), value as-is. Additive
    # field used for proper reply threading (In-Reply-To / References).
    message_id = ""
    for x in m["payload"]["headers"]:
        if x["name"].lower() == "message-id":
            message_id = x["value"]
            break

    def extract_body(payload):
        if "parts" in payload:
            for part in payload["parts"]:
                if part["mimeType"] == "text/plain" and part["body"].get("data"):
                    return base64.urlsafe_b64decode(part["body"]["data"]).decode("utf-8")
            for part in payload["parts"]:
                result = extract_body(part)
                if result:
                    return result
        elif payload["body"].get("data"):
            return base64.urlsafe_b64decode(payload["body"]["data"]).decode("utf-8")
        return ""

    atts = []
    _walk_attachment_parts(m["payload"], atts)

    print(json.dumps({
        "id": m["id"],
        "thread_id": m["threadId"],
        "subject": h.get("Subject", ""),
        "from": h.get("From", ""),
        "to": h.get("To", ""),
        "date": h.get("Date", ""),
        "body": extract_body(m["payload"]),
        "message_id": message_id,
        # Additive: attachment metadata so callers know files exist without a
        # second API round-trip. Download via the `attachments` subcommand.
        "attachments": [
            {"filename": a["filename"], "mime_type": a["mime_type"],
             "size": a["size"], "inline": a["inline"]}
            for a in atts
        ],
    }, indent=2))


def gmail_attachments(svc, args):
    """List or download a message's attachments to --out-dir.

    Skips inline images always, and anything over --max-bytes (0 = no cap).
    Prints one JSON array describing what happened to each part.
    """
    m = svc.users().messages().get(userId="me", id=args.id, format="full").execute()
    atts = []
    _walk_attachment_parts(m["payload"], atts)
    out = []
    for a in atts:
        entry = {"filename": a["filename"], "mime_type": a["mime_type"], "size": a["size"]}
        if a["inline"]:
            entry["skipped"] = "inline image"
            out.append(entry)
            continue
        if args.max_bytes and a["size"] and a["size"] > args.max_bytes:
            entry["skipped"] = f"over size cap ({a['size']} > {args.max_bytes})"
            out.append(entry)
            continue
        if args.list_only:
            out.append(entry)
            continue
        if a["attachment_id"]:
            att = svc.users().messages().attachments().get(
                userId="me", messageId=args.id, id=a["attachment_id"]
            ).execute()
            data = att.get("data", "")
        else:
            data = a["part_data"]
        raw = base64.urlsafe_b64decode(data) if data else b""
        if not raw:
            entry["skipped"] = "empty"
            out.append(entry)
            continue
        os.makedirs(args.out_dir, exist_ok=True)
        safe = os.path.basename(a["filename"]) or "attachment.bin"
        dest = os.path.join(args.out_dir, safe)
        stem, ext = os.path.splitext(dest)
        n = 1
        while os.path.exists(dest):
            dest = f"{stem}-{n}{ext}"
            n += 1
        with open(dest, "wb") as f:
            f.write(raw)
        entry["saved"] = dest
        out.append(entry)
    print(json.dumps(out, indent=2))


def gmail_send(svc, args):
    attachments = getattr(args, "attachment", None) or []
    if attachments:
        msg = MIMEMultipart()
        msg.attach(MIMEText(args.body))
        for path in attachments:
            if not os.path.isfile(path):
                raise FileNotFoundError(f"attachment not found: {path}")
            ctype, _ = mimetypes.guess_type(path)
            maintype, subtype = (ctype or "application/octet-stream").split("/", 1)
            with open(path, "rb") as f:
                part = MIMEBase(maintype, subtype)
                part.set_payload(f.read())
            encoders.encode_base64(part)
            part.add_header(
                "Content-Disposition",
                f'attachment; filename="{os.path.basename(path)}"',
            )
            msg.attach(part)
    else:
        msg = MIMEText(args.body)
    msg["To"] = args.to
    msg["Subject"] = args.subject
    if args.cc:
        msg["Cc"] = args.cc
    if args.reply_to:
        msg["In-Reply-To"] = args.reply_to
        msg["References"] = args.reply_to

    body = {"raw": base64.urlsafe_b64encode(msg.as_bytes()).decode()}
    if args.thread:
        body["threadId"] = args.thread

    result = svc.users().messages().send(userId="me", body=body).execute()
    print(json.dumps({"id": result["id"], "thread_id": result["threadId"]}))


def gmail_search(svc, args):
    res = svc.users().messages().list(
        userId="me", q=args.query, maxResults=args.max
    ).execute()
    msgs = res.get("messages", [])
    out = []
    for m in msgs:
        full = svc.users().messages().get(
            userId="me", id=m["id"], format="metadata",
            metadataHeaders=["Subject", "From", "Date"]
        ).execute()
        h = {x["name"]: x["value"] for x in full["payload"]["headers"]}
        out.append({
            "id": full["id"],
            "thread_id": full["threadId"],
            "subject": h.get("Subject", ""),
            "from": h.get("From", ""),
            "date": h.get("Date", ""),
            "snippet": full.get("snippet", ""),
        })
    print(json.dumps(out, indent=2))


def gmail_labels(svc, args):
    res = svc.users().labels().list(userId="me").execute()
    print(json.dumps(res.get("labels", []), indent=2))


def gmail_trash(svc, args):
    result = svc.users().messages().trash(userId="me", id=args.id).execute()
    print(json.dumps({"id": result["id"]}))


def gmail_mark(svc, args):
    add = ["READ"] if args.action == "read" else ["UNREAD"]
    remove = ["UNREAD"] if args.action == "read" else ["READ"]
    result = svc.users().messages().modify(
        userId="me", id=args.id,
        body={"addLabelIds": add, "removeLabelIds": remove}
    ).execute()
    print(json.dumps({"id": result["id"]}))


# ── Calendar ─────────────────────────────────────────────────────────────────

def calendar_list(svc, args):
    import datetime
    # Window: now .. now + --days by default. `--from` / `--to` (RFC3339
    # instants, e.g. 2026-09-09T05:00:00Z) override either end, so a caller
    # can ask for a whole calendar day including the part already gone (the
    # hub's today strip, 2026-09-09). Nothing else changes for old callers.
    now = getattr(args, "time_from", None) or (datetime.datetime.utcnow().isoformat() + "Z")
    end = getattr(args, "time_to", None) or (
        (datetime.datetime.utcnow() + datetime.timedelta(days=args.days)).isoformat() + "Z"
    )

    # --calendar-id (repeatable or a comma list, 2026-09-29) reads
    # exactly those calendars instead of the account's calendar list, so a
    # calendar the account can read but has not added (a partner's) is
    # reachable without adding it. Without the flag nothing below changes.
    wanted = _calendar_ids(getattr(args, "calendar_id", None))
    if wanted:
        return _calendar_list_ids(svc, args, wanted, now, end)

    cals = svc.calendarList().list().execute().get("items", [])
    all_events = []
    for cal in cals:
        events = svc.events().list(
            calendarId=cal["id"], timeMin=now, timeMax=end,
            singleEvents=True, orderBy="startTime", maxResults=args.max,
        ).execute().get("items", [])
        for e in events:
            all_events.append({
                "id": e["id"],
                "calendar": cal["summary"],
                "calendar_id": cal["id"],
                # False when the calendar is unticked in Google Calendar's sidebar
                "calendar_selected": bool(cal.get("selected", False)),
                "title": e.get("summary", ""),
                "start": e["start"].get("dateTime", e["start"].get("date")),
                "end": e["end"].get("dateTime", e["end"].get("date")),
                "location": e.get("location", ""),
                "description": e.get("description", ""),
                "attendees": [a["email"] for a in e.get("attendees", [])],
                "link": e.get("htmlLink", ""),
                "status": e.get("status", ""),
            })

    all_events.sort(key=lambda x: x["start"])
    print(json.dumps(all_events, indent=2))


def calendar_create(svc, args):
    event = {
        "summary": args.title,
        "start": {"dateTime": args.start, "timeZone": args.tz},
        "end": {"dateTime": args.end, "timeZone": args.tz},
    }
    if getattr(args, "all_day", False):
        event["start"] = {"date": args.start[:10]}
        event["end"] = {"date": args.end[:10]}
    extra = _event_body(args)
    for key in ("reminders", "extendedProperties", "source", "transparency"):
        if key in extra:
            event[key] = extra[key]
    if args.description:
        event["description"] = args.description
    if args.location:
        event["location"] = args.location
    if args.attendees:
        event["attendees"] = [{"email": e} for e in args.attendees.split(",")]

    kwargs = {}
    if getattr(args, "send_updates", None):
        kwargs["sendUpdates"] = args.send_updates
    result = svc.events().insert(calendarId=getattr(args, "calendar_id", None) or "primary", body=event, **kwargs).execute()
    print(json.dumps({"id": result["id"], "link": result.get("htmlLink", "")}))


def calendar_delete(svc, args):
    kwargs = {}
    if getattr(args, "send_updates", None):
        kwargs["sendUpdates"] = args.send_updates
    try:
        svc.events().delete(calendarId=args.calendar_id or "primary", eventId=args.id, **kwargs).execute()
    except Exception as err:
        # --missing-ok: an event that is already gone counts as deleted.
        status = getattr(getattr(err, "resp", None), "status", None)
        if getattr(args, "missing_ok", False) and status in (404, 410):
            print(json.dumps({"deleted": args.id, "already_gone": True}))
            return
        raise
    print(json.dumps({"deleted": args.id}))


def calendar_calendars(svc, args):
    res = svc.calendarList().list().execute()
    print(json.dumps([
        {"id": c["id"], "name": c["summary"], "primary": c.get("primary", False)}
        for c in res.get("items", [])
    ], indent=2))


# ── Calendar: optional flags added 2026-09-29 ────────────────────────────────
# Every flag below is optional. Old callers (no new flag) get the exact output
# and behaviour they had before.

def _calendar_ids(values):
    out = []
    for v in values or []:
        for part in str(v).split(","):
            part = part.strip()
            if part and part not in out:
                out.append(part)
    return out


def _props(values):
    props = {}
    for v in values or []:
        if "=" not in v:
            print(f"ERROR: --prop wants KEY=VALUE, got {v!r}", file=sys.stderr)
            sys.exit(2)
        k, val = v.split("=", 1)
        props[k.strip()] = val
    return props


def _calendar_list_ids(svc, args, wanted, time_min, time_max):
    props = _props(getattr(args, "prop", None))
    all_events = []
    for cal_id in wanted:
        page_token = None
        fetched = 0
        name = cal_id
        while True:
            kwargs = dict(
                calendarId=cal_id, timeMin=time_min, timeMax=time_max,
                singleEvents=True, orderBy="startTime",
                maxResults=min(args.max - fetched, 2500),
            )
            if props:
                kwargs["privateExtendedProperty"] = [f"{k}={v}" for k, v in props.items()]
            if page_token:
                kwargs["pageToken"] = page_token
            res = svc.events().list(**kwargs).execute()
            name = res.get("summary", name) or name
            items = res.get("items", [])
            for e in items:
                me = next((a for a in e.get("attendees", []) if a.get("self")), None)
                all_events.append({
                    "id": e["id"],
                    "calendar": name,
                    "calendar_id": cal_id,
                    "calendar_selected": True,
                    "title": e.get("summary", ""),
                    "start": e["start"].get("dateTime", e["start"].get("date")),
                    "end": e["end"].get("dateTime", e["end"].get("date")),
                    "location": e.get("location", ""),
                    "description": e.get("description", ""),
                    "attendees": [a["email"] for a in e.get("attendees", [])],
                    "link": e.get("htmlLink", ""),
                    "status": e.get("status", ""),
                    # Extra fields, only in --calendar-id mode.
                    "all_day": "date" in e["start"],
                    "visibility": e.get("visibility", "default"),
                    "transparency": e.get("transparency", "opaque"),
                    "declined": bool(me and me.get("responseStatus") == "declined"),
                    "ical_uid": e.get("iCalUID", ""),
                    "updated": e.get("updated", ""),
                    "reminders": e.get("reminders", {}),
                    "props": e.get("extendedProperties", {}).get("private", {}),
                })
            fetched += len(items)
            page_token = res.get("nextPageToken")
            if not page_token or fetched >= args.max:
                break
    all_events.sort(key=lambda x: x["start"])
    print(json.dumps(all_events, indent=2))


def _event_body(args, partial=False):
    """The event fields a create or update sets. Never attendees."""
    body = {}
    if getattr(args, "title", None) is not None:
        body["summary"] = args.title
    all_day = getattr(args, "all_day", False)
    tz = getattr(args, "tz", None)
    for key in ("start", "end"):
        val = getattr(args, key, None)
        if val is None:
            continue
        if all_day:
            body[key] = {"date": val[:10], "dateTime": None, "timeZone": None} if partial else {"date": val[:10]}
        else:
            body[key] = {"dateTime": val, "timeZone": tz or "America/New_York"}
            if partial:
                body[key]["date"] = None
    if getattr(args, "description", None) is not None:
        body["description"] = args.description
    if getattr(args, "location", None) is not None:
        body["location"] = args.location
    reminders = getattr(args, "reminder", None)
    if reminders:
        body["reminders"] = {
            "useDefault": False,
            "overrides": [{"method": "popup", "minutes": int(m)} for m in reminders],
        }
    props = _props(getattr(args, "prop", None))
    if props:
        body["extendedProperties"] = {"private": props}
    if getattr(args, "transparency", None):
        body["transparency"] = args.transparency
    if getattr(args, "source_url", None):
        body["source"] = {"title": getattr(args, "source_title", None) or "Open", "url": args.source_url}
    return body


def calendar_update(svc, args):
    body = _event_body(args, partial=True)
    result = svc.events().patch(
        calendarId=args.calendar_id or "primary", eventId=args.id, body=body,
        sendUpdates=args.send_updates or "none",
    ).execute()
    print(json.dumps({"id": result["id"], "link": result.get("htmlLink", ""), "updated": result.get("updated", "")}))


def calendar_make(svc, args):
    """Find or create an owned secondary calendar by name. Idempotent."""
    page_token = None
    while True:
        res = svc.calendarList().list(pageToken=page_token, minAccessRole="owner").execute()
        for c in res.get("items", []):
            if c.get("summary") == args.name and not c.get("primary", False):
                print(json.dumps({"id": c["id"], "name": c["summary"], "created": False}))
                return
        page_token = res.get("nextPageToken")
        if not page_token:
            break
    body = {"summary": args.name, "timeZone": args.tz}
    if args.description:
        body["description"] = args.description
    cal = svc.calendars().insert(body=body).execute()
    print(json.dumps({"id": cal["id"], "name": cal["summary"], "created": True}))


# ── Drive ─────────────────────────────────────────────────────────────────────

def drive_list(svc, args):
    res = svc.files().list(
        q=args.query or "",
        pageSize=args.max,
        fields="files(id,name,mimeType,modifiedTime,size,parents)",
    ).execute()
    print(json.dumps(res.get("files", []), indent=2))


def drive_read(svc, args):
    import io
    from googleapiclient.http import MediaIoBaseDownload

    meta = svc.files().get(fileId=args.id, fields="id,name,mimeType").execute()
    mime = meta["mimeType"]

    export_map = {
        "application/vnd.google-apps.document": "text/plain",
        "application/vnd.google-apps.spreadsheet": "text/csv",
        "application/vnd.google-apps.presentation": "text/plain",
    }

    if mime in export_map:
        content = svc.files().export(fileId=args.id, mimeType=export_map[mime]).execute()
        print(json.dumps({"id": args.id, "name": meta["name"], "content": content.decode("utf-8")}))
    else:
        buf = io.BytesIO()
        dl = MediaIoBaseDownload(buf, svc.files().get_media(fileId=args.id))
        done = False
        while not done:
            _, done = dl.next_chunk()
        print(json.dumps({"id": args.id, "name": meta["name"],
                          "content": buf.getvalue().decode("utf-8", errors="replace")}))


def drive_search(svc, args):
    q = f"name contains '{args.query}'"
    if args.type:
        q += f" and mimeType = '{args.type}'"
    res = svc.files().list(
        q=q, pageSize=args.max,
        fields="files(id,name,mimeType,modifiedTime)",
    ).execute()
    print(json.dumps(res.get("files", []), indent=2))


# ── Wiring ────────────────────────────────────────────────────────────────────

def main():
    p = argparse.ArgumentParser(description="Multi-account Google CLI")
    p.add_argument("--account", "-a", default=ACCOUNTS[0] if "personal" not in ACCOUNTS else "personal", choices=ACCOUNTS)
    sub = p.add_subparsers(dest="service", required=True)

    # auth
    sub.add_parser("auth")

    # gmail
    gp = sub.add_parser("gmail")
    gs = gp.add_subparsers(dest="cmd", required=True)

    gl = gs.add_parser("list")
    gl.add_argument("--query", "-q", default="")
    gl.add_argument("--max", type=int, default=20)

    gr = gs.add_parser("read")
    gr.add_argument("id")

    ga = gs.add_parser("attachments")
    ga.add_argument("id")
    ga.add_argument("--out-dir", dest="out_dir", default=".")
    ga.add_argument("--max-bytes", dest="max_bytes", type=int, default=0,
                    help="skip attachments larger than this (0 = no cap)")
    ga.add_argument("--list-only", dest="list_only", action="store_true")

    gse = gs.add_parser("send")
    gse.add_argument("--to", required=True)
    gse.add_argument("--subject", required=True)
    gse.add_argument("--body", required=True)
    gse.add_argument("--cc", default=None)
    gse.add_argument("--reply-to", dest="reply_to", default=None)
    gse.add_argument("--thread", default=None)
    gse.add_argument("--attachment", action="append", default=[],
                     help="file path to attach (repeatable)")

    gsr = gs.add_parser("search")
    gsr.add_argument("query")
    gsr.add_argument("--max", type=int, default=20)

    gs.add_parser("labels")

    gtr = gs.add_parser("trash")
    gtr.add_argument("id")

    gmk = gs.add_parser("mark")
    gmk.add_argument("id")
    gmk.add_argument("action", choices=["read", "unread"])

    # calendar
    cp = sub.add_parser("calendar")
    cs = cp.add_subparsers(dest="cmd", required=True)

    cll = cs.add_parser("list")
    cll.add_argument("--days", type=int, default=7)
    cll.add_argument("--max", type=int, default=50)
    cll.add_argument("--from", dest="time_from", default=None,
                     help="window start, RFC3339 instant (default: now)")
    cll.add_argument("--to", dest="time_to", default=None,
                     help="window end, RFC3339 instant (default: now + --days)")
    cll.add_argument("--calendar-id", dest="calendar_id", action="append", default=None,
                     help="read only these calendar ids (repeatable or comma list); "
                          "default: every calendar on the account's list")
    cll.add_argument("--prop", action="append", default=None,
                     help="with --calendar-id: only events with this private property KEY=VALUE")

    clc = cs.add_parser("create")
    clc.add_argument("--title", required=True)
    clc.add_argument("--start", required=True)
    clc.add_argument("--end", required=True)
    clc.add_argument("--tz", default="America/New_York")
    clc.add_argument("--description", default=None)
    clc.add_argument("--location", default=None)
    clc.add_argument("--attendees", default=None)
    clc.add_argument("--calendar-id", dest="calendar_id", default=None,
                     help="write to this calendar (default: primary)")
    clc.add_argument("--send-updates", dest="send_updates", default=None, choices=["all", "externalOnly", "none"])
    clc.add_argument("--all-day", dest="all_day", action="store_true",
                     help="--start and --end are dates; end is exclusive")
    clc.add_argument("--reminder", action="append", default=None,
                     help="popup reminder, minutes before (repeatable)")
    clc.add_argument("--prop", action="append", default=None, help="private property KEY=VALUE (repeatable)")
    clc.add_argument("--source-url", dest="source_url", default=None)
    clc.add_argument("--source-title", dest="source_title", default=None)
    clc.add_argument("--transparency", default=None, choices=["opaque", "transparent"],
                     help="transparent = shows as free, does not block the day")

    clu = cs.add_parser("update")
    clu.add_argument("id")
    clu.add_argument("--calendar-id", dest="calendar_id", default=None)
    clu.add_argument("--title", default=None)
    clu.add_argument("--start", default=None)
    clu.add_argument("--end", default=None)
    clu.add_argument("--tz", default=None)
    clu.add_argument("--all-day", dest="all_day", action="store_true")
    clu.add_argument("--description", default=None)
    clu.add_argument("--location", default=None)
    clu.add_argument("--reminder", action="append", default=None)
    clu.add_argument("--prop", action="append", default=None)
    clu.add_argument("--source-url", dest="source_url", default=None)
    clu.add_argument("--source-title", dest="source_title", default=None)
    clu.add_argument("--transparency", default=None, choices=["opaque", "transparent"])
    clu.add_argument("--send-updates", dest="send_updates", default="none", choices=["all", "externalOnly", "none"])

    clm = cs.add_parser("make", help="find or create an owned secondary calendar by name")
    clm.add_argument("--name", required=True)
    clm.add_argument("--tz", default="America/Chicago")
    clm.add_argument("--description", default=None)

    cld = cs.add_parser("delete")
    cld.add_argument("id")
    cld.add_argument("--calendar-id", dest="calendar_id", default=None)
    cld.add_argument("--send-updates", dest="send_updates", default=None, choices=["all", "externalOnly", "none"])
    cld.add_argument("--missing-ok", dest="missing_ok", action="store_true",
                     help="an event that is already gone counts as deleted")

    cs.add_parser("calendars")

    # drive
    dp = sub.add_parser("drive")
    ds = dp.add_subparsers(dest="cmd", required=True)

    dll = ds.add_parser("list")
    dll.add_argument("--query", "-q", default="")
    dll.add_argument("--max", type=int, default=20)

    dr = ds.add_parser("read")
    dr.add_argument("id")

    dsr = ds.add_parser("search")
    dsr.add_argument("query")
    dsr.add_argument("--type", default=None)
    dsr.add_argument("--max", type=int, default=20)

    args = p.parse_args()
    creds = get_creds(args.account)

    if args.service == "auth":
        print(json.dumps({"status": "authenticated", "account": args.account}))
        return

    from googleapiclient.discovery import build

    if args.service == "gmail":
        svc = build("gmail", "v1", credentials=creds)
        {"list": gmail_list, "read": gmail_read, "send": gmail_send,
         "search": gmail_search, "labels": gmail_labels,
         "trash": gmail_trash, "mark": gmail_mark,
         "attachments": gmail_attachments}[args.cmd](svc, args)

    elif args.service == "calendar":
        svc = build("calendar", "v3", credentials=creds)
        {"list": calendar_list, "create": calendar_create,
         "delete": calendar_delete, "calendars": calendar_calendars,
         "update": calendar_update, "make": calendar_make}[args.cmd](svc, args)

    elif args.service == "drive":
        svc = build("drive", "v3", credentials=creds)
        {"list": drive_list, "read": drive_read, "search": drive_search}[args.cmd](svc, args)


if __name__ == "__main__":
    main()
