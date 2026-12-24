import logging

from groq import AsyncGroq

from app.core.config import settings


logger = logging.getLogger(__name__)


client = AsyncGroq(
    api_key=settings.GROQ_API_KEY
)


def generate_fallback_commentary(delivery: dict) -> str:
    """
    Generate basic commentary when Groq is unavailable.
    """

    batter_runs = delivery.get("batter_runs", 0)
    total_runs = delivery.get("total_runs", 0)
    wicket_type = delivery.get("wicket_type")
    extra_type = delivery.get("extra_type")

    if wicket_type:
        return (
            f"WICKET! The batter is dismissed by "
            f"{wicket_type.replace('_', ' ')}. "
            f"The batting side loses a wicket."
        )

    if extra_type == "no_ball":
        return f"No ball! The delivery adds {total_runs} run(s)."

    if extra_type == "wide":
        return f"Wide ball! The batting side gets {total_runs} run(s)."

    if batter_runs == 6:
        return "SIX! A massive hit over the boundary!"

    if batter_runs == 4:
        return "FOUR! Beautifully struck to the boundary!"

    if total_runs == 0:
        return "A dot ball! The bowler keeps the batter quiet."

    return f"{total_runs} run(s) from the delivery."


async def generate_ball_commentary(delivery: dict) -> dict:
    """
    Generate AI commentary for one cricket delivery.

    Returns:
        commentary_text
        provider
        model_name
    """

    if not settings.GROQ_API_KEY:
        return {
            "commentary_text": generate_fallback_commentary(delivery),
            "provider": "fallback",
            "model_name": None
        }

    prompt = f"""
You are an expert cricket commentator for Krikbuzz Live.

Generate exciting, natural and professional cricket commentary
for the following delivery.

Match information:
- Batting team: {delivery.get("batting_team", "Unknown")}
- Bowling team: {delivery.get("bowling_team", "Unknown")}
- Batter: {delivery.get("striker_name", "Unknown")}
- Non-striker: {delivery.get("non_striker_name", "Unknown")}
- Bowler: {delivery.get("bowler_name", "Unknown")}

Delivery information:
- Over: {delivery.get("over_number", 0)}
- Ball: {delivery.get("ball_in_over", 0)}
- Batter runs: {delivery.get("batter_runs", 0)}
- Extra runs: {delivery.get("extra_runs", 0)}
- Total runs: {delivery.get("total_runs", 0)}
- Extra type: {delivery.get("extra_type")}
- Wicket type: {delivery.get("wicket_type")}

Current score:
- Runs: {delivery.get("score", 0)}
- Wickets: {delivery.get("wickets", 0)}
- Legal balls: {delivery.get("legal_balls", 0)}

Instructions:
1. Write only 1 or 2 sentences.
2. Make the commentary engaging and realistic.
3. Match the excitement to the delivery outcome.
4. Do not invent player statistics or match events.
5. Do not contradict the supplied score or delivery details.
6. Do not include markdown or headings.
7. Return only the commentary text.
"""

    try:

        response = await client.chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a professional live cricket "
                        "commentator. Only use supplied facts."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.6,
            max_completion_tokens=512,
            reasoning_effort="low",
            include_reasoning=False
        )

        commentary_text = response.choices[0].message.content

        if not commentary_text or not commentary_text.strip():
            raise ValueError("Groq returned empty commentary")

        return {
            "commentary_text": commentary_text.strip(),
            "provider": "groq",
            "model_name": settings.GROQ_MODEL
        }

    except Exception as error:

        logger.warning(
            "Groq commentary generation failed: %s - %s",
            type(error).__name__,
            str(error)
        )

        return {
            "commentary_text": generate_fallback_commentary(delivery),
            "provider": "fallback",
            "model_name": None
        }
