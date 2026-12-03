import json
import re
from typing import List, Dict, Any, Optional
from pydantic import ValidationError
from app.schemas import ZenoTurnResponse, MorphResponse, FeynmanCheckResponse, NextAction
from app.services.ollama_client import OllamaClient

MODE_INSTRUCTIONS: Dict[str, str] = {
    "quick": "Mode: QUICK. Give a crisp, high-signal explanation and at most 1 compact widget.",
    "deep": "Mode: DEEP DIVE. Provide thorough first-principles reasoning, edge cases, and 1-2 rich widgets.",
    "visual": "Mode: VISUAL FIRST. Prioritize a clean 'mermaid' flowchart or 'chart' widget alongside a concise explanation.",
    "exam": "Mode: EXAM PREP. Focus on high-yield concepts, common traps, and include a 'quiz' or 'flashcards' widget.",
    "practice": "Mode: PRACTICE. Include a hands-on 'quiz', 'spot_the_flaw', or 'step_solver' widget.",
    "socratic": "Mode: SOCRATIC. Guide the learner with targeted questions and a 'spot_the_flaw' or 'quiz' check.",
    "code": "Mode: CODE LAB. Focus on clean, runnable code examples and include a 'code_lab' or 'spot_the_flaw' widget.",
    "auto": "Mode: ADAPTIVE. Choose the best 1-2 widgets for the user's question.",
}

DEFAULT_NEXT_ACTIONS = [
    NextAction(label="Visual Flow", intent="visualize", prompt="Turn this into a clean architecture flowchart."),
    NextAction(label="Catch My Lie", intent="flaw", prompt="Give me a 1-bug Spot-the-Flaw challenge on this topic."),
    NextAction(label="What-If Sim", intent="sim", prompt="Launch an interactive parameter simulation for this concept."),
    NextAction(label="Boss Fight (5Q)", intent="boss", prompt="Start a 5-question adaptive Boss Fight sprint on this topic."),
]

def repair_json_string(raw: str) -> str:
    text = raw.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, re.IGNORECASE)
    if fence_match:
        text = fence_match.group(1).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        text = text[start : end + 1]
    text = re.sub(r",\s*([}\]])", r"\1", text)
    return text

def parse_or_fallback_zeno_turn(
    raw: str,
    mode_used: str = "quick",
    depth_level: str = "student",
) -> ZenoTurnResponse:
    try:
        return ZenoTurnResponse.model_validate_json(raw)
    except (ValidationError, ValueError):
        pass

    try:
        repaired = repair_json_string(raw)
        data = json.loads(repaired)
        if isinstance(data, dict):
            data.setdefault("mode_used", mode_used)
            data.setdefault("depth_level", depth_level)
            if not data.get("next_actions"):
                data["next_actions"] = [a.model_dump() for a in DEFAULT_NEXT_ACTIONS]
            return ZenoTurnResponse.model_validate(data)
    except Exception:
        pass

    clean_md = raw.strip() or "I could not generate a structured response, please try again."
    return ZenoTurnResponse(
        title="ZENO Study Note",
        mode_used=mode_used,
        depth_level=depth_level,
        learning_objectives=[],
        explanation_md=clean_md,
        concept_chips=[],
        widgets=[],
        next_actions=DEFAULT_NEXT_ACTIONS,
    )

async def generate_structured_turn(
    user_message: str,
    mode: str = "auto",
    depth_level: str = "student",
    memory_snippets: Optional[List[str]] = None,
    doc_snippets: Optional[List[str]] = None,
) -> ZenoTurnResponse:
    mode_hint = MODE_INSTRUCTIONS.get(mode, MODE_INSTRUCTIONS["auto"])
    memory_block = ""
    if memory_snippets:
        memory_block = "\nLearner Memory (reinforce gently if relevant):\n- " + "\n- ".join(memory_snippets[:3])
    doc_block = ""
    if doc_snippets:
        doc_block = "\nUploaded Notes Context:\n" + "\n---\n".join(doc_snippets[:3])

    system_prompt = (
        "You are ZENO AI, an autonomous Generative-UI Learning Studio.\n"
        f"{mode_hint}\n"
        f"Target Depth Level: {depth_level}.\n"
        "Respond ONLY with valid JSON matching the ZenoTurnResponse schema.\n"
        "Rules:\n"
        "- Use crisp Markdown with KaTeX ($...$ or $$...$$) and wrap key terms in [[Concept Name]] in explanation_md.\n"
        "- Include 1-2 relevant widgets maximum from: mermaid, quiz, spot_the_flaw, interactive_sim, chart, code_lab, flashcards, comparison_table, timeline, step_solver.\n"
        "- For quiz: data = {question, options: [4 strings], correct_index: 0-3, explanation}.\n"
        "- For spot_the_flaw: data = {language, segments: [6-10 strings], flaw_index, why_its_wrong, corrected_segment}.\n"
        "- For mermaid: data = {code: 'flowchart TD\\n...'}.\n"
        "- For interactive_sim: data = {sim_type: 'formula_curve_lab'|'algo_stepper_lab'|'tradeoff_sandbox_lab', ...}.\n"
        f"{memory_block}{doc_block}"
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_message},
    ]

    try:
        resp = await OllamaClient.chat(
            messages=messages,
            temperature=0.25,
            num_predict=1600,
            format_type=ZenoTurnResponse.model_json_schema(),
        )
        raw_content = resp.get("message", {}).get("content", "")
        return parse_or_fallback_zeno_turn(raw_content, mode_used=mode, depth_level=depth_level)
    except Exception as exc:
        return ZenoTurnResponse(
            title="Local Ollama Offline",
            mode_used=mode,
            depth_level=depth_level,
            learning_objectives=[],
            explanation_md=(
                f"Ollama is currently unreachable ({str(exc)}).\n\n"
                "Start it with `ollama serve` and ensure `qwen2.5:7b` is pulled (`ollama pull qwen2.5:7b`)."
            ),
            concept_chips=[],
            widgets=[],
            next_actions=DEFAULT_NEXT_ACTIONS,
        )

async def morph_explanation(
    topic: str,
    explanation_md: str,
    target_depth: str,
) -> MorphResponse:
    system_prompt = (
        "Rewrite the given explanation to match the target depth level. "
        "Keep KaTeX math ($...$) and [[Concept Chips]] intact. Return ONLY JSON matching MorphResponse."
    )
    messages = [
        {"role": "system", "content": system_prompt},
        {
            "role": "user",
            "content": f"Topic: {topic}\nTarget depth: {target_depth}\n\nOriginal:\n{explanation_md}",
        },
    ]
    try:
        resp = await OllamaClient.chat(
            messages=messages,
            temperature=0.25,
            num_predict=1024,
            format_type=MorphResponse.model_json_schema(),
        )
        raw = resp.get("message", {}).get("content", "")
        return MorphResponse.model_validate_json(repair_json_string(raw))
    except Exception:
        return MorphResponse(depth_level=target_depth, explanation_md=explanation_md)

async def evaluate_feynman(
    concept: str,
    reference_explanation: str,
    user_explanation: str,
) -> FeynmanCheckResponse:
    system_prompt = (
        "Grade the user's 2-sentence Feynman teach-back against the reference explanation. "
        "Return ONLY JSON with clarity_score (0-100), nailed_it (1 sentence), missing_piece (1 sentence)."
    )
    messages = [
        {"role": "system", "content": system_prompt},
        {
            "role": "user",
            "content": f"Concept: {concept}\nReference: {reference_explanation[:1200]}\nUser Teach-Back: {user_explanation}",
        },
    ]
    try:
        resp = await OllamaClient.chat(
            messages=messages,
            temperature=0.2,
            num_predict=400,
            format_type=FeynmanCheckResponse.model_json_schema(),
        )
        raw = resp.get("message", {}).get("content", "")
        return FeynmanCheckResponse.model_validate_json(repair_json_string(raw))
    except Exception:
        return FeynmanCheckResponse(
            clarity_score=70,
            nailed_it="You captured the core idea in your own words.",
            missing_piece="Try connecting it to a concrete example or edge case.",
        )

