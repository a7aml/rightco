import re

# The model never learns names. It writes this where the other person's first name belongs.
NAME = "[name]"
FORBIDDEN = re.compile(
    r"\b(they|them|their|theirs|themselves|he|him|his|himself|she|her|hers|herself|"
    r"the (user|agent|ai|founder|candidate|person i work with))\b",
    re.IGNORECASE,
)
WORDING_RULE = f"""
- Name only two people. Speak to the reader as "you". Write {NAME} for the other person, exactly
  like that, and {NAME}'s for what belongs to that person. Never use "they", "them", "their",
  "he", "she", "the user" or "the agent" for anyone, not even for customers or a group. Repeat
  the noun instead.
""".strip()


def first_name(name: str) -> str:
    return name.split()[0]


def fill_name(text: str, name: str) -> str:
    return text.replace(NAME, first_name(name))


def hide_name(text: str, name: str) -> str:
    """The opposite of fill_name, for texts that go to the model."""
    return re.sub(rf"(?<!\w){re.escape(first_name(name))}(?!\w)", lambda _: NAME, text)


def find_wording_problem(*texts: str) -> str | None:
    """The answer goes back to the model, so it never quotes the text."""
    if any(FORBIDDEN.search(text) for text in texts):
        return f'use only "you" and {NAME} for people, never words like "they" or "the user".'
    return None
