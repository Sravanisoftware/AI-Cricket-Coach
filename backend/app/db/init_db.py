from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.db.session import AsyncSessionLocal
from app.models.quiz import Quiz
from app.services.knowledge_service import KnowledgeService

logger = get_logger(__name__)

STARTER_QUIZZES = [
    {
        "title": "Batting Fundamentals & Dismissal Prevention",
        "category": "batting",
        "difficulty": "club",
        "questions_json": [
            {
                "id": 1,
                "question": "When a batter falls over to the off-side and gets bowled/LBW on the pads, what is the most common root cause?",
                "options": [
                    "Grip is too loose with the top hand",
                    "Back-and-across trigger moves too far across off-stump or front shoulder dips toward cover",
                    "Backlift is pointed toward fine leg",
                    "Standing too close to the wicketkeeper",
                ],
                "correct_index": 1,
                "explanation": "An excessive across-the-crease trigger or dipping front shoulder pulls the head outside off-stump, forcing the bat to swing across the line.",
                "source_title": "Batting Fundamentals & Technical Correction Guide",
            },
            {
                "id": 2,
                "question": "When should a batter's pre-delivery trigger movement finish?",
                "options": [
                    "After the ball bounces",
                    "At the moment of bat-ball contact",
                    "Before the bowler releases the ball",
                    "Only during spin overs",
                ],
                "correct_index": 2,
                "explanation": "Completing the trigger movement before ball release ensures the head and eyes are completely still when tracking the ball out of the hand.",
                "source_title": "Batting Fundamentals & Technical Correction Guide",
            },
            {
                "id": 3,
                "question": "To stop edging deliveries wide outside off-stump with hard hands, which coaching cue applies?",
                "options": [
                    "Play late, under your eyes, with soft bottom-hand pressure",
                    "Commit onto the front foot early regardless of length",
                    "Grip tighter with the bottom hand",
                    "Aim every drive square of third man",
                ],
                "correct_index": 0,
                "explanation": "Allowing the ball to come beneath the eyes and cushioning contact with soft bottom-hand pressure prevents reaching away from the body.",
                "source_title": "Batting Fundamentals & Technical Correction Guide",
            },
        ],
    },
    {
        "title": "MCC Laws & Pace Bowling Biomechanics",
        "category": "laws_of_cricket",
        "difficulty": "club",
        "questions_json": [
            {
                "id": 1,
                "question": "Under Law 36 (LBW), can a batter be given out if the ball pitches outside leg-stump?",
                "options": [
                    "Yes, if the batter offers no shot",
                    "Yes, if impact is in line with middle stump",
                    "No, a batter can never be out LBW if the ball pitches outside leg-stump",
                    "Only in T20 matches",
                ],
                "correct_index": 2,
                "explanation": "Law 36 strictly requires the ball to pitch in line between wicket and wicket or outside off-stump.",
                "source_title": "Laws of Cricket Quick Reference (MCC Essentials)",
            },
            {
                "id": 2,
                "question": "Why must pace bowlers avoid a 'mixed' bowling action?",
                "options": [
                    "It is illegal under MCC Law 21",
                    "Excessive shoulder-pelvis counter-rotation increases lumbar stress fracture risk",
                    "It prevents the ball from bouncing",
                    "It only works with the old ball",
                ],
                "correct_index": 1,
                "explanation": "Mixing a front-on lower body with a side-on upper body (or vice versa) causes excessive lumbar spine counter-rotation under high landing loads.",
                "source_title": "Pace Bowling Biomechanics, Variations & Workload Management",
            },
            {
                "id": 3,
                "question": "What is the recommended maximum week-over-week jump in bowling overs to manage acute-to-chronic workload?",
                "options": ["20–25%", "60–75%", "100%", "No limit if bowling off-spin"],
                "correct_index": 0,
                "explanation": "Limiting week-to-week bowling volume spikes to 20–25% helps protect developing and club pace bowlers from overuse injuries.",
                "source_title": "Pace Bowling Biomechanics, Variations & Workload Management",
            },
        ],
    },
]


async def seed_starter_quizzes(session: AsyncSession) -> int:
    """Insert starter curated quizzes if no public quizzes exist yet."""
    existing = await session.execute(select(Quiz.id).where(Quiz.user_id.is_(None)).limit(1))
    if existing.scalar_one_or_none() is not None:
        return 0

    for item in STARTER_QUIZZES:
        session.add(
            Quiz(
                user_id=None,
                title=item["title"],
                category=item["category"],
                difficulty=item["difficulty"],
                questions_json=item["questions_json"],
            )
        )
    await session.commit()
    return len(STARTER_QUIZZES)


async def run_startup_seeding() -> None:
    """Idempotently seed curated knowledge documents and starter quizzes."""
    async with AsyncSessionLocal() as session:
        quiz_count = await seed_starter_quizzes(session)
        indexed, skipped, _ = await KnowledgeService(session).seed_curated_knowledge_base()
        logger.info(
            "Startup seeding completed",
            extra={
                "extra_data": {
                    "quizzes_seeded": quiz_count,
                    "kb_indexed": indexed,
                    "kb_skipped": skipped,
                }
            },
        )
