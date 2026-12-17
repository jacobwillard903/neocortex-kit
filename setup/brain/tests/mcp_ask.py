"""Ask an MCP server over stdio, one message at a time, the way an agent app does.

  python3 mcp_ask.py '<tool name>' '<arguments as JSON>' -- <server command...>

Prints {"server": <serverInfo>, "tools": [names], "text": <the tool's answer>} and exits 0, or exits 1
with the reason. Used by fake-install.sh to prove the registered brain tool answers.
"""
import json
import select
import subprocess
import sys
import time


def main():
    if "--" not in sys.argv or len(sys.argv) < 5:
        print(__doc__.strip())
        return 2
    tool, args = sys.argv[1], json.loads(sys.argv[2])
    cmd = sys.argv[sys.argv.index("--") + 1:]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    buf = b""

    def send(msg):
        p.stdin.write((json.dumps(msg) + "\n").encode())
        p.stdin.flush()

    def recv(mid, timeout=120):
        nonlocal buf
        end = time.time() + timeout
        while time.time() < end:
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                try:
                    msg = json.loads(line)
                except ValueError:
                    continue
                if msg.get("id") == mid:
                    return msg
            r, _, _ = select.select([p.stdout], [], [], 1)
            if r:
                chunk = p.stdout.read1(65536) if hasattr(p.stdout, "read1") else p.stdout.readline()
                if not chunk:
                    break
                buf += chunk
        raise SystemExit("no answer to message %s" % mid)

    try:
        send({"jsonrpc": "2.0", "id": 1, "method": "initialize",
              "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "fake-install", "version": "1"}}})
        init = recv(1)
        send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        send({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        tools = [t["name"] for t in recv(2)["result"]["tools"]]
        send({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": tool, "arguments": args}})
        res = recv(3)["result"]
        text = "\n".join(c.get("text", "") for c in res.get("content") or [])
        print(json.dumps({"server": init["result"].get("serverInfo"), "tools": tools, "text": text}))
        return 0
    finally:
        try:
            p.stdin.close()
        except OSError:
            pass
        try:
            p.wait(timeout=10)
        except subprocess.TimeoutExpired:
            p.kill()


if __name__ == "__main__":
    sys.exit(main())
