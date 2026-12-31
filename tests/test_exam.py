from ordernoise import exam

ITEMS = [{"q": "2+2?", "choices": ["3", "4", "5", "6"], "answer_idx": 1, "subject": "t"},
         {"q": "Sky?", "choices": ["blue", "red", "green", "black"], "answer_idx": 0, "subject": "t"}]


def test_build_is_deterministic_and_keeps_gold():
    a, b = exam.build(ITEMS, 2000), exam.build(ITEMS, 2000)
    assert a == b
    for (q, opts, letter), it in zip(a, ITEMS):
        assert sorted(opts) == sorted(it["choices"])
        assert opts[ord(letter) - ord("A")] == it["choices"][it["answer_idx"]]


def test_different_seeds_can_change_order():
    orders = {tuple(exam.build(ITEMS, s)[0][1]) for s in range(2000, 2020)}
    assert len(orders) > 1


def test_prompt_format():
    p = exam.prompt_of("Q", ["w", "x", "y", "z"])
    assert p.startswith("Q\nA. w\nB. x\nC. y\nD. z\n\n")
    assert p.endswith("'Answer: X' where X is A, B, C, or D.")


def test_extract_patterns():
    assert exam.extract("blah\nAnswer: C") == "C"
    assert exam.extract("the answer is (b)") == "B"
    assert exam.extract("\\boxed{D}") == "D"
    assert exam.extract("I pick **A**") == "A"
    assert exam.extract("Answer: A ... wait, Answer: D") == "D"
    assert exam.extract("no letter here") == "?"
    assert exam.extract(None) == "?"


def test_arms_layout():
    arms = exam.arms()
    assert [a for a, _, _ in arms] == ["u0", "u1", "u2", "u3", "u4", "u5", "s0", "s1", "s2"]
    assert len({s for a, s, _ in arms if a.startswith("u")}) == 6
    assert {s for a, s, _ in arms if a.startswith("s")} == {42}
    assert [r for a, _, r in arms if a.startswith("s")] == [0, 1, 2]


def test_key_depends_on_rep():
    assert exam.key("m", "p", 0) != exam.key("m", "p", 1)
    assert exam.key("m", "p", 0) == exam.key("m", "p", 0)


def test_shipped_items():
    items = exam.load_items()
    assert len(items) == 240
    assert all(len(it["choices"]) == 4 and 0 <= it["answer_idx"] < 4 for it in items)
