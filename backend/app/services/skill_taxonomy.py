"""Curated skill ontology, synonym mapping, and linguistic heuristics."""

import re
from typing import Dict, List, Set, Tuple

# Canonical skill -> (Category, Aliases)
SKILL_ONTOLOGY: Dict[str, Tuple[str, List[str]]] = {
    "Python": ("Languages", ["python", "python3", "py"]),
    "TypeScript": ("Languages", ["typescript", "ts"]),
    "JavaScript": ("Languages", ["javascript", "js", "ecmascript", "es6"]),
    "Java": ("Languages", ["java"]),
    "C++": ("Languages", ["c++", "cpp"]),
    "C#": ("Languages", ["c#", "csharp", "c-sharp"]),
    "Go": ("Languages", ["golang", "go language"]),
    "Rust": ("Languages", ["rust"]),
    "SQL": ("Data", ["sql", "t-sql", "pl/sql"]),
    "React": ("Frontend", ["react", "reactjs", "react.js"]),
    "Next.js": ("Frontend", ["next.js", "nextjs"]),
    "Vue.js": ("Frontend", ["vue", "vue.js", "vuejs"]),
    "Angular": ("Frontend", ["angular", "angularjs"]),
    "HTML": ("Frontend", ["html", "html5"]),
    "CSS": ("Frontend", ["css", "css3"]),
    "Tailwind CSS": ("Frontend", ["tailwind", "tailwindcss", "tailwind css"]),
    "FastAPI": ("Backend", ["fastapi"]),
    "Django": ("Backend", ["django"]),
    "Flask": ("Backend", ["flask"]),
    "Node.js": ("Backend", ["node", "nodejs", "node.js"]),
    "Express.js": ("Backend", ["express", "express.js", "expressjs"]),
    "Spring Boot": ("Backend", ["spring boot", "spring"]),
    "GraphQL": ("Backend", ["graphql"]),
    "REST API": ("Backend", ["rest", "rest api", "restful", "restful apis"]),
    "PostgreSQL": ("Data", ["postgresql", "postgres"]),
    "MySQL": ("Data", ["mysql"]),
    "SQLite": ("Data", ["sqlite", "sqlite3"]),
    "MongoDB": ("Data", ["mongodb", "mongo"]),
    "Redis": ("Data", ["redis"]),
    "Elasticsearch": ("Data", ["elasticsearch", "elastic"]),
    "SQLAlchemy": ("Data", ["sqlalchemy"]),
    "Pandas": ("AI/Data", ["pandas"]),
    "NumPy": ("AI/Data", ["numpy"]),
    "Scikit-learn": ("AI/Data", ["scikit-learn", "sklearn"]),
    "PyTorch": ("AI/Data", ["pytorch", "torch"]),
    "TensorFlow": ("AI/Data", ["tensorflow"]),
    "LangChain": ("AI/Data", ["langchain"]),
    "Machine Learning": ("AI/Data", ["machine learning", "ml"]),
    "Deep Learning": ("AI/Data", ["deep learning"]),
    "NLP": ("AI/Data", ["nlp", "natural language processing"]),
    "LLM": ("AI/Data", ["llm", "large language models", "generative ai", "genai"]),
    "RAG": ("AI/Data", ["rag", "retrieval augmented generation"]),
    "Docker": ("DevOps", ["docker", "containers"]),
    "Kubernetes": ("DevOps", ["kubernetes", "k8s"]),
    "AWS": ("Cloud", ["aws", "amazon web services"]),
    "Google Cloud": ("Cloud", ["gcp", "google cloud", "google cloud platform"]),
    "Azure": ("Cloud", ["azure", "microsoft azure"]),
    "Terraform": ("DevOps", ["terraform"]),
    "CI/CD": ("DevOps", ["ci/cd", "github actions", "jenkins", "gitlab ci"]),
    "Linux": ("DevOps", ["linux", "ubuntu", "bash", "shell scripting"]),
    "Git": ("Tools", ["git", "github", "gitlab"]),
    "Pytest": ("Testing", ["pytest"]),
    "Vitest": ("Testing", ["vitest"]),
    "Playwright": ("Testing", ["playwright"]),
    "Jest": ("Testing", ["jest"]),
    "Agile": ("Methodology", ["agile", "scrum", "kanban"]),
    "System Design": ("Architecture", ["system design", "distributed systems", "microservices"]),
    "Data Analysis": ("AI/Data", ["data analysis", "data analytics"]),
    "Power BI": ("AI/Data", ["power bi"]),
    "Tableau": ("AI/Data", ["tableau"]),
    "Excel": ("Tools", ["excel", "microsoft excel"]),
    "Figma": ("Design", ["figma"]),
}

# Related skill clusters for partial matches
RELATED_SKILL_CLUSTERS: List[Set[str]] = [
    {"PostgreSQL", "MySQL", "SQLite", "SQL"},
    {"FastAPI", "Django", "Flask", "Express.js", "Node.js", "Spring Boot"},
    {"React", "Next.js", "Vue.js", "Angular"},
    {"JavaScript", "TypeScript"},
    {"AWS", "Google Cloud", "Azure"},
    {"Pytest", "Jest", "Vitest", "Playwright"},
    {"Docker", "Kubernetes", "Terraform"},
    {"PyTorch", "TensorFlow", "Scikit-learn", "Machine Learning"},
    {"LLM", "RAG", "NLP", "LangChain"},
    {"CI/CD", "Git", "Docker"},
]

ALIAS_TO_CANONICAL: Dict[str, str] = {}
for canonical, (_cat, aliases) in SKILL_ONTOLOGY.items():
    ALIAS_TO_CANONICAL[canonical.lower()] = canonical
    for alias in aliases:
        ALIAS_TO_CANONICAL[alias.lower()] = canonical

WEAK_ACTION_VERBS: Dict[str, str] = {
    "worked on": "Engineered, developed, or delivered",
    "helped with": "Collaborated on, accelerated, or contributed to",
    "responsible for": "Owned, led, or architected",
    "assisted": "Supported, partnered on, or streamlined",
    "did": "Executed, implemented, or completed",
    "made": "Built, designed, or produced",
    "handled": "Managed, resolved, or administered",
    "was part of": "Contributed to or co-delivered",
    "participated in": "Executed or drove",
    "tasked with": "Spearheaded or delivered",
}

STOP_WORDS: Set[str] = {
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were",
    "have", "has", "had", "will", "would", "can", "could", "should", "into",
    "about", "over", "under", "using", "used", "use", "work", "team", "role",
    "your", "our", "their", "they", "you", "all", "any", "not", "but", "more",
    "such", "also", "than", "then", "when", "where", "which", "while", "within",
    "across", "through", "including", "experience", "skills", "years", "year",
}


def normalize_skill(name: str) -> str:
    """Normalize a skill name using the ontology or stripped title casing."""
    cleaned = re.sub(r"\s+", " ", name.strip())
    if not cleaned:
        return ""
    lowered = cleaned.lower()
    if lowered in ALIAS_TO_CANONICAL:
        return ALIAS_TO_CANONICAL[lowered]
    return cleaned


def skill_category(name: str) -> str:
    canonical = normalize_skill(name)
    if canonical in SKILL_ONTOLOGY:
        return SKILL_ONTOLOGY[canonical][0]
    return "Technical"


def extract_skills_from_text(text: str) -> List[str]:
    """Extract canonical skills present in free text using boundary-safe regex."""
    if not text:
        return []
    lowered = text.lower()
    found: List[str] = []
    seen: Set[str] = set()
    # Sort aliases longest-first so 'tailwind css' matches before 'css'
    sorted_aliases = sorted(ALIAS_TO_CANONICAL.keys(), key=len, reverse=True)
    for alias in sorted_aliases:
        # Handle special chars like C++, C#, Node.js, CI/CD safely
        escaped = re.escape(alias)
        pattern = rf"(?<![a-z0-9_]){escaped}(?![a-z0-9_])"
        if re.search(pattern, lowered):
            canonical = ALIAS_TO_CANONICAL[alias]
            if canonical not in seen:
                seen.add(canonical)
                found.append(canonical)
    return found


def find_related_skill(target_skill: str, candidate_skills: Set[str]) -> str | None:
    """Return a related skill from candidate_skills if both belong to the same cluster."""
    target_norm = normalize_skill(target_skill)
    norm_candidates = {normalize_skill(s): s for s in candidate_skills}
    for cluster in RELATED_SKILL_CLUSTERS:
        if target_norm in cluster:
            for cand_norm, orig in norm_candidates.items():
                if cand_norm in cluster and cand_norm != target_norm:
                    return orig
    return None
