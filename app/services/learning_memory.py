import uuid
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from app.db import get_connection

def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

class LearningMemoryService:
    @staticmethod
    def upsert_concept_node(
        term: str,
        parent_topic: str = "General",
        micro_def: str = "",
        mastery_status: str = "exploring",
    ) -> Dict[str, Any]:
        conn = get_connection()
        try:
            now = _now_iso()
            score_map = {"exploring": 0.4, "mastered": 1.0, "misconception": 0.15}
            score = score_map.get(mastery_status, 0.4)
            with conn:
                existing = conn.execute(
                    "SELECT id, mastery_status FROM concept_nodes WHERE LOWER(term) = LOWER(?)",
                    (term,),
                ).fetchone()
                if existing:
                    node_id = existing["id"]
                    conn.execute(
                        """
                        UPDATE concept_nodes
                        SET parent_topic = COALESCE(NULLIF(?, ''), parent_topic),
                            micro_def = COALESCE(NULLIF(?, ''), micro_def),
                            mastery_status = ?,
                            mastery_score = ?,
                            updated_at = ?
                        WHERE id = ?
                        """,
                        (parent_topic, micro_def, mastery_status, score, now, node_id),
                    )
                else:
                    node_id = str(uuid.uuid4())
                    conn.execute(
                        """
                        INSERT INTO concept_nodes (id, term, parent_topic, micro_def, mastery_status, mastery_score, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (node_id, term, parent_topic, micro_def, mastery_status, score, now),
                    )
            return {"id": node_id, "term": term, "mastery_status": mastery_status}
        finally:
            conn.close()

    @staticmethod
    def add_concept_edge(source_term: str, target_term: str, relation: str = "relates_to") -> None:
        if not source_term or not target_term or source_term.lower() == target_term.lower():
            return
        src = LearningMemoryService.upsert_concept_node(source_term)
        tgt = LearningMemoryService.upsert_concept_node(target_term)
        conn = get_connection()
        try:
            with conn:
                exists = conn.execute(
                    "SELECT id FROM concept_edges WHERE source_id = ? AND target_id = ?",
                    (src["id"], tgt["id"]),
                ).fetchone()
                if not exists:
                    conn.execute(
                        "INSERT INTO concept_edges (id, source_id, target_id, relation, created_at) VALUES (?, ?, ?, ?, ?)",
                        (str(uuid.uuid4()), src["id"], tgt["id"], relation, _now_iso()),
                    )
        finally:
            conn.close()

    @staticmethod
    def get_constellation() -> Dict[str, Any]:
        conn = get_connection()
        try:
            nodes = [
                dict(r)
                for r in conn.execute(
                    "SELECT id, term, parent_topic, micro_def, mastery_status, mastery_score, updated_at FROM concept_nodes ORDER BY updated_at DESC LIMIT 80"
                ).fetchall()
            ]
            edges = [
                dict(r)
                for r in conn.execute(
                    "SELECT id, source_id, target_id, relation FROM concept_edges LIMIT 150"
                ).fetchall()
            ]
            return {"nodes": nodes, "edges": edges}
        finally:
            conn.close()

    @staticmethod
    def record_quiz_attempt(
        topic: str,
        question: str,
        selected_option: str,
        correct_option: str,
        confidence: str,
        is_correct: bool,
        correction: Optional[str] = None,
    ) -> Dict[str, Any]:
        conn = get_connection()
        try:
            now = _now_iso()
            attempt_id = str(uuid.uuid4())
            blind_spot = confidence == "certain" and not is_correct
            with conn:
                conn.execute(
                    """
                    INSERT INTO quiz_attempts (id, topic, question, selected_option, correct_option, confidence, is_correct, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (attempt_id, topic, question, selected_option, correct_option, confidence, int(is_correct), now),
                )
                if blind_spot:
                    conn.execute(
                        """
                        INSERT INTO misconceptions (id, topic, concept, wrong_belief, correction, resolved, created_at)
                        VALUES (?, ?, ?, ?, ?, 0, ?)
                        """,
                        (str(uuid.uuid4()), topic, topic, selected_option, correction or correct_option, now),
                    )
            LearningMemoryService.upsert_concept_node(
                term=topic,
                mastery_status="misconception" if blind_spot else ("mastered" if is_correct else "exploring"),
            )
            return {"id": attempt_id, "blind_spot_detected": blind_spot}
        finally:
            conn.close()

    @staticmethod
    def add_flashcard(topic: str, front: str, back: str, source_type: str = "manual") -> Dict[str, Any]:
        conn = get_connection()
        try:
            card_id = str(uuid.uuid4())
            with conn:
                conn.execute(
                    "INSERT INTO flashcards_deck (id, topic, front, back, source_type, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (card_id, topic, front, back, source_type, _now_iso()),
                )
            return {"id": card_id, "topic": topic, "front": front, "back": back}
        finally:
            conn.close()

    @staticmethod
    def list_flashcards() -> List[Dict[str, Any]]:
        conn = get_connection()
        try:
            return [
                dict(r)
                for r in conn.execute(
                    "SELECT id, topic, front, back, source_type, created_at FROM flashcards_deck ORDER BY created_at DESC LIMIT 100"
                ).fetchall()
            ]
        finally:
            conn.close()

    @staticmethod
    def get_relevant_memory_snippets(query: str, limit: int = 3) -> List[str]:
        conn = get_connection()
        try:
            snippets: List[str] = []
            misconceptions = conn.execute(
                "SELECT topic, wrong_belief, correction FROM misconceptions WHERE resolved = 0 ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
            for m in misconceptions:
                snippets.append(f"Past misconception on {m['topic']}: thought '{m['wrong_belief']}', actually '{m['correction']}'.")
            if len(snippets) < limit:
                nodes = conn.execute(
                    "SELECT term, mastery_status FROM concept_nodes ORDER BY updated_at DESC LIMIT ?",
                    (limit - len(snippets),),
                ).fetchall()
                for n in nodes:
                    snippets.append(f"Concept '{n['term']}' status: {n['mastery_status']}.")
            return snippets[:limit]
        finally:
            conn.close()

    @staticmethod
    def clear_learning_memory() -> None:
        conn = get_connection()
        try:
            with conn:
                conn.executescript(
                    """
                    DELETE FROM concept_edges;
                    DELETE FROM concept_nodes;
                    DELETE FROM quiz_attempts;
                    DELETE FROM misconceptions;
                    DELETE FROM flashcards_deck;
                    """
                )
        finally:
            conn.close()

