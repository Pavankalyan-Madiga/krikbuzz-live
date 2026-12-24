import asyncio

from app.services.ai_commentary_service import generate_ball_commentary


async def main():

    sample_delivery = {
        "batting_team": "India",
        "bowling_team": "Australia",
        "striker_name": "Virat Kohli",
        "non_striker_name": "Shubman Gill",
        "bowler_name": "Mitchell Starc",
        "over_number": 2,
        "ball_in_over": 3,
        "batter_runs": 4,
        "extra_runs": 0,
        "total_runs": 4,
        "extra_type": None,
        "wicket_type": None,
        "score": 20,
        "wickets": 2,
        "legal_balls": 15
    }

    print("Generating AI cricket commentary...\n")

    result = await generate_ball_commentary(sample_delivery)

    print("Provider:", result["provider"])
    print("Model:", result["model_name"])
    print("Commentary:", result["commentary_text"])


if __name__ == "__main__":
    asyncio.run(main())
