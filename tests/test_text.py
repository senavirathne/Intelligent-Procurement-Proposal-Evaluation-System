from ippes.text import normalize, tokens


def test_normalize_lowercases_and_strips_accents_and_apostrophes():
    assert normalize("Café Owner’s  KITCHEN") == "cafe owners kitchen"


def test_normalize_removes_thousand_separators():
    assert normalize("LKR 50,000 and 1,250") == "lkr 50000 and 1250"


def test_normalize_writes_small_number_words_as_digits():
    assert normalize("three years and one day") == "3 years and 1 day"


def test_normalize_drops_ordinal_suffixes():
    assert normalize("the 1st and 31st") == "the 1 and 31"


def test_normalize_spells_out_numeric_dates():
    assert normalize("13/03/2024") == "13 march 2024"
    assert normalize("2024-03-13") == "13 march 2024"


def test_normalize_treats_dashes_as_spaces():
    assert normalize("tax-inclusive — fixed") == "tax inclusive fixed"


def test_tokens_drop_stopwords_and_strip_plurals():
    assert tokens("The services provide supplies through glass") == ["service", "supply", "glass"]
