from ippes.case import load_case


def test_rubric_has_twelve_requirements_worth_100_points():
    rubric = load_case().rubric

    assert [r.id for r in rubric.requirements] == [
        "E1", "E2", "E3", "E4", "S1", "S2", "S3", "S4", "C1", "C2", "C3", "C4"]
    assert sum(r.weight for r in rubric.requirements) == 100


def test_requirement_query_joins_title_and_description():
    requirement = load_case().rubric.requirement("S3")

    assert requirement.query == "One-day ordering Accept an authorised event order with one day of notice."


def test_checks_keep_patterns_and_date_targets():
    c2 = load_case().rubric.requirement("C2")

    assert [c.label for c in c2.checks] == [
        "LKR 50,000 security", "Eligible bank instrument", "Payable to CBSL", "Valid through 30 April 2024"]
    assert c2.checks[1].scope == "passage"
    assert c2.checks[3].date_target == "2024-04-30"


def test_bids_are_page_addressed_passages():
    case = load_case()

    assert [b.id for b in case.bids] == ["saffron", "palmyra", "ember"]
    saffron = case.bid("saffron")
    assert len(saffron.passages) == 18
    assert saffron.passage("p5b").page == 5
    assert saffron.passage("p5b").page_title == "Rates and bid instrument"
    assert saffron.passage("p5b").bid_id == "saffron"


def test_one_judgment_per_bid_and_requirement():
    case = load_case()

    keys = {(j.bid_id, j.requirement_id) for j in case.judgments}
    assert len(keys) == len(case.judgments) == 36
    assert case.judgment("palmyra", "C1").relevant == ("p5a", "p5c", "p6a")
    assert case.judgment("ember", "E2").grade == "absent"
