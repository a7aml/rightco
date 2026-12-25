from typing import Annotated

from pydantic import AfterValidator, StringConstraints


def limited(max_length: int, min_length: int = 0) -> AfterValidator:
    # Checked after parsing rather than in the JSON schema, because support for length
    # keywords in OpenAI's strict mode varies between models.
    def check(value: str | list[str]) -> str | list[str]:
        size = len(value.strip()) if isinstance(value, str) else len(value)
        if not min_length <= size <= max_length:
            raise ValueError(f"length must be between {min_length} and {max_length}")
        return value

    return AfterValidator(check)


def user_text(max_length: int) -> StringConstraints:
    # Postgres cannot store null characters.
    return StringConstraints(
        strip_whitespace=True, min_length=1, max_length=max_length, pattern=r"^[^\x00]*$"
    )


ShortText = Annotated[str, limited(1000)]
RequiredText = Annotated[str, limited(1000, min_length=1)]
TextList = Annotated[list[ShortText], limited(40)]
