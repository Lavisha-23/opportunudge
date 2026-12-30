import re
from datetime import datetime, timezone
from urllib.parse import urlparse


CATEGORIES = {
    "Internship": [
        "internship", "internships", "intern", "interns",
        "interning",
    ],
    "Job": [
        "hiring", "job", "jobs", "vacancy", "vacancies",
        "placement", "placements", "recruit", "recruitment",
        "career", "careers",
    ],
    "Hackathon": [
        "hackathon", "hackathons", "buildathon", "buildathons",
    ],
    "Scholarship": [
        "scholarship", "scholarships", "fellowship",
        "fellowships", "grant", "grants",
    ],
    "Workshop": [
        "workshop", "workshops", "webinar", "webinars",
        "bootcamp", "bootcamps", "session", "sessions",
    ],
    "Contest": [
        "contest", "contests", "competition", "competitions",
        "challenge", "challenges",
    ],
}

OPPORTUNITY_TERMS = {
    term
    for terms in CATEGORIES.values()
    for term in terms
}

ACTION_TERMS = [
    "apply", "application", "applications",
    "register", "registration", "registrations",
    "open now", "now open", "apply now",
    "sign up", "enroll", "enrollment",
    "deadline", "last date", "closing date",
    "submit", "submission", "submissions",
    "shortlisted", "shortlist",
]

CONTEXT_PATTERNS = [
    r"\blooking for\s+(?:students|candidates|interns|applicants)\b",
    r"\bapplications?\s+(?:are\s+)?open\b",
    r"\bregistration\s+(?:is\s+)?(?:open|live|started)\b",
    r"\b(?:apply|register)\s+now\b",
    r"\bjoin\s+(?:our|the)\s+(?:team|program|event)\b",
    r"\bwe are hiring\b",
    r"\bopportunity\s+for\s+students\b",
    r"\bopen\s+to\s+students\b",
]


def contains_term(text: str, term: str) -> bool:
    pattern = rf"(?<!\w){re.escape(term)}(?!\w)"
    return re.search(pattern, text, re.IGNORECASE) is not None


class OpportunityDetector:
    def predict(self, text: str) -> float:
        normalized = text.lower()

        category_hits = sum(
            1
            for term in OPPORTUNITY_TERMS
            if contains_term(normalized, term)
        )

        action_hits = sum(
            1
            for term in ACTION_TERMS
            if contains_term(normalized, term)
        )

        context_hits = sum(
            1
            for pattern in CONTEXT_PATTERNS
            if re.search(pattern, normalized)
        )

        url_present = bool(
            re.search(r"https?://[^\s<>]+", normalized)
        )

        if category_hits == 0:
            return 0.03

        # A category itself is enough to flag a possible opportunity.
        confidence = 0.38

        confidence += min(category_hits - 1, 2) * 0.10
        confidence += min(action_hits, 3) * 0.10
        confidence += min(context_hits, 2) * 0.12

        if url_present:
            confidence += 0.05

        return min(0.98, confidence)


class OpportunityClassifier:
    def predict(self, text: str) -> str:
        for category, terms in CATEGORIES.items():
            if any(contains_term(text, term) for term in terms):
                return category

        return "Other"



class InformationExtractor:
    def extract(self, text: str) -> dict:
        urls = re.findall(
            r"https?://[^\s<>]+",
            text,
            re.IGNORECASE,
        )

        deadline = None

        patterns = [
            r'(\d{1,2})[/-](\d{1,2})[/-](20\d{2})',
            r'(20\d{2})-(\d{2})-(\d{2})',
            r'(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|October|November|December)\s+(20\d{2})',
            r'(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),?\s+(20\d{2})',
        ]

        for index, p in enumerate(patterns):
            m = re.search(p, text, re.IGNORECASE)

            if not m:
                continue

            try:
                if index == 0:
                    deadline = datetime(
                        int(m.group(3)),
                        int(m.group(2)),
                        int(m.group(1)),
                        23, 59,
                        tzinfo=timezone.utc,
                    )

                elif index == 1:
                    deadline = datetime(
                        int(m.group(1)),
                        int(m.group(2)),
                        int(m.group(3)),
                        23, 59,
                        tzinfo=timezone.utc,
                    )

                elif index == 2:
                    month = datetime.strptime(
                        m.group(2), "%B"
                    ).month

                    deadline = datetime(
                        int(m.group(3)),
                        month,
                        int(m.group(1)),
                        23, 59,
                        tzinfo=timezone.utc,
                    )

                else:
                    month = datetime.strptime(
                        m.group(1), "%B"
                    ).month

                    deadline = datetime(
                        int(m.group(3)),
                        month,
                        int(m.group(2)),
                        23, 59,
                        tzinfo=timezone.utc,
                    )

            except ValueError:
                continue

            if deadline:
                break

        organizer_match = re.search(
            r"\b(?:by|organizer|organised by|organized by)"
            r"\s+([A-Z][\w& .-]{2,60})",
            text,
        )

        application_link = None

        for url in urls:
            candidate = url.rstrip(".,;:!)?]")
            parsed = urlparse(candidate)

            if parsed.scheme in ("http", "https") and parsed.netloc:
                application_link = candidate
                break

        return {
            "deadline": deadline,
            "application_link": application_link,
            "organizer": (
                organizer_match.group(1).strip()
                if organizer_match
                else None
            ),
        }



class OpportunityRanker:
    """Scores between 0 and 1: (relevance, urgency, priority)."""

    def score(self, category, deadline, interests):
        wanted = [i.strip().lower() for i in interests if i and i.strip()]
        name = (category or "Other").lower()
        relevance = 0.8 if any(i in name or name in i for i in wanted) else 0.5

        urgency = 0.3
        if deadline is not None:
            if deadline.tzinfo is None:
                deadline = deadline.replace(tzinfo=timezone.utc)
            days = (deadline - datetime.now(timezone.utc)).total_seconds() / 86400
            if days < 0:
                urgency = 0.0
            elif days <= 2:
                urgency = 1.0
            elif days <= 7:
                urgency = 0.75
            elif days <= 30:
                urgency = 0.5

        priority = round(0.6 * urgency + 0.4 * relevance, 2)
        return relevance, urgency, priority


class OpportunityPipeline:
    def __init__(self):
        self.detector = OpportunityDetector()
        self.classifier = OpportunityClassifier()
        self.extractor = InformationExtractor()
        self.ranker = OpportunityRanker()

    def process(self, text: str, interests: list[str]):
        confidence = self.detector.predict(text)

        if confidence < 0.35:
            return None

        category = self.classifier.predict(text)
        info = self.extractor.extract(text)

        relevance, urgency, priority = self.ranker.score(
            category,
            info["deadline"],
            interests,
        )

        clean_text = re.sub(
            r"https?://[^\s<>]+",
            "",
            text,
        ).strip()

        sentences = re.split(
            r"(?<=[.!?])\s+",
            clean_text,
        )

        title = next(
            (
                sentence.strip()
                for sentence in sentences
                if sentence.strip()
            ),
            "New opportunity",
        )

        title = title[:120].rstrip()

        return {
            **info,
            "title": title,
            "description": text,
            "category": category,
            "relevance_score": relevance,
            "urgency_score": urgency,
            "priority_score": priority,
            "detection_confidence": confidence,
        }
