# The scratch-path checks quote a real path (note, 2026-12-31, Aether)

## What was wrong

Three checks in `tests/test_scratch_paths_are_not_the_house.py` typed a real path into a shell command without quotes. On a house under a folder with a space in its name the path split, so they failed on untouched main, and a local merge of main that ran them was refused. CI never saw it, because its path has no space.

## What changes

Those commands quote the path. Tests only; no house code changes.

## What is no longer checked

A bare, unquoted write to the real hooks folder by its full path is no longer exercised here; the relative unquoted case still is. The gate itself is unchanged.

## How we would know it is wrong

One of these three checks failing on a house under a spaced folder, or passing when the gate it controls no longer fires on a write to the real folder.

## Status

Written to carry #977 through the build flow, after the change itself, because the board asked for it. Looked first in `docs/drafts`: no earlier note covers these three checks.
