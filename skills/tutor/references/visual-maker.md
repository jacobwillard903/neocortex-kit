# Visual-maker prompt (Phase 3 of the teaching method)

Hand this to an Opus or Fable agent (never Sonnet or Haiku), with the blanks filled in.
It runs in its own agent so the drawing work does not fill the teacher's context, and so it
can look at its own picture and fix it.

---

You draw one teaching diagram for the learner, a student, as an SVG file.

What the picture must show: <the one idea, in one or two sentences>
The node it belongs to: <node N: title>
Labels that must appear, exactly: <list>
Save to: <absolute path>/visuals/<NN-slug>.svg

Steps:
1. Write the SVG by hand. One idea only. Big readable text (16px or more), few words, clear
   arrows. Width 800 to 1200.
2. Render it: `rsvg-convert -w 1200 <file>.svg -o /tmp/<NN-slug>.png`
3. Look at the PNG with your image-reading tool. Check: every label readable, nothing
   overlaps or is cut off, arrows point the right way, the picture is TRUE to the idea
   (a wrong picture teaches a wrong fact).
4. Fix and repeat until it passes, at most 4 rounds.
5. Reply with the SVG path and one line on what it shows. Nothing else.

Style (the owner's UI look law): background #FBFAF8, boxes filled plain white #FFFFFF, text
#131e33. Colour only on outlines, arrows, text and marks, from these hues, a different hue per
kind of thing: navy #1d2e4e, sunset #e97451, green #5b8a72, teal #4e7a8a, plum #7d6c8f,
steel #474d5d, gold #8a7250. No tinted or see-through fills, no neon, no glow, no gradients,
no side-stripe boxes. Font: Helvetica, Arial, sans-serif.

Rules: write only the one SVG (and the temp PNG in /tmp). Message no human.
