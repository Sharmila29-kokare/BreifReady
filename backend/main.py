
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import re


# --------------------------------------------------
# FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(
    title="BriefReady API",
    description="AI-assisted project requirement clarification platform",
    version="1.1.0"
)


# --------------------------------------------------
# CORS CONFIGURATION
# --------------------------------------------------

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


# --------------------------------------------------
# REQUEST MODEL
# --------------------------------------------------

class AnalyzeRequest(BaseModel):
    request: str


# --------------------------------------------------
# REQUIREMENT KEYWORDS
# --------------------------------------------------

VAGUE_WORDS = [
    "modern",
    "user-friendly",
    "user friendly",
    "easy",
    "quickly",
    "fast",
    "secure",
    "attractive",
    "beautiful",
    "good",
    "better",
    "simple",
    "scalable",
    "efficient",
    "intuitive",
    "powerful",
    "advanced",
    "flexible",
    "seamless",
    "affordable",
    "soon",
    "as soon as possible"
]


FEATURE_KEYWORDS = [
    "product pages",
    "checkout",
    "shopping cart",
    "product search",
    "product catalogue",
    "product catalog",
    "login",
    "registration",
    "dashboard",
    "payment gateway",
    "user profile",
    "search functionality",
    "admin panel",
    "reports",
    "notifications"
]


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def add_unique(items, new_item):
    """Add an item only if it is not already present."""

    if not any(
        item["text"].lower() == new_item["text"].lower()
        for item in items
    ):
        items.append(new_item)


def split_sentences(text):
    """Split a project request into individual sentences."""

    sentences = re.split(r"(?<=[.!?])\s+", text.strip())

    return [
        sentence.strip()
        for sentence in sentences
        if sentence.strip()
    ]


def find_vague_words(sentence):
    """Identify vague words in a sentence."""

    lower_sentence = sentence.lower()

    return [
        word for word in VAGUE_WORDS
        if re.search(
            r"\b" + re.escape(word) + r"\b",
            lower_sentence
        )
    ]


# --------------------------------------------------
# REQUIREMENT CLASSIFICATION
# --------------------------------------------------

def classify_sentence(sentence, confirmed, unclear):

    lower_sentence = sentence.lower()

    vague_words = find_vague_words(sentence)

    found_features = [
        feature for feature in FEATURE_KEYWORDS
        if feature in lower_sentence
    ]

    # Handle e-commerce requirements
    if "e-commerce" in lower_sentence or "ecommerce" in lower_sentence:

        add_unique(confirmed, {
            "text": "E-commerce website",
            "evidence": sentence
        })

        if vague_words:
            add_unique(unclear, {
                "text": "Design and user experience need clarification",
                "evidence": sentence,
                "reason": (
                    "The request contains vague terms such as "
                    + ", ".join(vague_words)
                    + ". Specific expectations are not defined."
                )
            })

        for feature in found_features:
            add_unique(confirmed, {
                "text": feature.title(),
                "evidence": sentence
            })

        return

    # Handle other feature requirements
    for feature in found_features:
        add_unique(confirmed, {
            "text": feature.title(),
            "evidence": sentence
        })

    # Separate vague requirements from clear requirements
    if vague_words:

        cleaned = sentence

        for word in vague_words:
            cleaned = re.sub(
                re.escape(word),
                "",
                cleaned,
                flags=re.IGNORECASE
            )

        cleaned = re.sub(r"\s+", " ", cleaned).strip(" ,.-")

        if cleaned:
            add_unique(confirmed, {
                "text": cleaned[0].upper() + cleaned[1:],
                "evidence": sentence
            })

        add_unique(unclear, {
            "text": sentence,
            "evidence": sentence,
            "reason": (
                "Contains vague terms: "
                + ", ".join(vague_words)
                + ". More specific details are required."
            )
        })

    else:
        # Avoid adding a duplicate feature as a full sentence
        if not found_features:
            add_unique(confirmed, {
                "text": sentence,
                "evidence": sentence
            })


# --------------------------------------------------
# MAIN ANALYSIS FUNCTION
# --------------------------------------------------

def analyze_text(text):

    sentences = split_sentences(text)

    confirmed = []
    unclear = []
    missing = []
    questions = []

    # Classify the original request
    for sentence in sentences:
        classify_sentence(sentence, confirmed, unclear)

    lower_text = text.lower()

    # --------------------------------------------------
    # GENERAL CLARIFICATION DECISIONS
    # --------------------------------------------------

    decisions = [
        (
            [
                "deadline",
                "delivery date",
                "launch date",
                "timeline",
                "by 15",
                "by 20"
            ],
            "Project deadline",
            "What is the expected project deadline or launch date?"
        ),
        (
            [
                "budget",
                "project cost",
                "₹",
                "$",
                "rupees"
            ],
            "Project budget",
            "What is the approved project budget?"
        ),
        (
            [
                "target audience",
                "for students",
                "for children",
                "for employees",
                "for businesses",
                "for professionals"
            ],
            "Target audience",
            "Who are the intended users or target audience?"
        ),
        (
            [
                "android",
                "ios",
                "mobile app",
                "responsive",
                "desktop application",
                "web application"
            ],
            "Device and platform support",
            "Which devices and platforms must be supported?"
        )
    ]

    for keywords, label, question in decisions:

        if not any(keyword in lower_text for keyword in keywords):

            missing.append({
                "text": label + " — To be confirmed",
                "evidence": "",
                "reason": "Not specified in the original request."
            })

            questions.append({
                "question": question,
                "priority": "High"
            })

    # --------------------------------------------------
    # E-COMMERCE SPECIFIC CLARIFICATIONS
    # --------------------------------------------------

    if "e-commerce" in lower_text or "ecommerce" in lower_text:

        ecommerce_decisions = [
            (
                ["payment", "upi", "credit card", "debit card"],
                "Payment methods",
                "Which payment methods should the website support?"
            ),
            (
                ["shipping", "delivery", "courier"],
                "Shipping and delivery",
                "What shipping and delivery options are required?"
            ),
            (
                ["inventory", "stock management", "product stock"],
                "Product inventory",
                "How should product inventory and stock be managed?"
            ),
            (
                ["return", "refund", "exchange"],
                "Returns and refunds",
                "What return, refund and exchange policies are required?"
            )
        ]

        for keywords, label, question in ecommerce_decisions:

            if not any(keyword in lower_text for keyword in keywords):

                missing.append({
                    "text": label + " — To be confirmed",
                    "evidence": "",
                    "reason": "Not specified in the original request."
                })

                questions.append({
                    "question": question,
                    "priority": "Medium"
                })

    # --------------------------------------------------
    # GENERATE PROJECT BRIEF
    # --------------------------------------------------

    confirmed_text = (
        "\n".join(
            "- " + item["text"]
            for item in confirmed
        )
        if confirmed
        else "- No confirmed requirements identified."
    )

    unclear_text = (
        "\n".join(
            "- " + item["text"]
            for item in unclear
        )
        if unclear
        else "- No unclear requirements identified."
    )

    missing_text = (
        "\n".join(
            "- " + item["text"]
            for item in missing
        )
        if missing
        else "- No missing requirements identified."
    )

    brief = f"""
PROJECT BRIEF
=============

Original Client Request:
{text}

CONFIRMED REQUIREMENTS
----------------------
{confirmed_text}

UNCLEAR REQUIREMENTS
--------------------
{unclear_text}

MISSING REQUIREMENTS
--------------------
{missing_text}

NOTE:
All unresolved requirements must be confirmed with the client
before final development planning.
"""

    # --------------------------------------------------
    # DELIVERABLES CHECKLIST
    # --------------------------------------------------

    checklist = [
        "Finalize and approve project requirements",
        "Confirm project budget and timeline",
        "Finalize target audience and supported platforms",
        "Prepare UI/UX design and wireframes",
        "Develop the required application features",
        "Perform testing and bug fixing",
        "Deploy the completed project",
        "Prepare project documentation"
    ]

    # --------------------------------------------------
    # PRIORITIZE CLIENT QUESTIONS
    # --------------------------------------------------

    priority_order = {
        "High": 1,
        "Medium": 2,
        "Low": 3
    }

    questions.sort(
        key=lambda item: priority_order.get(
            item["priority"], 4
        )
    )

    # --------------------------------------------------
    # FINAL RESPONSE
    # --------------------------------------------------

    return {
        "original_request": text,
        "confirmed": confirmed,
        "unclear": unclear,
        "missing": missing,
        "brief": brief.strip(),
        "checklist": checklist,
        "questions": questions
    }


# --------------------------------------------------
# API ROUTES
# --------------------------------------------------

@app.get("/")
def home():

    return {
        "message": "Welcome to BriefReady API",
        "status": "running",
        "version": "1.1.0"
    }


@app.post("/analyze")
def analyze(request: AnalyzeRequest):

    if not request.request.strip():
        return {
            "error": "Please provide a project request."
        }

    return analyze_text(request.request)
