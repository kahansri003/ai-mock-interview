"""
Scoring engine.

Three scores, each 0-10:
  content    - is the answer correct and relevant?  (Claude if API key set, else keyword match)
  clarity    - is it well structured and easy to follow? (Claude blended with a rule-based check)
  confidence - estimated from HOW it was said: pace, filler words, hedging, answer length.

Important: confidence is an estimate from the transcript and timing only.
It does not analyse tone of voice. Be honest about this in your README / interviews.
"""
import os, re, json

FILLERS = ["um", "uh", "erm", "like", "you know", "basically", "actually",
           "kind of", "sort of", "i mean", "so yeah"]
HEDGES = ["i think", "maybe", "i guess", "probably", "not sure", "i don't know",
          "i am not sure", "i'm not sure", "might be"]

CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5")


def _clamp(x, lo=0.0, hi=10.0):
    return max(lo, min(hi, x))


def count_phrases(text: str, phrases) -> int:
    text = f" {text.lower()} "
    total = 0
    for p in phrases:
        total += len(re.findall(rf"\b{re.escape(p)}\b", text))
    return total


def speech_metrics(transcript: str, duration_sec: float) -> dict:
    words = re.findall(r"[A-Za-z']+", transcript)
    wc = len(words)
    minutes = max(duration_sec, 1) / 60
    wpm = wc / minutes if wc else 0
    return {
        "word_count": wc,
        "wpm": round(wpm, 1),
        "filler_count": count_phrases(transcript, FILLERS),
        "hedge_count": count_phrases(transcript, HEDGES),
    }


def confidence_score(m: dict) -> float:
    wc = max(m["word_count"], 1)
    score = 10.0
    # pace: ideal 110-160 wpm
    wpm = m["wpm"]
    if wpm < 110:
        score -= min(3, (110 - wpm) / 20)
    elif wpm > 170:
        score -= min(2.5, (wpm - 170) / 20)
    # filler words and hedging
    score -= min(3, (m["filler_count"] / wc) * 40)
    score -= min(2, (m["hedge_count"] / wc) * 40)
    # very short answers feel unsure
    if wc < 25:
        score -= 2.5
    elif wc < 45:
        score -= 1
    return round(_clamp(score), 1)


def rule_clarity_score(transcript: str, m: dict) -> float:
    sentences = [s for s in re.split(r"[.!?]+", transcript) if s.strip()]
    wc = max(m["word_count"], 1)
    avg_len = wc / max(len(sentences), 1)
    score = 8.0
    if avg_len > 35:      # speech recognition often gives one giant sentence
        score -= 1.0
    if wc < 25:
        score -= 2.5
    elif wc < 45:
        score -= 1.0
    score -= min(2.5, (m["filler_count"] / wc) * 30)
    # reward structure words
    if count_phrases(transcript, ["first", "second", "for example", "because", "finally", "in conclusion", "therefore"]):
        score += 1
    return round(_clamp(score), 1)


def keyword_content_score(transcript: str, keywords: str, m: dict) -> float:
    kws = [k.strip().lower() for k in (keywords or "").split(",") if k.strip()]
    text = transcript.lower()
    if kws:
        hit = sum(1 for k in kws if k in text)
        base = 3 + 7 * (hit / len(kws))
    else:
        base = 5
    if m["word_count"] < 25:
        base -= 2
    return round(_clamp(base), 1)


def _claude_evaluate(question: str, transcript: str, role: str):
    """Returns dict or None if Claude is not configured / fails."""
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        return None
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=api_key)
        prompt = f"""You are a strict but kind interviewer for a {role} fresher role.
Question: {question}
Candidate's spoken answer (speech-to-text, may lack punctuation): {transcript}

Return ONLY JSON with these keys:
"content": number 0-10 (technical correctness and relevance),
"clarity": number 0-10 (structure and ease of following),
"feedback": 2-3 short sentences: one strength, one thing to improve,
"better_answer": a concise model answer in 3-5 sentences."""
        msg = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=700,
            messages=[{"role": "user", "content": prompt}],
        )
        text = "".join(b.text for b in msg.content if b.type == "text")
        text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
        data = json.loads(text)
        return {
            "content": _clamp(float(data["content"])),
            "clarity": _clamp(float(data["clarity"])),
            "feedback": str(data.get("feedback", "")),
            "better_answer": str(data.get("better_answer", "")),
        }
    except Exception as e:  # never crash the interview because the AI call failed
        print("Claude evaluation failed, using fallback:", e)
        return None


def _fallback_feedback(m: dict, content: float, confidence: float) -> str:
    tips = []
    if m["word_count"] < 45:
        tips.append("Your answer is short. Add a definition, an example, and why it matters.")
    if m["filler_count"] > 3:
        tips.append(f"You used {m['filler_count']} filler words. Pause silently instead of saying um or like.")
    if m["hedge_count"] > 1:
        tips.append("Avoid hedging phrases like 'I think' and 'maybe'. State your answer directly.")
    if m["wpm"] and m["wpm"] < 100:
        tips.append("You spoke slowly. Aim for 110-160 words per minute.")
    if m["wpm"] > 170:
        tips.append("You spoke fast. Slow down so the interviewer can follow.")
    if content < 6:
        tips.append("Mention more of the key technical terms for this topic.")
    if not tips:
        tips.append("Good answer. Keep a clear structure: definition, example, conclusion.")
    return " ".join(tips[:3])


def evaluate(question_text: str, keywords: str, role: str, transcript: str, duration_sec: float) -> dict:
    m = speech_metrics(transcript, duration_sec)
    confidence = confidence_score(m)
    rule_clarity = rule_clarity_score(transcript, m)

    ai = _claude_evaluate(question_text, transcript, role)
    if ai:
        content = ai["content"]
        clarity = round(0.7 * ai["clarity"] + 0.3 * rule_clarity, 1)
        feedback, better = ai["feedback"], ai["better_answer"]
    else:
        content = keyword_content_score(transcript, keywords, m)
        clarity = rule_clarity
        feedback, better = _fallback_feedback(m, content, confidence), ""

    overall = round(0.45 * content + 0.30 * clarity + 0.25 * confidence, 1)
    return {**m, "clarity": clarity, "confidence": confidence, "content": round(content, 1),
            "overall": overall, "feedback": feedback, "better_answer": better}
