import json
import logging
import os
import re
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

import chess
import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


def _extract_json_block(text: str) -> Dict[str, Any]:
    start = text.find("{")
    end = text.rfind("}") + 1
    if start == -1 or end <= start:
        raise ValueError("No JSON object found in model output")
    return json.loads(text[start:end])


def _guardrail_no_spoiler(text: str, best_san: str, best_uci: str, hint_level: int) -> str:
    """Prevent the LLM from spoiling the best move before hint_level >= 2."""
    if hint_level >= 2 or not text:
        return text
    clean = text
    for secret in {best_san, best_san.rstrip("+#"), best_uci}:
        if secret and len(secret) >= 2:
            pattern = re.compile(rf"\b{re.escape(secret)}\b")
            if pattern.search(clean):
                clean = pattern.sub("[the key move]", clean)
    return clean


class AIProvider(ABC):
    name: str = "base"

    @abstractmethod
    async def complete_json(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        pass


class GeminiProvider(AIProvider):
    name = "gemini"

    def __init__(self, api_key: str, model: Optional[str] = None):
        self.api_key = api_key
        self.model = model or "gemini-2.5-flash"

    async def complete_json(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.35},
        }
        async with httpx.AsyncClient() as client:
            res = await client.post(url, json=payload, timeout=30.0)
            res.raise_for_status()
            data = res.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            return _extract_json_block(text)


class OpenAIProvider(AIProvider):
    name = "openai"

    def __init__(self, api_key: str, model: Optional[str] = None):
        self.api_key = api_key
        self.model = model or "gpt-4o-mini"

    async def complete_json(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        payload = {
            "model": self.model,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.35,
        }
        async with httpx.AsyncClient() as client:
            res = await client.post("https://api.openai.com/v1/chat/completions", headers=headers, json=payload, timeout=30.0)
            res.raise_for_status()
            text = res.json()["choices"][0]["message"]["content"]
            return _extract_json_block(text)


class ClaudeProvider(AIProvider):
    name = "claude"

    def __init__(self, api_key: str, model: Optional[str] = None):
        self.api_key = api_key
        self.model = model or "claude-3-5-haiku-latest"

    async def complete_json(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        payload = {
            "model": self.model,
            "max_tokens": 900,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_prompt}],
        }
        async with httpx.AsyncClient() as client:
            res = await client.post("https://api.anthropic.com/v1/messages", headers=headers, json=payload, timeout=30.0)
            res.raise_for_status()
            text = res.json()["content"][0]["text"]
            return _extract_json_block(text)


class OllamaProvider(AIProvider):
    name = "ollama"

    def __init__(self, base_url: str, model: Optional[str] = None):
        self.base_url = base_url.rstrip("/")
        self.model = model or "llama3.1"

    async def complete_json(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        payload = {
            "model": self.model,
            "stream": False,
            "format": "json",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        async with httpx.AsyncClient() as client:
            res = await client.post(f"{self.base_url}/api/chat", json=payload, timeout=45.0)
            res.raise_for_status()
            text = res.json()["message"]["content"]
            return _extract_json_block(text)


class DeterministicSocraticCoach:
    """Zero-key deterministic pedagogical engine built strictly from python-chess & Stockfish evidence."""

    name = "deterministic"

    MOTIF_QUESTIONS = {
        "fork": "There is a double-attack geometry on the board. Which move attacks two high-value or undefended targets simultaneously?",
        "pin": "Look at the alignment along a rank, file, or diagonal. Which enemy piece is pinned or can be pinned to a more valuable target?",
        "skewer": "Notice how two valuable opponent pieces sit on the same line. How can a sliding piece force the front one to move and win the piece behind it?",
        "back_rank_weakness": "Check the back rank! One side's king has no escape square (luft). How do you exploit or prevent a back-rank checkmate threat?",
        "hanging_piece": "Before committing to a quiet plan, scan for undefended pieces. Which piece is loose or overloaded right now?",
        "missed_mate": "Your opponent's king is dangerously exposed—there is a forcing mating net! Check every check and capture first.",
        "missed_check": "Always calculate checks first. What happens if you deliver a forcing check before consolidating?",
        "missed_capture": "An opponent piece or pawn was left insufficiently defended. Which forcing capture wins material or tempo?",
    }

    def opening_prompt(
        self,
        fen: str,
        played_san: Optional[str],
        best_san: str,
        motifs: List[str],
        hint_level: int = 0,
    ) -> Dict[str, Any]:
        board = chess.Board(fen)
        turn_label = "White" if board.turn == chess.WHITE else "Black"
        primary = motifs[0] if motifs else "positional_precision"

        if hint_level == 0:
            question = self.MOTIF_QUESTIONS.get(
                primary,
                f"It's {turn_label} to move.{' You played ' + played_san + ', which gave away momentum.' if played_san else ''} Look at the highlighted squares—what is the sharpest forcing move or defensive improvement here?",
            )
            return {
                "message": question,
                "concept": primary.replace("_", " ").title(),
                "provider": self.name,
            }

        if hint_level == 1:
            try:
                move_obj = board.parse_san(best_san)
                piece = board.piece_at(move_obj.from_square)
                piece_name = chess.piece_name(piece.piece_type) if piece else "piece"
                dest_file = chess.square_name(move_obj.to_square)[0]
                return {
                    "message": f"Hint: Focus on moving your **{piece_name}** toward the **{dest_file}-file** (highlighted on the board). Try dragging a candidate move onto the board to test it!",
                    "concept": primary.replace("_", " ").title(),
                    "provider": self.name,
                }
            except Exception:
                return {
                    "message": f"Hint: Look closely at forcing Checks, Captures, and Threats involving the highlighted squares.",
                    "concept": primary.replace("_", " ").title(),
                    "provider": self.name,
                }

        return {
            "message": f"The engine's strongest continuation here is **{best_san}**, addressing the **{primary.replace('_', ' ')}** motif directly. Play it on the board or unlock Shadow Replay to practice converting this position!",
            "concept": primary.replace("_", " ").title(),
            "provider": self.name,
        }

    def candidate_feedback(self, candidate_eval: Dict[str, Any], motifs: List[str]) -> Dict[str, Any]:
        cand_san = candidate_eval["candidate_san"]
        if candidate_eval["is_accepted"]:
            return {
                "message": f"Spot on! **{cand_san}** finds the core idea (only {candidate_eval['win_prob_loss']}% win-chance difference vs engine top choice). You've unlocked **Shadow Replay** for this critical moment!",
                "solved": True,
                "provider": self.name,
            }

        ref_line = " ".join(candidate_eval.get("refutation_pv_san", [])[:4])
        loss = candidate_eval["win_prob_loss"]
        primary = motifs[0].replace("_", " ") if motifs else "tactical threat"
        ref_text = f" After **{cand_san}**, the refutation is **{ref_line}**" if ref_line else f" **{cand_san}** misses the key idea"
        return {
            "message": f"Not quite —{ref_text} (costing ~{loss}% winning chances). Look again at the **{primary}** on the highlighted squares and test another move!",
            "solved": False,
            "provider": self.name,
        }

    def answer_question(self, question: str, fen: str, motifs: List[str], dna_summary: Dict[str, Any]) -> Dict[str, Any]:
        q_low = question.lower()
        weakest = (dna_summary or {}).get("weakest_axis", "tactical_vision").replace("_", " ")
        triggers = (dna_summary or {}).get("behavioral_triggers", [])
        trigger_note = f" Also note from your Chess DNA: {triggers[0]['detail']}" if triggers else ""

        if "why" in q_low or "weak" in q_low or "dna" in q_low or "blunder" in q_low:
            msg = (
                f"In this position, the primary theme is **{motifs[0].replace('_', ' ') if motifs else 'piece coordination'}**. "
                f"Across your recent games, your lowest-scoring Chess DNA axis is **{weakest}**.{trigger_note} "
                f"Try dragging your candidate move on the board so we can test it live against Stockfish!"
            )
        else:
            msg = (
                f"Focus on forcing moves (Checks, Captures, Threats) around the highlighted squares. "
                f"Drag a candidate move onto the board and I'll show you the exact refutation or confirm the winning plan!"
            )
        return {"message": msg, "provider": self.name}


class AICoach:
    def __init__(self):
        self.deterministic = DeterministicSocraticCoach()
        self.provider: Optional[AIProvider] = self._resolve_provider()

    def _resolve_provider(self) -> Optional[AIProvider]:
        pref = (settings.AI_PROVIDER or os.environ.get("AI_PROVIDER") or "").lower()
        gemini_key = settings.GEMINI_API_KEY or os.environ.get("GEMINI_API_KEY")
        openai_key = settings.OPENAI_API_KEY or os.environ.get("OPENAI_API_KEY")
        claude_key = settings.ANTHROPIC_API_KEY or os.environ.get("ANTHROPIC_API_KEY")
        generic_key = settings.AI_API_KEY or os.environ.get("AI_API_KEY")
        ollama_url = settings.OLLAMA_BASE_URL or os.environ.get("OLLAMA_BASE_URL")

        if pref == "gemini" and (gemini_key or generic_key):
            return GeminiProvider(gemini_key or generic_key, settings.AI_MODEL)
        if pref == "openai" and (openai_key or generic_key):
            return OpenAIProvider(openai_key or generic_key, settings.AI_MODEL)
        if pref == "claude" and (claude_key or generic_key):
            return ClaudeProvider(claude_key or generic_key, settings.AI_MODEL)
        if pref == "ollama" and ollama_url:
            return OllamaProvider(ollama_url, settings.AI_MODEL)

        # Auto-detect if any provider credentials exist
        if gemini_key:
            return GeminiProvider(gemini_key, settings.AI_MODEL)
        if openai_key:
            return OpenAIProvider(openai_key, settings.AI_MODEL)
        if claude_key:
            return ClaudeProvider(claude_key, settings.AI_MODEL)
        if ollama_url:
            return OllamaProvider(ollama_url, settings.AI_MODEL)
        if generic_key:
            return ClaudeProvider(generic_key, settings.AI_MODEL)
        return None

    async def get_advice_for_mistake(
        self,
        fen: str,
        mistake_san: str,
        best_san: str,
        mistake_type: str,
        color: str,
        motifs: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Backward-compatible structured explanation for a mistake ply."""
        motif_list = motifs or ["tactical_oversight"]
        concept = motif_list[0].replace("_", " ").title()
        if self.provider:
            sys_prompt = "You are a Grandmaster Chess Coach API. Output valid JSON only with keys: explanation, master_game, concept_lesson, puzzle_theme."
            user_prompt = (
                f"FEN: {fen}\nSide: {color}\nPlayed ({mistake_type}): {mistake_san}\nEngine Best: {best_san}\n"
                f"Verified Motifs: {', '.join(motif_list)}\n"
                "Ground every move claim strictly in the verified facts above."
            )
            try:
                parsed = await self.provider.complete_json(sys_prompt, user_prompt)
                return {**parsed, "generated": True, "provider": self.provider.name}
            except Exception as exc:
                logger.warning(f"LLM advice failed, using deterministic fallback: {exc}")

        return {
            "explanation": f"Playing {mistake_san} was a {mistake_type} related to {concept.lower()}. The engine prefers {best_san}.",
            "master_game": "Classical tactical conversion principle: prioritize forcing moves (Checks, Captures, Threats) before passive consolidation.",
            "concept_lesson": f"Core concept: {concept}. Always verify whether your pieces stay defended after the opponent's sharpest reply.",
            "puzzle_theme": motif_list[0],
            "generated": True,
            "provider": "deterministic",
        }

    async def socratic_opening(
        self,
        fen: str,
        played_san: Optional[str],
        best_san: str,
        best_uci: str,
        motifs: List[str],
        hint_level: int = 0,
    ) -> Dict[str, Any]:
        fallback = self.deterministic.opening_prompt(fen, played_san, best_san, motifs, hint_level)
        if not self.provider:
            return fallback

        reveal_rule = (
            f"DO NOT mention or reveal the best move ({best_san} / {best_uci}) under any circumstance."
            if hint_level < 2
            else f"You may now explain why {best_san} is the winning continuation."
        )
        sys_prompt = (
            "You are CoachMate AI, a Socratic Grandmaster chess tutor. Output JSON only with keys: message, concept. "
            + reveal_rule
        )
        user_prompt = (
            f"FEN: {fen}\nStudent's blundered move (if any): {played_san or 'N/A'}\n"
            f"Verified Tactical/Positional Motifs: {motifs}\nHint Level: {hint_level}\n"
            "Ask a concise, inspiring 2-sentence Socratic question guiding the student to spot the idea on the board."
        )
        try:
            parsed = await self.provider.complete_json(sys_prompt, user_prompt)
            msg = _guardrail_no_spoiler(parsed.get("message", fallback["message"]), best_san, best_uci, hint_level)
            return {
                "message": msg,
                "concept": parsed.get("concept", fallback["concept"]),
                "provider": self.provider.name,
            }
        except Exception as exc:
            logger.warning(f"Socratic LLM opening failed, falling back: {exc}")
            return fallback

    async def socratic_candidate_feedback(
        self,
        fen: str,
        candidate_eval: Dict[str, Any],
        best_san: str,
        best_uci: str,
        motifs: List[str],
    ) -> Dict[str, Any]:
        fallback = self.deterministic.candidate_feedback(candidate_eval, motifs)
        if not self.provider:
            return fallback

        sys_prompt = (
            "You are CoachMate AI, a Socratic chess coach reacting to a student's candidate move tested against Stockfish. "
            "Output JSON only with keys: message. Never invent moves not present in the verified refutation PV."
        )
        if candidate_eval["is_accepted"]:
            user_prompt = (
                f"FEN: {fen}\nStudent played: {candidate_eval['candidate_san']}\n"
                f"Stockfish verdict: ACCEPTED (win-prob loss {candidate_eval['win_prob_loss']}%).\n"
                f"Motifs: {motifs}. Congratulate them concisely and explain why the idea works, noting Shadow Replay is now unlocked."
            )
        else:
            user_prompt = (
                f"FEN: {fen}\nStudent tested: {candidate_eval['candidate_san']}\n"
                f"Stockfish refutation PV: {' '.join(candidate_eval.get('refutation_pv_san', [])[:4])}\n"
                f"Win-prob loss: {candidate_eval['win_prob_loss']}%\nMotifs: {motifs}\n"
                f"DO NOT reveal the hidden best move ({best_san}). Explain the refutation concisely and nudge them to try another move."
            )
        try:
            parsed = await self.provider.complete_json(sys_prompt, user_prompt)
            msg = parsed.get("message", fallback["message"])
            if not candidate_eval["is_accepted"]:
                msg = _guardrail_no_spoiler(msg, best_san, best_uci, hint_level=0)
            return {
                "message": msg,
                "solved": candidate_eval["is_accepted"],
                "provider": self.provider.name,
            }
        except Exception as exc:
            logger.warning(f"Socratic LLM candidate feedback failed: {exc}")
            return fallback

    async def socratic_chat(
        self,
        fen: str,
        question: str,
        best_san: str,
        best_uci: str,
        motifs: List[str],
        dna_summary: Dict[str, Any],
        hint_level: int,
    ) -> Dict[str, Any]:
        fallback = self.deterministic.answer_question(question, fen, motifs, dna_summary)
        if not self.provider:
            return fallback

        sys_prompt = (
            "You are CoachMate AI, a Socratic chess coach. Output JSON only with key: message. "
            f"{'Do NOT reveal the answer move ' + best_san if hint_level < 2 else ''}"
        )
        user_prompt = (
            f"FEN: {fen}\nVerified Motifs: {motifs}\n"
            f"Player Chess DNA Summary: {json.dumps(dna_summary)}\n"
            f"Student Question: {question}"
        )
        try:
            parsed = await self.provider.complete_json(sys_prompt, user_prompt)
            msg = _guardrail_no_spoiler(parsed.get("message", fallback["message"]), best_san, best_uci, hint_level)
            return {"message": msg, "provider": self.provider.name}
        except Exception as exc:
            logger.warning(f"Socratic LLM chat failed: {exc}")
            return fallback


coach = AICoach()
