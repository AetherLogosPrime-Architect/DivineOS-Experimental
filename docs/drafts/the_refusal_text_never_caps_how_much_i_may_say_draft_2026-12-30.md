# The refusal text never caps how much I may say (2026-12-30)

**The fault.** The text a blocking end-of-reply check shows me said a fix could be "at most a single line" and that no new prose was often correct. That is an instruction to be quiet. Andrew, 2026-12-04: "nothing can compel your speech and nothing can silence it".

**The change.** Three places carry the wording (the shared text, its fallback in code, and one check's own two lines). All now say one thing: do not post the reply again; add what is missing at whatever length it needs. The waiting note also says a letter is read at once and only the reply to it is held.

**What stays.** The rule against re-posting the whole reply is unchanged, and a notice still never counts as his answer.

**Proof.** tests/test_the_refusal_text_never_caps_how_much_i_may_say.py fails on main's wording and passes here.

**Not covered.** A check that prints its own cap in different words would not be caught by that test.
