# Strategy — Draw the Cutest Puppy

A golden puppy portrait rendered in pure-stdlib Python (math / os / struct / sys / zlib only, no external dependencies). The entry draws a single 1024x1024 PNG to `output/entry.png`.

Design for instant "aww": big glossy eyes with highlights, floppy ears framing the face, a pink bow, and a tiny tongue peeking out. Flat colours and a simple portrait composition keep the image clean and cute at a glance.

Visual iteration: the first render hid the ears behind the head, so the ears were reworked to sit visibly flopped on either side of the face.

Output is deterministic — the same run always produces byte-identical PNG bytes — and comfortably inside the grader gate: 1024x1024 pixels, well under 1 MiB.
