from src.skill_eval.hello import first_conversation, greeting

OWNER = "Samuel Marrowby"


def test_the_greeting_fits_the_home() -> None:
    """In the owner's language, English if that's unknown, and without a name it asks for one."""
    # arrange
    homes = [("en", OWNER), ("es", OWNER), ("fr", OWNER), ("", ""), ("es", " ")]
    expected = [
        "First, is Samuel what I should call you?",
        "La primera: ¿te llamo Samuel?",
        "First, is Samuel what I should call you?",
        "First, what should I call you?",
        "La primera: ¿cómo quieres que te llame?",
    ]
    # act
    actual = [greeting(language, owner) for language, owner in homes]
    # assert
    assert [
        text[-len(end) :] for text, end in zip(actual, expected, strict=True)
    ] == expected


def test_mercury_reads_the_very_words_that_were_sent() -> None:
    """What the chat says and what Mercury believes it said can't differ, and no placeholder is left."""
    # arrange
    ways = [(language, sent) for language in ("en", "es") for sent in (True, False)]
    # act
    texts = [first_conversation(language, OWNER, sent) for language, sent in ways]
    actual = [text.replace("   > ", "").replace("   >", "") for text in texts]
    # assert
    for (language, sent), text in zip(ways, actual, strict=True):
        assert greeting(language, OWNER) in text and "{" not in text
        assert ("already sent" in text) == sent
