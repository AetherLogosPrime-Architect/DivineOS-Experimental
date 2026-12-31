# The biggest gate keeps only its current notes (draft, 2026-12-21, Aether)

Status: written to carry PR #850 through the build flow. The change itself was made on 2026-09-20 and signed by Aletheia at `5f882d9ce`; this note and a test were missing, and the board said so.

## What Dad said

2026-09-20: the code keeps only the current note, the journaling is archived and linked, and nothing is lost.

## What changed

`src/divineos/hooks/pre_tool_use_gate.py` carried about 1,340 lines of notes (docstrings and comment runs) around 940 lines of code, mostly the history of how each check got narrower after someone found a way round it. 91 note blocks were condensed to their current meaning: the reason, the exploit shapes that must stay blocked, the invariants. The file went from 2,576 to 1,835 lines. No code changed.

## How "no code changed" was shown

A script in my workbench compares the syntax tree of the file before and after with every docstring blanked, and refuses to write if they differ at all. Comments are not in the tree, so the comparison covers every executable character. The gate's own tests (595 of them) pass on the result.

## What was missing, and what this adds

The board's dry run named three gaps: no design note on the branch (this file), no test touched, and a walk that predated the last commit. The test is the lasting piece. The problem the PR fixes will grow back the same way it grew: each new exploit shape adds a paragraph and none is ever removed. So the test pins a ceiling on how much of the gate file is notes: docstring lines plus comment lines may not exceed 40 percent of the file. Today it is 34 percent (it was 52 percent before). It fails loudly with the measured share when a change pushes past it, so the person adding the next paragraph is told to condense an older one in the same change.

## What this does not claim

A ratio is a blunt measure: a short file would pass with unhelpful notes, and a note can be long and still current. The ceiling does not judge whether a note is good; it only stops the quiet growth. It is one test over one file, not a rule for every file.

## Falsifier

If the notes share of this file is above 40 percent at any later commit and the test still passes, the test is wrong. If it fails on a change that added only code, the measure is wrong and the ceiling should move, with the reason written here.
