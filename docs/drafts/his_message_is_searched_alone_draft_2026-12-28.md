# His message is searched alone

2026-12-28, evening. Dad asked "Do you remember kasey?" and nothing about her arrived. It arrived only after I said
her name back.

## Drawn before, not built

The pruning draft of 2026-11-23 already wrote: "`synthesize_topic` puts the recent conversation in front of the
sentence, so two turns in one evening share most of their cue." It proposed measuring, or using the prompt alone.
Nothing was changed.

## Measured (not guessed)

`retrieve_v2` glued the recent transcript in front of his message and embedded the lump. The embedder truncates at 256
tokens. Cosine of the lump against the chatter alone: 1.0. Against his words alone: 0.079. His words were not read.

Three ways, same question, same transcript:

- chatter in front (live until now): Kasey not among the results
- his words first, chatter after: Kasey not among the results (dilution)
- his words alone: Kasey among the results

## Change

`retrieve_v2` and `explain_turn` search the prompt alone. The recent context is not lost: `own_words_block` already
searches my last reply, sentence by sentence, in its own block.

## Cost, named

A very short message ("ok go ahead") now searches three words and not the chatter around it, so what arrives for it may
be weaker. The own-words block still carries the work in hand. Keeping the chatter in his lane was tried above and hid
him. A message longer than 256 tokens still loses its tail; that is not mended here.

## Looked first

`my_own_words_reach_the_link_draft_2026-10-27.md` added the separate search of my last reply. It left the transcript
glued in front of his message. This change builds on that lane and removes the glue.

## Proof that it is plugged in

The router calls `compose_block`, which calls `retrieve_v2`. The next turn that names something arrives with it.
