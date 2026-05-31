from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import csv
import io
import re
from typing import Any

from flask import Flask, jsonify, make_response, render_template, request


app = Flask(__name__)


CATEGORIES: dict[str, dict[str, Any]] = {
    "Billing & Payments": {
        "keywords": {
            "invoice": 3,
            "billing": 4,
            "bill": 3,
            "charged": 4,
            "charge": 3,
            "payment": 4,
            "card": 2,
            "receipt": 2,
            "subscription fee": 4,
            "failed payment": 5,
            "overcharged": 5,
        },
        "template": (
            "Hi there, thanks for reaching out about your billing concern. "
            "I can help review the charge, invoice, or payment status right away. "
            "Please share the invoice number or account email if it was not included, "
            "and I will verify the details and outline the next step."
        ),
    },
    "Technical Issue": {
        "keywords": {
            "login error": 5,
            "cannot access": 4,
            "not loading": 4,
            "server": 3,
            "integration": 3,
            "api": 4,
            "timeout": 4,
            "sync": 3,
            "configuration": 2,
            "setup": 2,
            "technical": 3,
            "connect": 2,
        },
        "template": (
            "Hi there, thanks for reporting this technical issue. "
            "I understand how disruptive this can be. I will help troubleshoot it with you. "
            "Please confirm the device/browser, any error message, and the steps that trigger the issue "
            "so we can narrow it down quickly."
        ),
    },
    "Account Management": {
        "keywords": {
            "password": 4,
            "reset": 3,
            "account": 4,
            "profile": 3,
            "email address": 3,
            "permission": 3,
            "role": 2,
            "team member": 3,
            "access": 3,
            "locked": 4,
            "two factor": 4,
        },
        "template": (
            "Hi there, thanks for contacting support. "
            "I can help with your account settings or access request. "
            "For security, please confirm the account email and the change you want made, "
            "and I will guide you through the safest resolution."
        ),
    },
    "Feature Request": {
        "keywords": {
            "feature": 5,
            "request": 3,
            "suggestion": 4,
            "could you add": 5,
            "would like": 3,
            "enhancement": 4,
            "improvement": 3,
            "roadmap": 3,
            "wish": 3,
            "idea": 3,
        },
        "template": (
            "Hi there, thank you for the thoughtful suggestion. "
            "I have captured this as a feature request for our product team. "
            "If you can share the workflow this would improve and how often your team needs it, "
            "that context will help us evaluate priority."
        ),
    },
    "Bug Report": {
        "keywords": {
            "bug": 6,
            "broken": 5,
            "crash": 6,
            "crashes": 6,
            "error": 4,
            "glitch": 5,
            "defect": 5,
            "incorrect": 4,
            "not working": 5,
            "fails": 4,
            "failed": 4,
            "reproduce": 3,
        },
        "template": (
            "Hi there, thanks for flagging this. "
            "I am sorry the product is not behaving as expected. "
            "I will document this as a bug report. Please send any screenshots, affected URLs, "
            "and the steps to reproduce it so our team can investigate efficiently."
        ),
    },
    "General Inquiry": {
        "keywords": {
            "question": 3,
            "how do i": 4,
            "help": 2,
            "information": 3,
            "learn": 2,
            "pricing": 2,
            "availability": 2,
            "details": 2,
            "where can": 3,
            "what is": 2,
        },
        "template": (
            "Hi there, thanks for your question. "
            "I am happy to help clarify this for you. "
            "I will review the details and point you to the right answer or resource."
        ),
    },
    "Cancellation & Refunds": {
        "keywords": {
            "cancel": 6,
            "cancellation": 6,
            "refund": 6,
            "money back": 5,
            "terminate": 4,
            "unsubscribe": 5,
            "downgrade": 3,
            "stop subscription": 5,
            "return payment": 5,
            "credit": 2,
        },
        "template": (
            "Hi there, I am sorry to hear you are considering cancellation or a refund. "
            "I can review the account and explain the available options. "
            "Please confirm the account email and the reason for the request so we can resolve this fairly."
        ),
    },
}

SENTIMENT_PATTERNS: dict[str, dict[str, int]] = {
    "Angry": {
        "angry": 5,
        "furious": 6,
        "unacceptable": 5,
        "terrible": 4,
        "awful": 4,
        "scam": 6,
        "lawsuit": 6,
        "immediately": 3,
        "worst": 5,
        "ridiculous": 4,
        "hate": 5,
    },
    "Frustrated": {
        "frustrated": 5,
        "annoyed": 4,
        "disappointed": 4,
        "confused": 2,
        "stuck": 3,
        "again": 2,
        "still": 2,
        "waiting": 3,
        "doesn't work": 4,
        "does not work": 4,
    },
    "Satisfied": {
        "thanks": 2,
        "thank you": 3,
        "great": 4,
        "love": 5,
        "happy": 4,
        "appreciate": 4,
        "helpful": 3,
        "works well": 5,
        "excellent": 5,
    },
}

URGENCY_TERMS = {
    "urgent": 5,
    "asap": 5,
    "immediately": 5,
    "right now": 5,
    "can't work": 4,
    "cannot work": 4,
    "blocked": 4,
    "down": 4,
    "outage": 5,
    "production": 4,
    "critical": 5,
    "deadline": 3,
}

ticket_history: list[dict[str, Any]] = []


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def score_patterns(text: str, patterns: dict[str, int]) -> int:
    score = 0
    for phrase, weight in patterns.items():
        if " " in phrase:
            if phrase in text:
                score += weight
        else:
            score += len(re.findall(rf"\b{re.escape(phrase)}\b", text)) * weight
    return score


def extract_keywords(text: str) -> list[str]:
    words = re.findall(r"[a-zA-Z][a-zA-Z'-]{2,}", text.lower())
    stop_words = {
        "the",
        "and",
        "for",
        "that",
        "this",
        "with",
        "you",
        "your",
        "are",
        "can",
        "have",
        "has",
        "was",
        "from",
        "but",
        "our",
        "not",
        "just",
        "please",
    }
    return [word for word, _ in Counter(w for w in words if w not in stop_words).most_common(8)]


def classify_category(text: str) -> tuple[str, int, dict[str, int]]:
    category_scores = {
        category: score_patterns(text, config["keywords"])
        for category, config in CATEGORIES.items()
    }
    best_category, best_score = max(category_scores.items(), key=lambda item: item[1])
    if best_score == 0:
        return "General Inquiry", 1, category_scores
    return best_category, best_score, category_scores


def classify_sentiment(text: str) -> tuple[str, int]:
    scores = {
        sentiment: score_patterns(text, patterns)
        for sentiment, patterns in SENTIMENT_PATTERNS.items()
    }
    if scores["Angry"] >= 5:
        return "Angry", scores["Angry"]
    if scores["Frustrated"] >= 3 or scores["Angry"] >= 3:
        return "Frustrated", max(scores["Frustrated"], scores["Angry"])
    if scores["Satisfied"] >= 3:
        return "Satisfied", scores["Satisfied"]
    return "Neutral", 1


def classify_priority(text: str, category: str, sentiment: str) -> tuple[str, int]:
    urgency_score = score_patterns(text, URGENCY_TERMS)
    if category in {"Bug Report", "Technical Issue"}:
        urgency_score += 3
    if category in {"Cancellation & Refunds", "Billing & Payments"}:
        urgency_score += 1
    if sentiment == "Angry":
        urgency_score += 5
    elif sentiment == "Frustrated":
        urgency_score += 3
    elif sentiment == "Satisfied":
        urgency_score -= 1

    if urgency_score >= 9:
        return "Urgent", urgency_score
    if urgency_score >= 6:
        return "High", urgency_score
    if urgency_score >= 3:
        return "Medium", urgency_score
    return "Low", max(urgency_score, 1)


def confidence_from_scores(
    best_score: int, category_scores: dict[str, int], text: str, keywords: list[str]
) -> int:
    sorted_scores = sorted(category_scores.values(), reverse=True)
    runner_up = sorted_scores[1] if len(sorted_scores) > 1 else 0
    margin = max(best_score - runner_up, 0)
    length_bonus = min(len(text.split()) / 80, 0.12)
    keyword_bonus = min(len(keywords) / 100, 0.08)
    base = 0.48 + min(best_score / 18, 0.28) + min(margin / 12, 0.18)
    return round(max(58, min((base + length_bonus + keyword_bonus) * 100, 97)))


def analyze_ticket(message: str) -> dict[str, Any]:
    cleaned = normalize(message)
    keywords = extract_keywords(message)
    category, best_score, category_scores = classify_category(cleaned)
    sentiment, _ = classify_sentiment(cleaned)
    priority, _ = classify_priority(cleaned, category, sentiment)
    confidence = confidence_from_scores(best_score, category_scores, cleaned, keywords)

    return {
        "id": datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f"),
        "message": message.strip(),
        "category": category,
        "priority": priority,
        "sentiment": sentiment,
        "confidence": confidence,
        "keywords": keywords,
        "suggested_response": CATEGORIES[category]["template"],
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/classify")
def classify():
    payload = request.get_json(silent=True) or {}
    message = (payload.get("message") or "").strip()
    if not message:
        return jsonify({"error": "Ticket message is required."}), 400

    result = analyze_ticket(message)
    ticket_history.insert(0, result)
    return jsonify(result)


@app.get("/api/history")
def history():
    return jsonify(ticket_history)


@app.delete("/api/history")
def clear_history():
    ticket_history.clear()
    return jsonify({"status": "cleared"})


@app.get("/api/summary")
def summary():
    category_counts = Counter(ticket["category"] for ticket in ticket_history)
    priority_counts = Counter(ticket["priority"] for ticket in ticket_history)
    return jsonify(
        {
            "categories": {category: category_counts.get(category, 0) for category in CATEGORIES},
            "priorities": {
                priority: priority_counts.get(priority, 0)
                for priority in ["Urgent", "High", "Medium", "Low"]
            },
            "total": len(ticket_history),
        }
    )


@app.get("/api/export")
def export_csv():
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Timestamp", "Category", "Priority", "Sentiment", "Confidence", "Message"])
    for ticket in ticket_history:
        writer.writerow(
            [
                ticket["timestamp"],
                ticket["category"],
                ticket["priority"],
                ticket["sentiment"],
                f'{ticket["confidence"]}%',
                ticket["message"],
            ]
        )

    response = make_response(output.getvalue())
    response.headers["Content-Disposition"] = "attachment; filename=ticketsense-history.csv"
    response.headers["Content-Type"] = "text/csv"
    return response


if __name__ == "__main__":
    app.run(debug=True)
