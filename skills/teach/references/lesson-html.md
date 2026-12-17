# `lesson.html` spec and template

Layer 3. The lesson is the file the student reads after class, on a laptop, tired. Everything here
serves that.

## What the lesson is

A patient re-teaching of the class they just sat through. Not a summary, not an outline, not a
cheat sheet. If they read it top to bottom with their notes next to them, they should understand
every section the professor covered.

## Structure, in order

1. **Header** - class, date, professor, and a one-line "today was about X" in plain English.
2. **The map** - a short numbered list of the sections below, so they can see the shape before
   they start. Three to eight items.
3. **One block per section**, in the order their board notes go. Each block:
   - A heading naming the thing.
   - **What it is** - one plain sentence. No jargon, or jargon glossed immediately.
   - **Why anyone cares** - the reason this exists. Usually the professor said it out loud;
     use his reason, not a generic one.
   - **How it works** - the actual content, slowly, with the math drawn properly.
   - **A worked example** - preferably the professor's own, from the board photos.
   - **From your notes** - a short quote or reproduction of what the student wrote, so they can find
     their place on the page.
4. **Words from today** - a small glossary table of every new term, plain English.
5. **Check yourself** - three or four questions with answers hidden behind `<details>`.
6. **What to do before next class** - reading, problems, anything the professor assigned.

## Tone

- Short sentences. One idea each.
- Second person. "You already know how to multiply numbers. Matrices work the same way, with
  one extra rule."
- Gloss every technical word in parens the first time: "eigenvalue (the number a vector gets
  stretched by)".
- Never condescend. Plain words, full content.
- Use the professor's own analogies where he gave one. He said factoring a matrix is like
  30 = 2 x 3 x 5. Keep that. It is the hook the student will remember.

## Marking where things came from

Three states, three visual treatments:

| Source | Treatment |
|---|---|
| On the board AND in the student's notes | normal text |
| Professor said it, the student did not write it | a `.said-only` callout: "He said this. It is not in your notes." |
| Audio lost it and no photo covers it | a `.gap` callout, plainly stating what is missing |

Never let these blur. The student needs to know what they have and what they are missing.

## Hard technical rules

- **Self-contained.** No CDN, no external fonts, no network. It must open offline forever.
- **No external math library.** KaTeX and MathJax need the network. Matrices are drawn with
  CSS grid, diagrams with inline SVG. Both are below.
- **Never ASCII-art a matrix.** Use the `.matrix` component.
- **Theme aware.** Define light tokens on `:root`, redo them under
  `@media (prefers-color-scheme: dark)`. Give `body` an explicit background.
- **Prints clean.** They may print before an exam.
- **Full document.** Unlike a published Artifact, this is a local file: write the real
  `<!doctype html>`, `<html>`, `<head>`, `<body>`.

## Skeleton

Copy this and fill it. Keep the CSS block as-is; extend it, do not replace it.

```html
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>MATH 301 - Aug 25 - Why we factor matrices</title>
<style>
  :root{
    --bg:#fbfaf8; --panel:#ffffff; --ink:#1c1b19; --muted:#5f5c57;
    --line:#e2ded7; --accent:#2f5d8a; --accent-soft:#eaf1f8;
    --warn:#8a6a2f; --warn-soft:#fbf3e2; --gap:#7a4a4a; --gap-soft:#f8ecec;
    --mono:ui-monospace,SFMono-Regular,"SF Mono",Menlo,Consolas,monospace;
    --sans:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;
  }
  @media (prefers-color-scheme:dark){
    :root{
      --bg:#16181c; --panel:#1d2026; --ink:#e6e4e0; --muted:#9a968f;
      --line:#2e323a; --accent:#7fb0dd; --accent-soft:#1c2a38;
      --warn:#d4ab63; --warn-soft:#2c2618; --gap:#d68f8f; --gap-soft:#2e1e1e;
    }
  }
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--ink);font-family:var(--sans);
       font-size:17px;line-height:1.65;-webkit-font-smoothing:antialiased}
  .wrap{max-width:820px;margin:0 auto;padding:48px 24px 120px}
  header{border-bottom:2px solid var(--line);padding-bottom:20px;margin-bottom:36px}
  header .course{font:600 13px/1 var(--mono);letter-spacing:.08em;color:var(--muted);
                 text-transform:uppercase}
  header h1{font-size:32px;line-height:1.2;margin:10px 0 8px;font-weight:650}
  header .sub{color:var(--muted);font-size:15px;margin:0}
  h2{font-size:24px;margin:52px 0 6px;font-weight:650;scroll-margin-top:20px}
  h2 .num{color:var(--muted);font-family:var(--mono);font-size:18px;margin-right:10px}
  h3{font-size:15px;margin:26px 0 6px;font-weight:650;color:var(--muted);
     text-transform:uppercase;letter-spacing:.05em}
  p{margin:0 0 14px}
  .lede{font-size:19px;color:var(--ink)}
  .map{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:20px 24px}
  .map ol{margin:0;padding-left:22px} .map li{margin:5px 0}
  .note{border-left:3px solid var(--accent);background:var(--accent-soft);
        padding:14px 18px;border-radius:0 8px 8px 0;margin:18px 0}
  .said-only{border-left:3px solid var(--warn);background:var(--warn-soft);
             padding:14px 18px;border-radius:0 8px 8px 0;margin:18px 0}
  .gap{border-left:3px solid var(--gap);background:var(--gap-soft);
       padding:14px 18px;border-radius:0 8px 8px 0;margin:18px 0}
  .note b,.said-only b,.gap b{display:block;font-size:12px;letter-spacing:.07em;
       text-transform:uppercase;margin-bottom:6px;font-family:var(--mono)}
  .said-only b{color:var(--warn)} .gap b{color:var(--gap)} .note b{color:var(--accent)}
  .yours{background:var(--panel);border:1px dashed var(--line);border-radius:8px;
         padding:14px 18px;margin:18px 0;font-family:var(--mono);font-size:14px}
  .yours b{display:block;font-size:11px;letter-spacing:.07em;text-transform:uppercase;
           color:var(--muted);margin-bottom:8px}
  /* --- math --- */
  .eq{display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:12px;
      margin:26px 0;font-family:var(--mono);font-size:17px;overflow-x:auto;padding:4px 0}
  .eq .op{font-size:20px;color:var(--muted)}
  .matrix{display:inline-flex;align-items:stretch;gap:4px;vertical-align:middle}
  .matrix::before,.matrix::after{content:"";width:8px;border:2px solid currentColor;
      border-radius:2px}
  .matrix::before{border-right:0}
  .matrix::after{border-left:0}
  .matrix .cells{display:grid;gap:6px 16px;padding:8px 6px;text-align:center;
      font-family:var(--mono);font-size:16px;justify-items:center;align-items:center}
  .vec .cells{grid-template-columns:1fr}
  .lbl{font-family:var(--mono);font-size:15px;color:var(--muted)}
  sub,sup{font-size:.72em}
  table{border-collapse:collapse;width:100%;margin:20px 0;font-size:15px;display:block;
        overflow-x:auto}
  th,td{border:1px solid var(--line);padding:9px 12px;text-align:left;vertical-align:top}
  th{background:var(--panel);font-weight:650;font-size:13px;text-transform:uppercase;
     letter-spacing:.04em;color:var(--muted)}
  figure{margin:28px 0;text-align:center}
  figure svg{max-width:100%;height:auto}
  figcaption{color:var(--muted);font-size:14px;margin-top:10px}
  details{background:var(--panel);border:1px solid var(--line);border-radius:8px;
          padding:14px 18px;margin:12px 0}
  details summary{cursor:pointer;font-weight:600}
  details[open] summary{margin-bottom:10px;border-bottom:1px solid var(--line);
          padding-bottom:10px}
  @media print{
    body{background:#fff;color:#000;font-size:12pt}
    .wrap{max-width:none;padding:0}
    details{page-break-inside:avoid} details[open] summary{border-color:#ccc}
    h2{page-break-after:avoid}
  }
</style>
</head>
<body>
<div class="wrap">

<header>
  <div class="course">MATH 301 &middot; Linear Algebra &middot; Prof. Rivera</div>
  <h1>Why we factor matrices</h1>
  <p class="sub">Tuesday, August 25, 2026 &middot; Lecture 1 &middot; Science Center 216</p>
</header>

<p class="lede">Today was one long argument for one idea: hard math problems get easy when you
break a matrix into pieces. Everything else was an example of that.</p>

<div class="map">
  <b>What we cover</b>
  <ol>
    <li>The whole goal: make hard problems linear</li>
    <li>Systems of equations, rewritten as one matrix</li>
    <li>Factoring: A = PDP<sup>-1</sup></li>
  </ol>
</div>

<h2><span class="num">1</span>The goal of the class</h2>
<h3>What it is</h3>
<p>...</p>
<h3>Why anyone cares</h3>
<p>...</p>
<h3>How it works</h3>
<p>...</p>

<div class="yours">
  <b>From your notes</b>
  ...
</div>

</div>
</body>
</html>
```

## Component: a matrix

```html
<div class="matrix">
  <div class="cells" style="grid-template-columns:repeat(3,auto)">
    <span>1</span><span>2</span><span>3</span>
    <span>4</span><span>5</span><span>6</span>
    <span>7</span><span>8</span><span>9</span>
  </div>
</div>
```

Set `grid-template-columns:repeat(N,auto)` to the column count. For a column vector add the
`vec` class and use one column. Entries can hold `<sub>` and `<sup>` freely.

## Component: an equation line

```html
<div class="eq">
  <span class="lbl">A</span>
  <span class="op">=</span>
  <div class="matrix"><div class="cells" style="grid-template-columns:repeat(2,auto)">
    <span>a<sub>11</sub></span><span>a<sub>12</sub></span>
    <span>a<sub>21</sub></span><span>a<sub>22</sub></span>
  </div></div>
</div>
```

## Component: an arrow diagram

Inline SVG. Use `currentColor` on strokes and text so it survives both themes. Never hardcode
black or white.

```html
<figure>
<svg viewBox="0 0 420 200" role="img" aria-label="V maps to W directly, or the long way through X and Y">
  <defs>
    <marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7"
            orient="auto-start-reverse">
      <path d="M0,0 L10,5 L0,10 z" fill="currentColor"/>
    </marker>
  </defs>
  <g fill="currentColor" font-family="ui-monospace,monospace" font-size="20"
     text-anchor="middle" stroke="none">
    <text x="40"  y="45">V</text>
    <text x="380" y="45">W</text>
    <text x="140" y="180">X</text>
    <text x="280" y="180">Y</text>
  </g>
  <g stroke="currentColor" stroke-width="1.6" fill="none" marker-end="url(#ar)">
    <line x1="62"  y1="38"  x2="358" y2="38"/>
    <line x1="45"  y1="62"  x2="128" y2="158"/>
    <line x1="160" y1="172" x2="258" y2="172"/>
    <line x1="292" y1="158" x2="375" y2="62"/>
  </g>
  <g fill="currentColor" font-family="ui-monospace,monospace" font-size="14"
     text-anchor="middle" stroke="none">
    <text x="210" y="28">T</text>
    <text x="72"  y="115">T1</text>
    <text x="210" y="192">T2</text>
    <text x="352" y="115">T3</text>
  </g>
</svg>
<figcaption>Both paths land in the same place. That is what the little circle in the middle means.</figcaption>
</figure>
```

## Component: check yourself

```html
<h2>Check yourself</h2>
<details>
  <summary>1. Why would anyone want to write A as PDP<sup>-1</sup>?</summary>
  <p>Because D is nearly all zeros...</p>
</details>
```

## Naming

The file is always `lesson.html` inside the dated lecture folder. The `<title>` is
`<COURSE> - <Mon DD> - <topic>` so a browser tab full of them is readable.
