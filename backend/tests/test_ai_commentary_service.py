from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.ai_commentary_service import (
    generate_fallback_commentary,
    generate_ball_commentary
)
from app.core.config import settings


@pytest.mark.parametrize(
    "delivery, expected",
    [
        (
            {"wicket_type": "caught_and_bowled"},
            "WICKET! The batter is dismissed by caught and bowled. "
            "The batting side loses a wicket."
        ),
        (
            {"extra_type": "no_ball", "total_runs": 2},
            "No ball! The delivery adds 2 run(s)."
        ),
        (
            {"extra_type": "wide", "total_runs": 1},
            "Wide ball! The batting side gets 1 run(s)."
        ),
        (
            {"batter_runs": 6},
            "SIX! A massive hit over the boundary!"
        ),
        (
            {"batter_runs": 4},
            "FOUR! Beautifully struck to the boundary!"
        ),
        (
            {"total_runs": 0},
            "A dot ball! The bowler keeps the batter quiet."
        ),
        (
            {"total_runs": 3},
            "3 run(s) from the delivery."
        ),
        (
            {},
            "A dot ball! The bowler keeps the batter quiet."
        )
    ]
)
def test_generate_fallback_commentary(delivery, expected):
    result = generate_fallback_commentary(delivery)

    assert result == expected


@pytest.mark.asyncio
async def test_generate_ball_commentary_without_groq_key():
    delivery = {
        "batter_runs": 4,
        "total_runs": 4
    }

    with patch.object(settings, "GROQ_API_KEY", ""):
        result = await generate_ball_commentary(delivery)

    assert result == {
        "commentary_text": (
            "FOUR! Beautifully struck to the boundary!"
        ),
        "provider": "fallback",
        "model_name": None
    }


@pytest.mark.asyncio
async def test_generate_ball_commentary_groq_success():
    delivery = {
        "batting_team": "India",
        "bowling_team": "Australia",
        "striker_name": "Virat Kohli",
        "non_striker_name": "Rohit Sharma",
        "bowler_name": "Pat Cummins",
        "over_number": 1,
        "ball_in_over": 1,
        "batter_runs": 4,
        "extra_runs": 0,
        "total_runs": 4,
        "extra_type": None,
        "wicket_type": None,
        "score": 4,
        "wickets": 0,
        "legal_balls": 1
    }

    response = MagicMock()
    response.choices[0].message.content = (
        "Kohli drives beautifully through the covers for four!"
    )

    mock_create = AsyncMock(return_value=response)

    with (
        patch.object(settings, "GROQ_API_KEY", "test-api-key"),
        patch.object(settings, "GROQ_MODEL", "test-model"),
        patch(
            "app.services.ai_commentary_service.client.chat.completions.create",
            new=mock_create
        )
    ):
        result = await generate_ball_commentary(delivery)

    assert result == {
        "commentary_text": (
            "Kohli drives beautifully through the covers for four!"
        ),
        "provider": "groq",
        "model_name": "test-model"
    }

    mock_create.assert_awaited_once()


@pytest.mark.asyncio
async def test_generate_ball_commentary_empty_groq_response():
    delivery = {
        "batter_runs": 6,
        "total_runs": 6
    }

    response = MagicMock()
    response.choices[0].message.content = "   "

    mock_create = AsyncMock(return_value=response)

    with (
        patch.object(settings, "GROQ_API_KEY", "test-api-key"),
        patch(
            "app.services.ai_commentary_service.client.chat.completions.create",
            new=mock_create
        )
    ):
        result = await generate_ball_commentary(delivery)

    assert result == {
        "commentary_text": (
            "SIX! A massive hit over the boundary!"
        ),
        "provider": "fallback",
        "model_name": None
    }


@pytest.mark.asyncio
async def test_generate_ball_commentary_groq_exception():
    delivery = {
        "batter_runs": 2,
        "total_runs": 2
    }

    mock_create = AsyncMock(
        side_effect=Exception("Groq API unavailable")
    )

    with (
        patch.object(settings, "GROQ_API_KEY", "test-api-key"),
        patch(
            "app.services.ai_commentary_service.client.chat.completions.create",
            new=mock_create
        )
    ):
        result = await generate_ball_commentary(delivery)

    assert result == {
        "commentary_text": "2 run(s) from the delivery.",
        "provider": "fallback",
        "model_name": None
    }

    mock_create.assert_awaited_once()
