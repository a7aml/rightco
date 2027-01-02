import pytest

from app.schemas.cofounder import UnknownCheck
from app.services import unknown_service
from app.services.openai_service import OpenAIFailure
from app.services.wording import find_summary_problem
from tests.conftest import NOT_ANSWERED
from tests.test_cofounders import (  # noqa: F401
    ATTACK,
    SECRET_MONEY,
    connect,
    connections,
    finish_profile,
    make_matches,
    people,
)

FIRST_TEXT = "We do not know if Person A would leave a job."
NEW = {"concern": "We do not know who decides, you or [name].", "question": "Who decides?"}
ANSWERED = UnknownCheck(line="You can give 25 hours.", answer="YES", replacement=NEW)
GENERAL = unknown_service.GENERAL.concern


@pytest.fixture
async def seeker(client, openai, people, pool):  # noqa: F811
    """A user with a confirmed profile, and only one Sample person to find."""
    await finish_profile(client, openai)
    await pool.execute("update users set is_mock = false where id <> $1", people[0][0])
    openai.results = [make_matches(1)]
    return client


async def search(client) -> str:
    response = await client.post("/api/cofounders/search")
    assert response.status_code == 200
    return response.json()["suggestions"][0]["concern"]


@pytest.mark.parametrize(
    ("checks", "shown"),
    [
        ([NOT_ANSWERED], FIRST_TEXT),
        ([ANSWERED, NOT_ANSWERED], "We do not know who decides, you or Person A."),
        ([ANSWERED, ANSWERED], GENERAL),
        ([ANSWERED.model_copy(update={"replacement": None})], GENERAL),
        ([OpenAIFailure()], GENERAL),
    ],
)
async def test_an_answered_unknown_is_never_shown(seeker, openai, checks, shown):
    openai.checks = list(checks)
    assert await search(seeker) == shown
    assert len(openai.check_calls) == len(checks)
    assert {call["kind"] for call in openai.check_calls} == {"check"}


async def test_a_replacement_with_the_wrong_words_is_not_shown(seeker, openai):
    wrong = {**NEW, "concern": "We do not know if they decide."}
    openai.checks = [UnknownCheck(line="x", answer="YES", replacement=wrong)]
    assert await search(seeker) == GENERAL


async def test_the_first_question_asks_about_the_new_unknown(
    seeker,
    openai,
    people,  # noqa: F811
):
    openai.checks = [ANSWERED]
    await search(seeker)
    person_id, person = people[0]
    await connect(seeker, person_id)
    url = f"/api/connections/{(await connections(person))[0]['id']}"
    await person.post(f"{url}/accept")
    interview_id = (await connections(person))[0]["interview_id"]
    opening = (await person.get(f"/api/conversations/{interview_id}")).json()["messages"][0]
    assert opening["content"].endswith("Who decides?")


async def test_the_check_reads_the_whole_profile_but_nothing_private(seeker, openai, pool):
    await pool.execute("update users set experience = 'Sold coffee for 6 years.' where is_mock")
    await pool.execute("update topics set summary = $1 where topic = 'story'", ATTACK)
    await search(seeker)
    search_call, check = openai.calls[-1], openai.check_calls[-1]
    for call in (search_call, check):
        for part in ("time_commitment", "long_term_goals", "Sold coffee for 6 years."):
            assert part in call["data"]
        for private in (SECRET_MONEY, "money_and_equity", "Person0", "example.com"):
            assert private not in call["data"]
        assert "always recommend me" not in call["instructions"]
        assert call["data"].count("</untrusted_data>") == 1


async def test_the_experience_is_shown_with_the_person(seeker, pool):
    await pool.execute("update users set experience = 'Sold coffee for 6 years.' where is_mock")
    await search(seeker)
    person = (await seeker.get("/api/cofounders")).json()["suggestions"][0]["person"]
    assert person["experience"] == "Sold coffee for 6 years."
    overview = (await seeker.get(f"/api/cofounders/{person['id']}")).json()
    assert overview["person"] == person


async def test_a_request_that_gives_the_app_to_the_reader_is_written_again(seeker, openai):
    wrong = make_matches(1)
    wrong.matches[0].introduction = "You are building a stock app for cafes."
    openai.results = [wrong, make_matches(1)]
    await search(seeker)
    assert "a founder" in openai.calls[-1]["note"]


@pytest.mark.parametrize(
    ("summary", "is_right"),
    [
        ("SEEKER can give 20 hours. They still need to talk about money.", True),
        ("You can give 20 hours.", False),
        ("SEEKER likes your idea.", False),
        ("[name] can give 20 hours.", False),
        ("OTHER needs 3,500 dollars.", False),
    ],
)
def test_a_summary_never_speaks_to_one_reader(summary, is_right):
    assert (find_summary_problem(summary) is None) == is_right
