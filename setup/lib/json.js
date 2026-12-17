// A tiny JSON tool for the setup scripts. It runs on every Mac with no install
// (JavaScript for Automation, the engine behind `osascript -l JavaScript`), so the
// setup can keep its state file before any other tool exists.
//
//   json.js get  <file> <path>          print the value at path (strings raw); exit 1 if missing
//   json.js set  <file> <path> <json>   write a JSON value at path, making parent objects
//   json.js del  <file> <path>          remove the value at path
//   json.js eval <expr> [args...]       evaluate expr with d = the JSON in the file
//                                       $NC_JSON_FILE (else $NC_JSON), a = [args];
//                                       print the result (strings raw)
//
// A path is dot separated (steps.tools.state). The file is written atomically.
// Input for eval comes from a file or the environment, never from argv, so a
// response that carries a token never shows up in a process list.
ObjC.import("Foundation");
ObjC.import("stdlib");

function readText(path) {
  const s = $.NSString.stringWithContentsOfFileEncodingError(path, $.NSUTF8StringEncoding, null);
  return s.isNil() ? null : ObjC.unwrap(s);
}

function readJson(path) {
  const t = readText(path);
  if (t === null || t.trim() === "") return {};
  return JSON.parse(t);
}

function writeJson(path, d) {
  const dir = ObjC.unwrap($(path).stringByDeletingLastPathComponent);
  $.NSFileManager.defaultManager.createDirectoryAtPathWithIntermediateDirectoriesAttributesError(dir, true, $(), null);
  const ok = $(JSON.stringify(d, null, 2) + "\n").writeToFileAtomicallyEncodingError(path, true, $.NSUTF8StringEncoding, null);
  if (!ok) throw new Error("could not write " + path);
}

function walk(d, path) {
  let cur = d;
  for (const k of path.split(".")) {
    if (cur === null || typeof cur !== "object" || !(k in cur)) return undefined;
    cur = cur[k];
  }
  return cur;
}

function show(v) {
  if (v === undefined || v === null) return undefined;
  return typeof v === "string" ? v : JSON.stringify(v);
}

function env(name) {
  const v = $.NSProcessInfo.processInfo.environment.objectForKey(name);
  return v.isNil() ? null : ObjC.unwrap(v);
}

function run(argv) {
  const cmd = argv[0];
  if (cmd === "get") {
    const v = show(walk(readJson(argv[1]), argv[2]));
    if (v === undefined) $.exit(1);
    return v;
  }
  if (cmd === "set") {
    const d = readJson(argv[1]);
    const keys = argv[2].split(".");
    let cur = d;
    for (const k of keys.slice(0, -1)) {
      if (cur[k] === null || typeof cur[k] !== "object") cur[k] = {};
      cur = cur[k];
    }
    cur[keys[keys.length - 1]] = JSON.parse(argv[3]);
    writeJson(argv[1], d);
    return undefined;
  }
  if (cmd === "del") {
    const d = readJson(argv[1]);
    const keys = argv[2].split(".");
    const parent = keys.length > 1 ? walk(d, keys.slice(0, -1).join(".")) : d;
    if (parent && typeof parent === "object") delete parent[keys[keys.length - 1]];
    writeJson(argv[1], d);
    return undefined;
  }
  if (cmd === "eval") {
    const file = env("NC_JSON_FILE");
    const raw = file ? readText(file) : env("NC_JSON");
    const d = raw && raw.trim() ? JSON.parse(raw) : null;
    const a = argv.slice(2);
    const v = show(new Function("d", "a", "return (" + argv[1] + ");")(d, a));
    if (v === undefined) $.exit(1);
    return v;
  }
  throw new Error("json.js: unknown command " + cmd);
}
