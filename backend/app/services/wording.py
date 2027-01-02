import re

# Nobody learns names, not even the model. Saved texts hold this, and readers see a letter.
NAME = "[name]"
FORBIDDEN = re.compile(
    r"\b(they|them|their|theirs|themselves|he|him|his|himself|she|her|hers|herself|"
    r"the (user|agent|ai|founder|candidate|person i work with))\b",
    re.IGNORECASE,
)
# Two ways to reveal money: an amount with a currency, or a number beside a word such as salary.
AMOUNT = re.compile(
    r"[$€£¥]\s?\d|\d[\d.,]*\s?k?\s?(?:dollars?|euros?|pounds?|dirhams?|usd|eur|gbp|aed)\b"
    r"|\b(?:salary|savings|income|rent)\b[^.!?]{0,30}\d",
    re.IGNORECASE,
)
WORDING_RULE = f"""
- Name only two people. Speak to the reader as "you". Write {NAME} for the other person, exactly
  like that, and {NAME}'s for what belongs to that person. Never use "they", "them", "their",
  "he", "she", "the user" or "the agent" for anyone, not even for customers or a group. Repeat
  the noun instead.
""".strip()


# How a person is called in a text that is saved before anyone has a letter for them.
ANY_FOUNDER = "this founder"
# The two people of an interview, until the summary is shown.
SEEKER = "SEEKER"
OTHER = "OTHER"
ADDRESSES_READER = re.compile(r"\b(you|your|yours|yourself)\b", re.IGNORECASE)
CONTACT = re.compile(r"\S+@\S+\.\w+|(?:https?://|www\.)\S+|\+?\d(?:[\s().-]?\d){8,}")


def fill_name(text: str, label: str, place: str = NAME) -> str:
    """Write a label where the name belongs, with a capital letter at the start of a sentence."""
    capital = label[0].upper() + label[1:]
    started = re.sub(rf"(^|[.!?]\s+){re.escape(place)}", lambda match: match[1] + capital, text)
    return started.replace(place, label)


def hide_identity(text: str, name: str, label: str = NAME) -> str:
    """Remove the name and any contact details, so neither the model nor a match can repeat them."""
    parts = "|".join(re.escape(part) for part in name.split())
    names = rf"(?<!\w)(?:{parts})(?:\s+(?:{parts}))*(?!\w)"
    return CONTACT.sub("[hidden]", re.sub(names, lambda _: label, text))


def find_wording_problem(*texts: str) -> str | None:
    """The answer goes back to the model, so it never quotes the text."""
    if any(FORBIDDEN.search(text) for text in texts):
        return f'use only "you" and {NAME} for people, never words like "they" or "the user".'
    return None


def find_summary_problem(summary: str) -> str | None:
    """Two people read the same summary, so "you" would mean somebody else for each of them."""
    if ADDRESSES_READER.search(summary) or NAME in summary:
        return f'call the two people {SEEKER} and {OTHER}, and never write "you" or "your".'
    return find_amount_problem(summary)


def find_amount_problem(*texts: str) -> str | None:
    """Money details are private, so no text that the other person reads may hold an amount."""
    if any(AMOUNT.search(text) for text in texts):
        return "money is private, so never write an amount of money, a salary or savings."
    return None
