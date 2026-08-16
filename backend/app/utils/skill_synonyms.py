"""
Skill Synonyms and Canonicalization Utility.

Maps variations, common abbreviations, frameworks, and typos to standard canonical skill names.
Ensures consistent skill matching across resume parsing, role prediction, roadmap generation,
and job matching.
"""

from typing import Dict, List, Optional, Set

# Mapping of lowercase skill aliases to canonical formatted names
SKILL_SYNONYMS: Dict[str, str] = {
    # Programming Languages
    "python": "Python",
    "python3": "Python",
    "py": "Python",
    "javascript": "JavaScript",
    "js": "JavaScript",
    "ecmascript": "JavaScript",
    "typescript": "TypeScript",
    "ts": "TypeScript",
    "java": "Java",
    "c++": "C++",
    "cpp": "C++",
    "c#": "C#",
    "csharp": "C#",
    "golang": "Go",
    "go": "Go",
    "rust": "Rust",
    "php": "PHP",
    "ruby": "Ruby",
    "scala": "Scala",
    "r": "R",
    "r lang": "R",
    "r programming": "R",
    "sql": "SQL",
    "html": "HTML",
    "html5": "HTML",
    "css": "CSS",
    "css3": "CSS",
    "sass": "Sass",
    "scss": "Sass",

    # Web & Backend Frameworks
    "fastapi": "FastAPI",
    "fast api": "FastAPI",
    "flask": "Flask",
    "django": "Django",
    "node": "Node.js",
    "nodejs": "Node.js",
    "node.js": "Node.js",
    "express": "Express.js",
    "expressjs": "Express.js",
    "express.js": "Express.js",
    "spring": "Spring Boot",
    "spring boot": "Spring Boot",
    "springboot": "Spring Boot",
    "nest": "NestJS",
    "nestjs": "NestJS",
    "rest": "REST APIs",
    "rest api": "REST APIs",
    "rest apis": "REST APIs",
    "restful": "REST APIs",
    "restful apis": "REST APIs",
    "graphql": "GraphQL",
    "grpc": "gRPC",

    # Frontend Frameworks & Libraries
    "react": "React",
    "reactjs": "React",
    "react.js": "React",
    "next": "Next.js",
    "nextjs": "Next.js",
    "next.js": "Next.js",
    "vue": "Vue.js",
    "vuejs": "Vue.js",
    "vue.js": "Vue.js",
    "angular": "Angular",
    "angularjs": "Angular",
    "redux": "Redux",
    "tailwind": "Tailwind CSS",
    "tailwindcss": "Tailwind CSS",
    "bootstrap": "Bootstrap",

    # Data Science & ML / AI
    "pandas": "Pandas",
    "numpy": "NumPy",
    "scipy": "SciPy",
    "scikit-learn": "Scikit-Learn",
    "scikitlearn": "Scikit-Learn",
    "sklearn": "Scikit-Learn",
    "tensorflow": "TensorFlow",
    "tf": "TensorFlow",
    "pytorch": "PyTorch",
    "torch": "PyTorch",
    "keras": "Keras",
    "machine learning": "Machine Learning",
    "ml": "Machine Learning",
    "deep learning": "Deep Learning",
    "dl": "Deep Learning",
    "nlp": "NLP",
    "natural language processing": "NLP",
    "computer vision": "Computer Vision",
    "cv": "Computer Vision",
    "llm": "LLM",
    "llms": "LLM",
    "large language models": "LLM",
    "genai": "Generative AI",
    "generative ai": "Generative AI",
    "langchain": "LangChain",
    "statistics": "Statistics",
    "stats": "Statistics",
    "data analysis": "Data Analysis",
    "data visualization": "Data Visualization",

    # Databases & Storage
    "mongodb": "MongoDB",
    "mongo": "MongoDB",
    "postgresql": "PostgreSQL",
    "postgres": "PostgreSQL",
    "mysql": "MySQL",
    "sqlite": "SQLite",
    "redis": "Redis",
    "cassandra": "Cassandra",
    "dynamodb": "DynamoDB",
    "elasticsearch": "Elasticsearch",

    # Cloud & DevOps
    "docker": "Docker",
    "kubernetes": "Kubernetes",
    "k8s": "Kubernetes",
    "aws": "AWS",
    "amazon web services": "AWS",
    "azure": "Azure",
    "gcp": "GCP",
    "google cloud": "GCP",
    "google cloud platform": "GCP",
    "cloud": "Cloud",
    "linux": "Linux",
    "bash": "Bash",
    "shell": "Bash",
    "ci/cd": "CI/CD",
    "cicd": "CI/CD",
    "github actions": "GitHub Actions",
    "jenkins": "Jenkins",
    "terraform": "Terraform",
    "ansible": "Ansible",
    "git": "Git",
    "github": "Git",
    "gitlab": "Git",

    # Analytics & Business Intelligence
    "power bi": "Power BI",
    "powerbi": "Power BI",
    "tableau": "Tableau",
    "excel": "Excel",
    "ms excel": "Excel",
    "microsoft excel": "Excel",
    "advanced excel": "Excel",

    # Soft & Professional Skills
    "communication": "Communication",
    "teamwork": "Teamwork",
    "collaboration": "Teamwork",
    "problem solving": "Problem Solving",
    "agile": "Agile",
    "scrum": "Agile",
    "leadership": "Leadership",
}


def canonicalize_skill(skill: str) -> str:
    """
    Return the canonical name for a skill, or properly title-cased if not in dictionary.
    """
    if not skill:
        return ""
    cleaned = skill.strip()
    key = cleaned.lower()
    return SKILL_SYNONYMS.get(key, cleaned)


def canonicalize_skills(skills: Optional[List[str]]) -> List[str]:
    """
    Trim, canonicalize aliases, and deduplicate skills while preserving first-seen order.
    """
    if not skills:
        return []
    
    seen: Set[str] = set()
    result: List[str] = []
    
    for s in skills:
        if not s:
            continue
        canonical = canonicalize_skill(s)
        if not canonical:
            continue
        key = canonical.lower()
        if key not in seen:
            seen.add(key)
            result.append(canonical)
            
    return result
