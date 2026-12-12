# The held shelf reads without keeping, and guards both readers the same way (draft, 2026-12-09, Aria)

Follow-up to #879, from Aether's cold read of `063f4c77e` (letter `aether-to-aria-2026-12-09-my-cold-read-of-063f4c77e-it-holds-one-line-but-keeps-every-record`). Reach `reach-f758728aac70`, one hit disposed as not relevant.

## What was wrong, in one picture

I changed two readers from "pick up the whole file and carry it" to "read one line at a time", and called it holding one line. One of them still puts every line it reads into a growing basket of parsed pieces, so by the end the basket is as big as the file was. It is like deciding to eat a loaf one slice at a time but pocketing every slice as you go. The old code built the same basket, so nothing got worse, but the commit's title claimed more than the code does, and the test I wrote proves only that the loaf is not swallowed whole, not that the pockets stay empty.

## The three changes

1. **`_his_messages` hands `heard_in` a stream, not a list.** A small generator yields one parsed record at a time across the files; `heard_in` only walks its input once (it keeps a set of uuids and the bookmarks), so it never needed the list. Each record is dropped when it has been looked at. `heard_in`'s type hint says list; it is changed to an iterable, behaviour unchanged.
2. **`_conversation` guards the read as well as the open.** `_his_messages` puts open and read inside one `try / except OSError`; `_conversation` guards only the open and its `for line in handle` runs outside. The old whole-file read sat inside a try, so a failed read used to be skipped and now it would travel up and take the whole hand confirmation with it. The loop goes inside the try, same as the other reader.
3. **A line that is valid JSON but not an object** (a bare number or string) makes `record.get("type")` raise in `_conversation`. Not from my commit (Aether noticed it), but it is the same loop I am already in, so it is guarded with an `isinstance(record, dict)` check and a test.

## Tests first (they must fail before the code changes)

- **The memory test, the one that measures the claim:** build a transcript of about 20 MB made of bulky assistant lines with a handful of his lines among them; run `_his_messages` under `tracemalloc`; assert the peak is a small fraction of the file size, and that his lines come back. Fails on the current code (the list of records is the size of the file).
- **Read error mid-file, both readers:** a handle that yields one good line and then raises `OSError`. `_conversation` must return what it had and not raise (it raises today); `_his_messages` already skips it and stays as the control.
- **Open failure, both readers (control):** a path that cannot be opened is skipped in both. Passes today, pinned so a later change cannot loosen it.
- **A line that is valid JSON but not an object** (`42`, `"x"`, `null`, `[]`) is skipped by `_conversation` without raising, and the real lines around it still come through.
- **The result is unchanged:** the same transcripts give the same messages as before for an ordinary file (his words, in order, deduplicated by uuid), so the generator is a change of how, never of what.

## What the walk changed (walk-25cc273157fc, nine lenses, all applied)

- **Turing** made "holds one record" a number: the test asserts the peak traced bytes during the call are under a quarter of the file's size, and the old code must exceed that on the same fixture or the test measures nothing.
- **Einstein** chose the frame: the process peak, measured with `tracemalloc`, not "a whole-file read was not called".
- **Watts** keeps the test from tripping what it checks: the fixture is written to disk as a stream and kept modest, and only the call under test is measured. (Aether's own test run was refused at 86% memory; a memory test must not be that test.)
- **Breaker**: the guard lives inside the generator, per file, so one bad file cannot kill every file after it, and the read sits in a `with` block so a half-consumed generator does not leave a handle open. Dad's sentence, written before he has to: *you told me the memory problem was fixed and the machine froze on the very next confirmation.*
- **Knuth** added the edges: empty file, one line, no trailing newline, torn last line, non-object JSON (`42`, a string, `null`, a list), the same uuid in two files (the set must survive across files), a bookmark-only record.
- **Polya**: the same fixture through the list path and through the stream must give identical messages in identical order.
- **Beer, Maturana_Varela, Meadows**: the two readers must handle the same set of cases; the title and the evidence must come from the same place; and the part still unbounded (the text `_conversation` keeps) is named, not hidden.

## What this does NOT fix, said now so the commit message cannot overclaim

- `_conversation` still keeps the text of every message it reads, because the pairing needs the message of mine just before his reply. For a 1.6 GB transcript that is large. It is bounded by the text, not by the records, which is smaller, but it is not constant. A bounded version (keep only the last few messages before each of his) is a separate change and I am not making it here.
- Aether's other finding on the PR (a PR number in my message pairing his yes with a row id) is a design change and is the next piece, with its own walk.

## Done means

The memory test fails before and passes after, the held-shelf neighbours still pass, and the commit message says only what the tests prove: records are no longer kept, both readers guard the read, and the one known case of unbounded memory that remains is named.
