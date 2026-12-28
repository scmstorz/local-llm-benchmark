import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv.pop(1)).resolve() / "src"))
from copy import deepcopy
from itertools import product
from dossier import preview, publish


def note(key, *groups):
    return (key, 1, "public", "text-" + key, list(groups))


class PublicationAcceptance(unittest.TestCase):
    def test_out_of_order_and_tie(self):
        rec = [("a", 5, "public", "future", []), note("a"), ("a", 1, "public", "winner", []),
               ("a", 0, "public", "older", [])]
        self.assertEqual(publish(rec, {}, ["a"], 3)["items"], [(1, "a", "winner", [])])

    def test_no_fallback_to_private_or_old(self):
        rec = [("x", 2, "private", "secret", []), note("x"), note("z", ["x"])]
        self.assertEqual(publish(rec, {}, ["z", "x"], 2), {"roots": [], "items": []})
        self.assertEqual(preview(rec), ["secret", "text-x", "text-z"])

    def test_empty_group_and_unsourced_cycle(self):
        rec = [note("a", ["b"]), note("b", ["a"]), note("c", []), note("d", ["a"], ["e"]), note("e")]
        self.assertEqual(publish(rec, {}, list("abcd"), 1), {"roots": [], "items": []})

    def test_exit_from_cycle_and_lower_depth(self):
        rec = [note("a", ["b", "z"]), note("b", ["a"]), note("z"), note("q", ["a","z"])]
        self.assertEqual(publish(rec, {}, ["b","q"], 1),
                         {"roots": [1,4], "items": [(1,"b","text-b",[2]), (2,"a","text-a",[3]),
                          (3,"z","text-z",[]), (4,"q","text-q",[3])]})

    def test_alias_loop_tie_and_repeated_citations(self):
        aliases = {"T":"T", "X":"Y", "Y":"X", "old":"link", "link":"a", "b0":"b"}
        rec = [note("r", ["b0","old","X"], ["a","T"]), note("b"), note("a")]
        self.assertEqual(publish(rec, aliases, ["X","r","old","a","T","missing"], 1),
                         {"roots": [1,2], "items": [(1,"r","text-r",[2,2]), (2,"a","text-a",[])]})

    def test_depth_before_alphabetical(self):
        rec = [note("b", ["c"]), note("a", ["b"]), note("c"), note("q", ["a","b"])]
        self.assertEqual([x[1] for x in publish(rec, {}, ["q"], 1)["items"]], ["q","b","c"])

    def test_diamond_and_later_root(self):
        rec = [note("r",["b"],["a"]), note("a",["s"]), note("s"), note("b",["s"])]
        self.assertEqual(publish(rec, {}, ["r","s","a"], 1),
                         {"roots": [1,3,4], "items": [(1,"r","text-r",[2,4]), (2,"b","text-b",[3]),
                          (3,"s","text-s",[]), (4,"a","text-a",[3])]})

    def test_cutoff_and_immutable_inputs(self):
        rec = [note("r",["b","a"]), note("a"), ("b",2,"public","two",[])]
        args = (rec, {"old":"r"}, ["old","r"])
        original = deepcopy(args)
        self.assertEqual(publish(*args, 0), {"roots": [], "items": []})
        for _ in range(2):
            self.assertEqual(publish(*args, 3)["roots"], [1])
            self.assertEqual(args, original)

    def test_long_chain(self):
        rows = [note(str(i), [str(i+1)]) for i in range(1500)] + [note("1500")]
        aliases = {"old"+str(i):"old"+str(i+1) for i in range(1500)}
        aliases["old1500"] = "0"
        result = publish(rows, aliases, ["old0"], 1)
        self.assertEqual(len(result["items"]), 1501)
        self.assertEqual(result["items"][-1], (1501, "1500", "text-1500", []))

    def test_small_graphs_against_round_oracle(self):
        choices = [[], [[]], [["a"]], [["b"]], [["a","b"]], [["a"],["b"]], [["b","s"]]]
        for x,y in product(choices, repeat=2):
            needs = {"a":x,"b":y,"s":[]}
            grounded = set()
            for _ in range(3):
                grounded |= {k for k,gs in needs.items() if all(set(g) & grounded for g in gs)}
            rows = [note(k,*gs) for k,gs in needs.items()]
            output = publish(rows, {}, ["a","b","s"], 1)
            self.assertEqual({row[1] for row in output["items"]}, grounded, (x,y))


if __name__ == "__main__":
    unittest.main()
