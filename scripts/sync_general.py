"""Copy the general units of library/general.py into the lib.py of each example that uses them.

ZTES gives a specification only the helpers in the lib.py next to its system.json, so the library
is kept once and copied. The copy sits between two marker lines; everything outside them is the
example's own. Each example takes the helpers it names below and every helper they call.

    python scripts/sync_general.py           write the copies
    python scripts/sync_general.py --check   exit 1 if any copy differs from the source
"""
import sys
from pathlib import Path

from ztes.model import language

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "library" / "general.py"
BEGIN = "# --- general units: begin (copied from library/general.py by scripts/sync_general.py; do not edit)"
END = "# --- general units: end"

# The helpers each example uses, by the unit they belong to (library/README.md, section 2).
USES = {
    "tsp-zero": ["canonical", "arc_infeasible", "violates_precedence", "precedence_closure",
                 "arc_against_precedence", "late_prefix", "state_key", "dominates",
                 "completion_bound", "cannot_beat", "goal_reached", "anti_unify", "support", "lift",
                 "saturated"],
    "tsp-repr": ["canonical", "state_key", "dominates", "completion_bound", "cannot_beat",
                 "improvable_pair", "segments_cross", "residual_within", "hull_order",
                 "anti_unify", "support", "lift"],
    "ksat-sym": ["maps_onto_itself", "swap_perm", "image_of_clause", "resolve", "anti_unify"],
    "llm-propose": ["maps_onto_itself", "image_of_clause", "arc_infeasible", "precedence_closure",
                    "arc_against_precedence"],
}


def block(source, used):
    """The marked block that holds the helpers `used` and every helper they call."""
    return BEGIN + "\n" + language.library_subset(source, used).strip() + "\n" + END + "\n"


def merged(text, new_block):
    """The text of a lib.py with its marked block replaced, or the block appended."""
    if BEGIN in text and END in text:
        head = text[:text.index(BEGIN)]
        tail = text[text.index(END) + len(END):].lstrip("\n")
        return head + new_block + ("\n\n" + tail if tail else "")
    return (text.rstrip("\n") + "\n\n\n" if text.strip() else "") + new_block


def main(check):
    source = SOURCE.read_text(encoding="utf8")
    differ = []
    for example, used in USES.items():
        lib = ROOT / "examples" / example / "lib.py"
        if not lib.parent.exists() or (check and not lib.exists()):
            continue          # an example not yet built has nothing to check
        text = lib.read_text(encoding="utf8") if lib.exists() else ""
        want = merged(text, block(source, used))
        if text != want:
            differ.append(example)
            if not check:
                lib.write_text(want, encoding="utf8")
    if check and differ:
        print("copies differ from library/general.py:", ", ".join(differ))
        return 1
    print(("checked" if check else "synced"), len(USES), "examples;", "differ:" if check else "written:",
          ", ".join(differ) or "none")
    return 0


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv[1:]))
