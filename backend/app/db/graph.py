from collections.abc import Iterable
from contextlib import contextmanager

from neo4j import GraphDatabase

from app.core.config import get_settings


settings = get_settings()
driver = GraphDatabase.driver(settings.neo4j_uri, auth=(settings.neo4j_user, settings.neo4j_password))


@contextmanager
def neo4j_session():
    session = driver.session()
    try:
        yield session
    finally:
        session.close()


def initialize_semantic_graph() -> None:
    constraints = [
        "CREATE CONSTRAINT level_id IF NOT EXISTS FOR (l:Level) REQUIRE l.id IS UNIQUE",
        "CREATE CONSTRAINT subject_name IF NOT EXISTS FOR (s:Subject) REQUIRE s.name IS UNIQUE",
        "CREATE CONSTRAINT hurdle_id IF NOT EXISTS FOR (h:Hurdle) REQUIRE h.id IS UNIQUE",
        "CREATE CONSTRAINT powerup_id IF NOT EXISTS FOR (p:PowerUp) REQUIRE p.id IS UNIQUE",
        "CREATE CONSTRAINT role_name IF NOT EXISTS FOR (r:Role) REQUIRE r.name IS UNIQUE",
        "CREATE CONSTRAINT plan_name IF NOT EXISTS FOR (p:SubscriptionPlan) REQUIRE p.name IS UNIQUE",
    ]
    levels = [
        {"id": 4, "name": "Forest Gate", "stage": "forest", "difficulty": "basic"},
        {"id": 5, "name": "Deep Forest", "stage": "forest", "difficulty": "intermediate"},
        {"id": 6, "name": "Island River", "stage": "river", "difficulty": "elementary"},
        {"id": 8, "name": "Boarding Challenge", "stage": "island", "difficulty": "elementary 8"},
        {"id": 9, "name": "Navigator Challenge", "stage": "island", "difficulty": "elementary 9"},
        {"id": 10, "name": "XR Hill", "stage": "hill", "difficulty": "advanced"},
    ]
    subjects = ["Mathematics", "Science", "Navigation", "Environment", "Technology"]
    hurdles = [
        ("forest_math", "Solve math hurdle to open the forest path", 4, "Mathematics"),
        ("forest_science", "Send away dynazor birds with science", 5, "Science"),
        ("boat_pass", "Earn boat access across the river", 8, "Mathematics"),
        ("navigator", "Choose the correct island direction", 9, "Navigation"),
        ("animal_shield", "Activate animal shield", 10, "Science"),
    ]
    powerups = [("flying_carpet", "Speed boost for tough questions"), ("animal_shield", "Temporary protection")]
    roles = [
        ("student", "Can play subscribed/free levels and track score"),
        ("teacher", "Can supervise group learning"),
        ("admin", "Can manage users and subscriptions"),
    ]
    plans = [("free", 6), ("school", 10), ("premium", 10), ("enterprise", 10)]

    with neo4j_session() as session:
        for statement in constraints:
            session.run(statement)
        for level in levels:
            session.run("MERGE (l:Level {id: $id}) SET l += $props", id=level["id"], props=level)
        for subject in subjects:
            session.run("MERGE (:Subject {name: $name})", name=subject)
        for hurdle_id, description, level_id, subject in hurdles:
            session.run(
                """
                MATCH (l:Level {id: $level_id})
                MERGE (s:Subject {name: $subject})
                MERGE (h:Hurdle {id: $hurdle_id})
                SET h.description = $description
                MERGE (l)-[:HAS_HURDLE]->(h)
                MERGE (h)-[:ASKS_SUBJECT]->(s)
                """,
                level_id=level_id,
                subject=subject,
                hurdle_id=hurdle_id,
                description=description,
            )
        for powerup_id, description in powerups:
            session.run("MERGE (p:PowerUp {id: $id}) SET p.description = $description", id=powerup_id, description=description)
        session.run(
            """
            MATCH (carpet:PowerUp {id: 'flying_carpet'}), (science:Subject {name: 'Science'})
            MERGE (carpet)-[:REQUIRES_TOUGH_QUESTION]->(science)
            """
        )
        for role_name, description in roles:
            session.run("MERGE (r:Role {name: $name}) SET r.description = $description", name=role_name, description=description)
        for plan_name, max_level in plans:
            session.run("MERGE (p:SubscriptionPlan {name: $name}) SET p.maxLevel = $max_level", name=plan_name, max_level=max_level)
        session.run(
            """
            MATCH (student:Role {name: 'student'}), (free:SubscriptionPlan {name: 'free'})
            MERGE (student)-[:DEFAULT_PLAN]->(free)
            """
        )
        session.run(
            """
            MATCH (admin:Role {name: 'admin'}), (enterprise:SubscriptionPlan {name: 'enterprise'})
            MERGE (admin)-[:MANAGES]->(enterprise)
            """
        )
        _seed_extended_graph(session)


def _seed_extended_graph(session) -> None:
    regions = [
        ("forest", "Forest exploration with math and science hurdles"),
        ("river", "River crossings and boat navigation"),
        ("island", "Navigator island STEM challenges"),
        ("xr_hill", "XR holographic learning summit"),
    ]
    for region_id, description in regions:
        session.run(
            "MERGE (r:Region {id: $id}) SET r.description = $description",
            id=region_id,
            description=description,
        )
    session.run(
        """
        MATCH (forest:Region {id: 'forest'}), (river:Region {id: 'river'})
        MERGE (forest)-[:LEADS_TO]->(river)
        """
    )
    session.run(
        """
        MATCH (river:Region {id: 'river'}), (island:Region {id: 'island'})
        MERGE (river)-[:LEADS_TO]->(island)
        """
    )
    session.run(
        """
        MATCH (island:Region {id: 'island'}), (hill:Region {id: 'xr_hill'})
        MERGE (island)-[:LEADS_TO]->(hill)
        """
    )
    subjects = ["Mathematics", "Science", "STEM", "Logic", "Geography", "Navigation"]
    for subject in subjects:
        session.run("MERGE (:Subject {name: $name})", name=subject)
    difficulties = ["beginner", "standard", "advanced", "expert"]
    for difficulty in difficulties:
        session.run("MERGE (:Difficulty {name: $name})", name=difficulty)
    for level in [4, 5, 6, 8, 9, 10]:
        session.run(
            """
            MATCH (l:Level {id: $level})
            MERGE (p:LearningPath {id: $path_id})
            SET p.name = $path_name
            MERGE (l)-[:ON_PATH]->(p)
            """,
            level=level,
            path_id=f"path_level_{level}",
            path_name=f"Level {level} progression",
        )


def student_learning_path(player_id: str, level: int) -> list[dict]:
    with neo4j_session() as session:
        rows = session.run(
            """
            MATCH (l:Level {id: $level})-[:ON_PATH]->(p:LearningPath)
            OPTIONAL MATCH (l)-[:HAS_HURDLE]->(h:Hurdle)-[:ASKS_SUBJECT]->(s:Subject)
            RETURN p.name AS path, collect(DISTINCT s.name) AS subjects
            """,
            level=level,
        )
        return [{"player_id": player_id, "path": row["path"], "subjects": row["subjects"]} for row in rows]


def record_knowledge_gap(player_id: str, subject: str, level: int) -> None:
    with neo4j_session() as session:
        session.run(
            """
            MERGE (student:Student {id: $player_id})
            MERGE (subject:Subject {name: $subject})
            MERGE (gap:KnowledgeGap {id: $gap_id})
            SET gap.level = $level, gap.updatedAt = datetime()
            MERGE (student)-[:HAS_GAP]->(gap)-[:IN_SUBJECT]->(subject)
            """,
            player_id=player_id,
            subject=subject,
            level=level,
            gap_id=f"{player_id}:{subject}:{level}",
        )


def recommend_subjects_for_level(level: int) -> list[str]:
    with neo4j_session() as session:
        rows: Iterable[dict] = session.run(
            """
            MATCH (:Level {id: $level})-[:HAS_HURDLE]->(:Hurdle)-[:ASKS_SUBJECT]->(s:Subject)
            RETURN s.name AS subject
            ORDER BY s.name
            """,
            level=level,
        )
        return [row["subject"] for row in rows]
