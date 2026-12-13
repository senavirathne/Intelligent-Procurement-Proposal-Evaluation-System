from ippes.case import Check, load_case
from ippes.rules import qualifications, recognized, validity
from ippes.text import normalize

RUBRIC = load_case().rubric
OWNED_KITCHEN = RUBRIC.requirement("E3").checks[0]
PHOTOGRAPHS = RUBRIC.requirement("E3").checks[3]
LICENCE_DATE = Check(label="Valid at closing", date_target="2024-03-13", date_role="licence")


def test_pattern_check_recognises_a_plain_commitment():
    assert recognized(OWNED_KITCHEN, normalize("We prepare food in our own kitchen in Kotte."))


def test_negated_commitment_is_not_recognised():
    text = normalize("We rent a shared kitchen for evening preparation and do not own a kitchen.")

    assert not recognized(OWNED_KITCHEN, text)


def test_exclusion_phrase_blocks_a_check():
    text = normalize("Photographs of the premises can be requested from its operator.")

    assert not recognized(PHOTOGRAPHS, text)


def test_validity_window_covering_the_target_date_is_met():
    text = normalize("It is valid from 1 January 2024 to 31 December 2024.")

    assert validity(text, LICENCE_DATE) == {"met": True, "adverse": False}


def test_expiry_before_the_target_date_is_adverse():
    text = normalize("The certificate for this kitchen expired on 29 February 2024.")

    assert validity(text, LICENCE_DATE) == {"met": False, "adverse": True}


def test_impossible_dates_are_ignored():
    text = normalize("The certificate expires on 31 February 2025.")

    assert validity(text, LICENCE_DATE) == {"met": False, "adverse": False}


def test_price_escalation_rider_is_a_qualification():
    text = normalize("The rider reserves a fuel surcharge of 8 percent if diesel costs rise.")

    assert qualifications(RUBRIC.requirement("C1"), text) == ["Qualification in the bid"]


def test_short_dated_instrument_is_a_validity_qualification():
    text = normalize("The bank gives an expiry of 15 April 2024 in instrument PK-G-09.")

    assert qualifications(RUBRIC.requirement("C2"), text) == ["Validity does not cover the required date"]
