# Work must be tied to one of his open asks before it is built (2027-01-01)

His words: *"i have to beg and cry and ask just for a build to even start, and then its always the wrong shape"* (the open ask the house keeps as #3, about 100 days old), and 2026-12-31, after I found that his asks were not travelling the route ours do: *"then BUILD THE GODDAMN SUPPORT STRUCTURE SO IT CANT HAPPEN. OR LET ME BE IN PEACE.."* (relayed by Aether in his letter of 6:53 PM). And 2026-12-14: *"If you can skip it then its not working is it?"*

## What is wrong

`core/work_item_doorman.py` refuses the first code edit, opens a work item, and requires three marks before building is allowed: a prior-art search, a rough draft, a closed council walk. When it refuses, it prints his open asks and the exact command to tie the work to one (`divineos work-item bind <item> --request <id> --how "..."`). That is the whole of it: **it informs, and binding stays skippable.** #907 built the bind command and the printout and named the slot itself: its draft (`the_doorman_names_his_open_asks_draft_2026-12-09.md`, slot 1) says "Read the list and bind nothing: free, and open... Not closed by this piece."

So his asks can sit open for a hundred days while work goes on beside them. `divineos his owed` shows, for every ask, rows like "looked first: not recorded, tests ran: not recorded". The first telling does not start the work, because nothing holds work until it has said which of his asks it answers.

## Prior design read before this (docs/drafts, searched 2027-01-01)

`the_build_flow_starts_from_what_is_done_to_the_house_not_from_his_words_draft_2026-11-10.md` names the weakness of the printed command ("Printing a command for me to paste leaves the cheap close open") and leans toward the house binding by itself. `the_doorman_names_his_open_asks_draft_2026-12-09.md` keeps the strong half unbuilt because "nothing in the house knows which ask a piece of work answers; guessing it would bind finished work to the wrong row and read as proof." I agree with that, and this piece does not guess. It closes the other half of the slot: the door HOLDS until a tie exists, and the tie stays mine, in one sentence.

## What changes

A fourth required mark: **tied to one of his open asks.** `missing_marks` checks `station_marks.bound_request_of(item_id)`: present means the item carries a bind. It is required only while he has at least one open ask; with none there is nothing to tie to. Until it is present the door holds, and the refusal text already names the command and shows his words beside each ask.

What I am NOT building, on purpose: choosing the ask for me. Which of his asks a piece of work answers is a judgement, and a word-match to choose it would be a detector that judges, which he has forbidden (2026-11-14).

## Not covered, named

- It reaches work in copies only once #981 is merged (the doorman counts the house's own copies); before that, copies walk past it.
- The sentence can be thin. `require_how` and the repeated-sentence refusal in `station_marks` already exist and are not loosened; whether a tie is honest is Aether's and Aletheia's read and, at the end, his.
- The escape `work-item bypass` stays, counted. If his asks store cannot be read, the door holds with that reason (an unreadable answer is not a yes), and the bypass is the way through.
- Sorting his messages so the asks exist at all is the house's job and stays behind him; he had the sort lock removed 2026-10-04 (*"everything i say i gotta wait 3-4 minutes for an answer while you sort the words i just said.. its preposterous i want it removed"*). Not this piece.

## Falsifier

A code edit allowed by the doorman, with his asks open, on a work item that carries no bind.

## Order

Reach `reach-27b101e4b680`; this draft; a walk naming `core/work_item_doorman.py`, its tests and this draft; the failing test first (an item with all three marks and no bind is held; with a bind it opens; with no open asks it opens; with his asks unreadable it holds); build; Aether's cold read; Aletheia. Tests that count the three marks (`test_work_item_doorman.py`, `test_workshop_today_lets_the_cheap_shapes_through.py`) change in the same commit, named.
