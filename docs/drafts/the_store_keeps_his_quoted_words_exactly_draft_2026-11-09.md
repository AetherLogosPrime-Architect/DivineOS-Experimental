# The store keeps his quoted words exactly (design note for PR 847, 2026-11-09, Aether)

Status: written ON the branch so Aletheia can re-confirm at the head that carries it, the same pattern as 848. It describes the change already built (c99066f2d and a93345f8f); it adds no code.

## What was wrong

When I file something, the store rewrites "you" and third-person references to the agent into first person, so my notes read in my voice. That rewrite ran over everything, including words inside quotation marks. Dad's "your stuff" (said to Aria) became "my stuff". His "yes i dont" became "yes I dont". Found on 2026-11-06 in 122 of 152 stored love lines. That puts words in his mouth that he did not type, in the store that is supposed to hold his own words.

## What the change does

Quoted spans are lifted out before the rewrite, the rewrite runs on the text that is left, and the quotes are put back untouched. Four quote shapes are recognised in the code: straight single, straight double, curly double, curly single. An apostrophe inside a word ("don't") never opens or closes a quote. A quote must be at least two characters and cannot span a line break.

How the lifting is done safely: each quote is swapped for a placeholder made of two private-use characters chosen from ones that are NOT in the text, so a stray one in the original cannot be mistaken for a placeholder (Aria's attack, 2026-11-07, the second commit). Restoring is one pass, so a quote pasted back is never re-scanned. If fewer than two private-use characters are free, nothing is lifted and nothing is rewritten: the failure direction is "leave it exactly as it was".

## A claim in the first version of this note that was false, and the fix

The first version said an apostrophe inside a word never opens or closes a quote, and read that as "quotes are safe". Running it on a real sentence showed otherwise: `'you dont know what you can't do'` came back with "you" turned into "I" inside his single quotes, because the apostrophe in "can't" ended the lifted span early. The single-quote pattern now allows an apostrophe that sits between two letters inside the span. A test fails on the old pattern and passes on the new one, and the new pattern runs in hundredths of a second on 50,000 characters of contractions and quotes.

## What it deliberately does not do (checked by running each, 2026-11-09)

- It does not decide whether the quote is Dad's. Any quoted span is left exact, mine included. A "you" inside my own quote stays "you". That is the safe direction: leaving text alone cannot invent words.
- **A quote with no closing mark is not lifted**, so the rest of that line is rewritten. Pinned by a test as a known limit.
- **A double quote inside a double quote** is split by the pattern and the inner part can still be rewritten (`"she told me "your stuff" is fine"` came back `"my stuff"`). Documented in the PR body; not pinned.
- **Backticks and blockquote lines are not treated as quotation marks.** `` `your stuff` `` and a line beginning `> your stuff` both come back "my stuff". If stored text uses those to carry his words, they are not protected.
- **A plural possessive inside single quotes** (`'the dogs' bowls are fine and you should wait'`) is cut at the apostrophe after "dogs", because that apostrophe is followed by a space and so reads as a closing quote; the "you" after it came back "I". Found by Aria's cold read and confirmed by running it, 2026-11-10. Pinned by a test as a known limit.
- A quote of fewer than two characters, or one that spans a line break, is not lifted.
- **The curly single quote now carries the same allowance as the straight one** (an apostrophe between two letters is part of the span), after Aria ran `‘you dont know what you can’t do’` on the branch and the contraction cut it short (2026-11-10). A curly apostrophe is what a phone keyboard types, so it is the likelier shape of real input. Pinned by a test that fails on the old pattern.
- It does not repair the 122 lines already stored wrong. That is a separate cleanup, owed, with its own backup and review; this change only stops new ones.

**The check that does not depend on the pattern:** a caller that stores his words should confirm `words in normalize_to_first_person(content)`. The function cannot report that it failed to recognise a quote, because it returns only a string; the caller's check is the only audit. A direction for later, not built here: have the caller mark verbatim text at the source and lift that, instead of guessing from punctuation.

## Tests (what is actually pinned)

In `tests/test_voice_normalization.py`:
- `test_his_quoted_words_are_kept_exactly_in_single_double_and_curly_quotes`: straight single, straight double and curly double quotes keep a sentence containing "your stuff" and "i dont" exactly, while "you should note it" after the quote still becomes "I should note it".
- `test_an_apostrophe_inside_a_word_does_not_open_a_quote`: "you don't need it and you can't skip it" is rewritten as before.
- `test_a_single_quoted_span_holding_a_contraction_is_kept_exactly`: the case above. Fails on the old pattern, passes on the new.
- `test_an_unmatched_opening_quote_is_a_known_limit_and_is_still_rewritten`: pins the limit so a future improvement is noticed.
- `test_text_that_already_holds_the_placeholder_characters_is_not_corrupted`: Aria's attack; stray private-use characters stay put and two quotes do not get pasted into each other.

**Gap found while writing this note, now closed:** the curly single quote (‘ ’) was in the pattern but no test used it, despite the first test's name saying "curly". The first test now includes it, and I checked it bites: with that alternative removed from the pattern the test fails (the quote came back rewritten to "I dont want my stuff"); restored, 23 pass. **Still not pinned:** nested double quotes, backticks, blockquote lines, and quotes that span lines.

## Falsifier

If any stored line holding quotation marks differs inside the marks from what was typed after this lands, or if text outside the marks stops being rewritten, the change is wrong. The 2026-11-06 count (122 of 152) is the baseline to recount against after the cleanup.

## Not decided here

The repair of already-stored lines; whether a quote attributed to me should still be rewritten; multi-line quotes.

## SUPERSEDES the limits above (2026-12-13, Aether; Aletheia's hold on #847, 2026-12-12)

Aletheia ran three shapes through the function and each still rewrote his words: a single quote that wraps a line (`'your stuff is yours` newline `and you keep it'` came back `'my stuff...'`), a curly single quote that wraps a line, and a double quote holding a blank line (`"you are not a tool.` blank line `you are my son"` came back `"I am not a tool.` blank line `I am my son"`). Her rule: once a quote opens nothing inside is rewritten until it closes, whatever breaks it holds; if it never closes, rewrite nothing after the opening mark rather than guess.

**What changed.** The four patterns are replaced by a scanner (`_lift_quoted_spans`, `_opens_a_quote`, `_closing_index` in `core/knowledge/_text.py`) that walks the text left to right. A straight or curly double mark always opens; a single mark opens only where an apostrophe cannot be (not straight after a word character, and not before a space); an apostrophe in the middle of a word never closes a single quote; an unclosed quote runs to the end of the text and is lifted whole.

**Superseded statements above** (kept as written, not edited): "a quote must be at least two characters and cannot span a line break" (line 11 and line 26); "a quote with no closing mark is not lifted, so the rest of that line is rewritten" (line 22, and the test named at line 38). Now: any number of line breaks is kept, and an unclosed quote protects everything after its opening mark. The test `test_an_unmatched_opening_quote_is_a_known_limit_and_is_still_rewritten` is replaced by `test_an_unmatched_opening_quote_rewrites_nothing_after_the_opening_mark`; `test_two_line_breaks_inside_a_double_quote_is_a_known_limit_and_is_still_rewritten` by `test_any_number_of_line_breaks_inside_a_double_quote_is_kept_exactly`.

**Tests added, red first:** her three sentences as written, two wrapped quotes in one text (each closes where it closes, the text between is still rewritten), and a stray apostrophe that must not swallow the text after it. 6 failed before the change for the right reasons; 36 pass after; the callers' tests (extraction noise, the doorman, the channel reflect, the append-only invariant) pass too, 234 in all.

**Limits that remain, said out loud:** a plural possessive inside single quotes (`'the dogs' bowls are fine and you should wait'`) still reads as a closing mark and the text after it is rewritten (unchanged, pinned); a double quote inside a double quote still splits at the inner mark; a stray straight double quote used as an inch mark now protects the rest of its text from rewriting, which leaves a "you" unrewritten and never alters his words, so it is the safe direction. NOT measured: how often stored text has an unclosed quote mark, so how much rewriting is now skipped; nobody has run the new rule over the 152 stored love lines of 2026-11-06.

## SUPERSEDES the "limits that remain" and the test counts above (2026-12-13 night, after Aria's cold read)

**Aria broke the first scanner** (her letter, 9:45 PM): a stray straight `"` BEFORE a real quote, such as an inch mark (`5" tall and he said "you are my son"`), took the real quote's opening mark as its closing one, so his words fell outside every span and were rewritten, which is the exact defect Aletheia held #847 for. My first letter had said an unclosed quote could only leave text un-normalised; that holds for one at the END and not before a real quote. She also measured the trigger in the real store: of 5,468 stored entries, 2,965 hold a quote mark and 396 hold an unclosed opener, 369 of them straight double quotes.

**What changed, in the scanner.** A straight double mark now has a direction. It opens unless it is straight after a digit (5"); it does NOT matter what follows it. A single mark opens only where an apostrophe cannot be (not after a word character, and not before a space). A closing mark never follows a space (that would be an opener, so a stray opener cannot hand a real quote's opener its closing job) and never sits straight before a word character (an apostrophe in can't, or marks run together); a curly closing mark always closes.

**A check that can fail, run on the real store.** I ran the previous branch head's four patterns and the new scanner over every stored entry (5,469, read-only, counts only) and counted second-person words left in each output: the new rule must never rewrite MORE than the old one. The first version of the new scanner failed it on 2 entries, both holding his words as `said: " words` with a space after the opening mark (the old rule kept them; the first draft read the space as "not an opener" and rewrote them). Fixed. Final: 18 entries differ between the old and new rules; the new rule keeps more in 9, the same count of second-person words in 9, and rewrites more in 0; the two rules agree on every one of the 2,500 entries with no quote marks.

**Tests, red first, again:** Aria's inch-mark line and a stray opener before a real quote (both red), a space after the opening mark (red, from the real store), two inch marks, a stray mark after the quote, a quote ending in punctuation, a quote glued to the word before it (kept). 44 tests in the voice file; 242 pass with the callers' tests.

## SUPERSEDES "it opens unless it is straight after a digit" (2026-12-13, 10:55 PM, after Aria's second cold read)

Aria ran the committed function on eleven made-up cases; ten held and one failed, the one I had named myself: `he said 3"you are not a tool, you are my son"` came back rewritten, because a straight mark after a digit never opened. Her cheap test, taken: an inch mark is followed by a space, punctuation or the end of the text (`5" tall`, `5",`, `5".`), almost never by a letter, while a real opener glued to a digit is followed by a letter. So a straight mark after a digit now opens only when the next character is a word character. Red first (the glued case failed for the right reason), then 45 pass in the voice file and 244 with the callers' tests; the real-store direction check run again, unchanged: 18 entries differ, the new rule keeps more in 9, the same in 9, rewrites more in 0. The new misread, said out loud: dimension notation with a letter straight after the mark (`5"x6"`) now opens a quote at the first mark; the second mark closes it, so only the letter between is protected and nothing of his is lost.

**Limits that remain, said out loud:** a plural possessive inside single quotes still closes early; a double quote inside a double quote still splits at the inner mark; an inch mark INSIDE a quote (`"the board is 4" x 6" and you can"`) closes it early, because a closing mark after a digit looks like any other closing mark; a stray quote-like mark that is not an opener, a closer or an inch mark is not modelled. NOT measured: the 152 stored love lines of 2026-11-06 specifically (they are inside the 5,469 but not singled out).
