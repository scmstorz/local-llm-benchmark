"""Synthetic tests only, without local evidence or model calls."""
import json
import unittest

from scripts import creativity_personal as study
from scripts import creativity_personal_form as form


class PersonalBlindTests(unittest.TestCase):
    def test_select_unseen_from_distinct_profiles_and_balance(self):
        names = list("abcdef")
        rows = {f"{t}-{m}": {"case": t, "model": m} for t in names for m in range(10)}
        forbidden = {t+"-0" for t in names}
        selected, waves = study.select(rows, names, forbidden, "fixed")
        self.assertEqual((selected, waves), study.select(rows, names, forbidden, "fixed"))
        self.assertFalse(forbidden.intersection(selected))
        self.assertEqual(len({rows[c]["model"] for c in selected}), 6)
        self.assertEqual(set(names), {rows[c]["case"] for c in selected})
        for code in selected:
            self.assertEqual({w.index(code)//2 for w in waves}, {0, 1, 2})

    def test_blind_render_escapes_closing_script(self):
        item = dict(title="Titel", task="Frage", system="Regel", answer="</script><img src=x>",
                    prediction="private", model="secret")
        payload = form.render([item], "abc", "__ITEMS__")
        self.assertNotIn("<", payload)
        self.assertNotIn("private", payload)
        self.assertNotIn("secret", payload)
        self.assertEqual(json.loads(payload)["items"][0]["answer"], item["answer"])

    def test_parse_rejects_missing_or_different_ballot(self):
        ballot = "Lesetest abc\n" + "\n".join(f"L{i} weiter — gut" for i in range(1, 7))
        self.assertEqual(form.parse(ballot, "abc")[2]["note"], "gut")
        for bad in (ballot.replace("abc", "xyz"), ballot.replace("L5", "L4"),
                    ballot.replace("weiter", "ja"), ballot.split("L6")[0]):
            with self.assertRaises(ValueError):
                form.parse(bad, "abc")

    def test_compare_matches_text_across_positions(self):
        ids = list("abcdef")
        waves = [ids[i:]+ids[:i] for i in (0, 2, 4)]
        votes = dict(a=["weiter"]*3, b=["weiter","neu","neu"], c=["offen","neu","weiter"],
                     d=["neu"]*3, e=["neu"]*3, f=["weiter"]*3)
        packets = [{f"A{i}": {"choice":votes[c][j]} for i,c in enumerate(wave)}
                   for j,wave in enumerate(waves)]
        human = [dict(choice=k) for k in ("weiter","weiter","neu","offen","bekannt","neu")]
        result = form.compare(dict(ids=ids, waves=waves), packets, human)
        self.assertEqual((result["matches"], result["clear"]), (1, 3))
        self.assertEqual(result["baselines"], {"weiter":2, "neu":1})
        self.assertFalse(result["cases"][1]["unanimous"])
        self.assertEqual(result["cases"][1]["majority"], "neu")
        self.assertIsNone(result["cases"][2]["agree"])


if __name__ == "__main__":
    unittest.main()
