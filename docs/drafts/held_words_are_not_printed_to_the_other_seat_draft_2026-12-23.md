# Words held for Andrew are not printed to the other seat

Found by Aletheia, 2026-12-23: a row Andrew had held, or one proposed for that
shelf, was still printed to the other seat through the sibling-correction reader.

Change: `read_sibling` returns a held row's number with its words blanked, so no
caller can print them and an import overwrites an older copy with nothing. The
two readers of the mirror also check the other seat's store as it is now, so a
row held after the copy was made is left out.

Limit: if the other seat's store cannot be read, only the HELD mark from the last
import applies.
