
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import re

app = FastAPI(
    title="BriefReady API",
    description="AI-assisted project requirement clarification platform",
    version="1.1.0"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://breif-ready-phi.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



class AnalyzeRequest(BaseModel):
    request: str


VAGUE_WORDS = [
    "modern", "user-friendly", "user friendly", "easy",
    "quickly", "fast", "secure", "attractive", "beautiful",
    "good", "better", "simple", "scalable", "efficient",
    "intuitive", "powerful", "advanced", "flexible",
    "seamless", "affordable", "soon",
    "as soon as possible"
]


def split_sentences(text):
    return [
        s.strip()
        for s in re.split(r'(?<=[.!?])\s+|\n+', text.strip())
        if s.strip()
    ]


def find_vague_words(text):
    found = []
    lower = text.lower()

    for word in VAGUE_WORDS:
        if re.search(r'\b' + re.escape(word) + r'\b', lower):
            found.append(word)

    return found


def add_unique(items, item):
    if not any(x["text"].lower() == item["text"].lower()
               for x in items):
        items.append(item)


def classify_sentence(sentence, confirmed, unclear):
    lower = sentence.lower()
    vague = find_vague_words(sentence)

    # Special handling for website descriptions
    website_match = re.search(
        r'\b(e-commerce|ecommerce|online store|shopping website)\b',
        lower
    )

    if website_match and vague:
        add_unique(confirmed, {
            "text": "E-commerce website",
            "evidence": sentence
        })

        for word in vague:
            if word in ["modern", "attractive", "beautiful"]:
                description = word.capitalize() + " design"
            elif word in ["easy", "simple", "user-friendly",
                          "user friendly", "intuitive"]:
                description = "Ease of use and navigation"
            else:
                description = word.capitalize() + " requirements"

            add_unique(unclear, {
                "text": description,
                "evidence": sentence,
                "reason": f"Contains vague wording: {word}"
            })

        # Extract specific features from the same sentence
        feature_patterns = [
            (r'\bproduct pages?\b', "Product pages"),
            (r'\bcheckout\b', "Checkout functionality"),
            (r'\bshopping cart\b', "Shopping cart"),
            (r'\bproduct search\b', "Product search"),
            (r'\bproduct catalog(?:ue)?\b', "Product catalogue")
        ]

        for pattern, label in feature_patterns:
            if re.search(pattern, lower):
                add_unique(confirmed, {
                    "text": label,
                    "evidence": sentence
                })

        return

    # Split independent requirements joined by "and"
    clauses = re.split(r'\s+and\s+', sentence, flags=re.IGNORECASE)

    for clause in clauses:
        clause = clause.strip(" ,.;")

        if not clause:
            continue

        vague_words = find_vague_words(clause)

        if vague_words:
            # Extract concrete feature when possible
            feature = re.search(
                r'\b(product pages?|checkout|shopping cart|'
                r'login|registration|search|dashboard)\b',
                clause,
                re.IGNORECASE
            )

            if feature:
                add_unique(confirmed, {
                    "text": feature.group(0).capitalize(),
                    "evidence": sentence
                })

            for word in vague_words:
                add_unique(unclear, {
                    "text": clause,
                    "evidence": sentence,
                    "reason": "Contains vague wording: " + word
                })

        else:
            # Remove common introductory wording
            cleaned = re.sub(
                r'^(build|create|develop|make|it should have|'
                r'it must have|the website should have|'
                r'the system should have|should have)\s+',
                '',
                clause,
                flags=re.IGNORECASE
            ).strip()

            if cleaned:
                add_unique(confirmed, {
                    "text": cleaned[0].upper() + cleaned[1:],
                    "evidence": sentence
                })


def analyze_text(text):
    sentences = split_sentences(text)

    confirmed = []
    unclear = []
    missing = []
    questions = []

    for sentence in sentences:
        classify_sentence(sentence, confirmed, unclear)

    lower_text = text.lower()

    # General clarification decisions
    decisions = [
        (
            ["deadline", "delivery date", "launch date",
             "timeline", "by 15", "by 20"],
            "Project deadline",
            "What is the expected project deadline or launch date?"
        ),
        (
            ["budget", "project cost", "₹", "$", "rupees"],
            "Project budget",
            "What is the approved project budget?"
        )
        (
            ["target audience", "for students", "for children",
             "for employees", "for businesses", "for professionals"],
            "Target audience",
            "Who are the intended users or target audience?"
        ),
        (
            ["android", "ios", "mobile app", "responsive",
             "desktop application", "web application"],
            "Device and platform support",
            "Which devices and platforms must be supported?"
        )
    ]

    for keywords, label, question in decisions:
        if not any(k in lower_text for k in keywords):
            missing.append({
                "text": label + " — To be confirmed",
                "evidence": "",
                "reason": "Not specified in the original request."
            })

            questions.append({
                "question": question,
                "priority": "High"
            })

    # E-commerce clarification decisions
    ecommerce_words = [
        "e-commerce", "ecommerce",
        "online store", "shopping website"
    ]

    if any(word in lower_text for word in ecommerce_words):
        ecommerce_decisions = [
            (
                ["upi", "credit card", "debit card",
                 "cash on delivery", "payment gateway",
                 "payment methods", "paypal"],
                "Payment methods",
                "Which payment methods should the website support?"
            ),
            (
                ["shipping", "delivery", "courier"],
                "Shipping and delivery",
                "What shipping and delivery rules should apply?"
            ),
            (
                ["inventory", "stock management",
                 "product management"],
                "Product inventory",
                "How should product stock and inventory be managed?"
            ),
            (
                ["return", "refund", "exchange"],
                "Returns and refunds",
                "What should the return, refund and exchange policy be?"
            )
        ]

        for keywords, label, question in ecommerce_decisions:
            if not any(k in lower_text for k in keywords):
                missing.append({
                    "text": label + " — To be confirmed",
                    "evidence": "",
                    "reason": "Not specified in the original request."
                })

                questions.append({
                    "question": question,
                    "priority": "Medium"
                })

    # Generate project brief
    brief_lines = [
        "PROJECT BRIEF",
        "",
        "ORIGINAL CLIENT REQUEST",
        text,
        "",
        "CONFIRMED REQUIREMENTS"
    ]

    if confirmed:
        for item in confirmed:
            brief_lines.append("- " + item["text"])
    else:
        brief_lines.append("- No confirmed requirements identified.")

    brief_lines.extend(["", "UNCLEAR REQUIREMENTS"])

    if unclear:
        for item in unclear:
            brief_lines.append(
                "- " + item["text"] + " — To be clarified"
            )
    else:
        brief_lines.append("- None identified.")

    brief_lines.extend(["", "MISSING DECISIONS"])

    if missing:
        for item in missing:
            brief_lines.append("- " + item["text"])
    else:
        brief_lines.append("- None identified.")

    brief_lines.extend([
        "",
        "Note: Unclear and missing items must be confirmed by the client."
    ])

    # Deliverables checklist
    checklist = [
        "Review the original client request.",
        "Confirm extracted requirements with the client."
    ]

    for item in confirmed:
        checklist.append("Review and implement: " + item["text"])

    checklist.append("Resolve all unclear and missing decisions.")

    return {
        "original_request": text,
        "confirmed": confirmed,
        "unclear": unclear,
        "missing": missing,
        "brief": "\n".join(brief_lines),
        "checklist": checklist,
        "questions": questions
    }


@app.get("/")
def home():
    return {
        "message": "BriefReady API is running!",
        "status": "success"
    }


@app.post("/analyze")
def analyze(request: AnalyzeRequest):
    if not request.request.strip():
        raise HTTPException(
            status_code=400,
            detail="Please provide a project request."
        )

    return analyze_text(request.request)
