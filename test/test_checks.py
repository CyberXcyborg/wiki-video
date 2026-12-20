import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from writer import numbers, unsupported, invented, support; from sound import spoken, phrases
assert numbers("about 13.8 billion years") == [13.8e9] and numbers("three hundred million planets") == [3e8] and numbers("at least a hundred billion stars") == [1e11]
assert numbers("twenty five ships, and two") == [25, 2] and numbers("in 1950, 100,000 people") == [1950, 100000] and numbers("one hundred and twenty") == [120]
assert unsupported("in 1951", [1950.]) and not unsupported("in 1950 about 300 million", [1950., 3e8]) and unsupported("500 ships", [400.]) and not unsupported("two ships", [])
assert spoken("In 1950 and 79 AD") == "In nineteen fifty and 79 A D" and "nineteen sixties" in spoken("the 1960s") and "two thousand eight" in spoken("in 2008") and spoken("1905").endswith("nineteen oh five")
assert spoken("1500 people") == "1500 people"
s = "Even slow ships could spread across the whole galaxy, in a fraction of that time."; assert " ".join(phrases(s)) == s and max(map(len, phrases(s))) < 41
assert phrases("There are 400 billion stars in our Milky Way galaxy alone.")[-1].count("Way") == phrases("There are 400 billion stars in our Milky Way galaxy alone.")[-1].count("Milky")
assert unsupported("seven hundred sextillion stars", numbers("70 sextillion")) and not unsupported("seventy sextillion stars", numbers("70 sextillion"))
assert invented("Then Einstein arrived. Nobody knew", {"then"}) == ["Einstein"] and not invented("Nobody knew Fermi", {"fermi"}) and not invented('"Where is he?" They asked', set())
A = dict(text="Fermi asked the question at lunch in 1950. The galaxy holds billions of stars, they say.\nBees dance to show the way to flowers."); assert support("How bees find flowers", A, 1)[0].startswith("Bees")
from writer import fits, CAT, ALSO, OBJECT, SHOT, SPACE_SHOT, share_of, cast_for, big_words, hits; assert set(ALSO) | set(OBJECT) <= set(CAT["subject"])
assert fits("birds", "Emus ran away") and not fits("crown", "Emus ran away") and not fits("black_hole", "a black bird") and fits("ship", "two ships")
assert not fits("gas_giant", "Jupiter and Saturn met", 4) and fits("bacteria", "plague " * 4, 4)
assert share_of("As many as sixty percent of Europeans died") == .6 and share_of("Cairo lost one third of its people") == .33 and share_of("many died") == .7
E = dict(title="Emu War", text="emus emu soldiers farmers " * 20); c = cast_for("The birds split into small groups", E); assert c["who"] == "emu" and c["foe"] == "soldier"
assert cast_for("Farmers asked for help", E)["who"] == "farmer" and hits("They fired thousands of rounds", SHOT)[0][0] == "barrage"
assert big_words("Over 2,500 rounds were fired", []) == "2,500" and big_words("They ran", []) == ""
assert "launch" not in hits("The crew launched only twenty boats", SHOT)[0] and "perish" not in hits("Trees lost all their branches", SHOT)[0]
assert cast_for("The ship sank", dict(title="Titanic", text="titanic liner ship " * 20))["ride"] == "boat"
print("checks ok")
import story
P = lambda L, name: [x for x in story.problems(L, [], set(), name) if "Nobody knows" in x]
assert P(["The sea was calm.", "The ship left."], "Titanic") and not P(["The Titanic was warned.", "It sailed on."], "Titanic") and not P(["Australia lost a war against emus.", "x"], "Emu War") and not P(["One spoon of honey takes twelve bees.", "x"], "honey bee")
print("name check ok")
