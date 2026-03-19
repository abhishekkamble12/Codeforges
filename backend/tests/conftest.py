"""Shared pytest fixtures for the test suite."""

import sys
from pathlib import Path
import pytest
from httpx import AsyncClient, ASGITransport

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture
def sample_resume_text() -> str:
    """Return sample resume text for testing skill extraction."""
    return """
    John Doe — Senior Software Engineer

    EXPERIENCE
    Tech Corp Inc. | 2020-2024
    - Led development of microservices architecture using Python and FastAPI
    - Deployed containerized applications with Docker and Kubernetes on AWS
    - Built data pipelines using Apache Airflow and PostgreSQL
    - Implemented CI/CD pipelines with GitHub Actions
    - Managed team of 5 engineers using Agile/Scrum methodology

    SKILLS
    - Programming: Python (5 years), JavaScript (3 years), SQL (4 years)
    - Frameworks: FastAPI, React, Node.js
    - Tools: Docker, Kubernetes, Git, JIRA
    - Cloud: AWS (EC2, S3, Lambda, RDS)
    - Data: PostgreSQL, Redis, MongoDB
    """


@pytest.fixture
def sample_jd_text() -> str:
    """Return sample job description text for testing."""
    return """
    Senior Machine Learning Engineer — AI Startup

    Requirements:
    - 5+ years Python experience (required)
    - Strong knowledge of PyTorch or TensorFlow (required)
    - Experience with LLMs, fine-tuning, and RAG systems (required)
    - Proficiency in SQL and data pipelines (required)
    - Experience with Docker and Kubernetes (required)
    - Knowledge of vector databases (Pinecone, Qdrant, Weaviate)
    - Familiarity with HuggingFace Transformers
    - Strong communication and presentation skills

    Preferred:
    - Experience with Apache Spark
    - Knowledge of MLOps and CI/CD for ML
    - Experience with cloud platforms (AWS/GCP/Azure)
    - Lean Six Sigma certification
    """


@pytest.fixture
def sample_candidate_skills() -> list[dict]:
    """Return sample extracted candidate skills."""
    return [
        {"name": "Python", "category": "technical", "proficiency": "advanced", "evidence": "5 years", "years_experience": 5.0},
        {"name": "JavaScript", "category": "technical", "proficiency": "intermediate", "evidence": "3 years", "years_experience": 3.0},
        {"name": "SQL", "category": "technical", "proficiency": "advanced", "evidence": "4 years", "years_experience": 4.0},
        {"name": "FastAPI", "category": "tool", "proficiency": "advanced", "evidence": "Led development", "years_experience": None},
        {"name": "Docker", "category": "tool", "proficiency": "intermediate", "evidence": "Deployed containerized", "years_experience": None},
        {"name": "Kubernetes", "category": "tool", "proficiency": "intermediate", "evidence": "Docker and Kubernetes", "years_experience": None},
        {"name": "AWS Cloud", "category": "tool", "proficiency": "intermediate", "evidence": "AWS (EC2, S3, Lambda)", "years_experience": None},
        {"name": "React", "category": "tool", "proficiency": "intermediate", "evidence": "React", "years_experience": None},
        {"name": "Git", "category": "tool", "proficiency": "intermediate", "evidence": "Git", "years_experience": None},
        {"name": "PostgreSQL", "category": "tool", "proficiency": "intermediate", "evidence": "PostgreSQL", "years_experience": None},
    ]


@pytest.fixture
def sample_required_skills() -> list[dict]:
    """Return sample JD required skills."""
    return [
        {"name": "Python", "category": "technical", "required_proficiency": "advanced", "role_weight": 0.9, "context": "5+ years"},
        {"name": "PyTorch", "category": "tool", "required_proficiency": "intermediate", "role_weight": 0.85, "context": "strong knowledge"},
        {"name": "LLMs Basics", "category": "technical", "required_proficiency": "intermediate", "role_weight": 0.9, "context": "LLMs, fine-tuning"},
        {"name": "RAG Systems", "category": "technical", "required_proficiency": "intermediate", "role_weight": 0.85, "context": "RAG systems"},
        {"name": "SQL", "category": "technical", "required_proficiency": "intermediate", "role_weight": 0.7, "context": "SQL and data pipelines"},
        {"name": "Docker", "category": "tool", "required_proficiency": "intermediate", "role_weight": 0.7, "context": "Docker and Kubernetes"},
        {"name": "Kubernetes", "category": "tool", "required_proficiency": "intermediate", "role_weight": 0.6, "context": "Kubernetes"},
        {"name": "Vector Databases", "category": "technical", "required_proficiency": "intermediate", "role_weight": 0.7, "context": "vector databases"},
        {"name": "Hugging Face", "category": "tool", "required_proficiency": "intermediate", "role_weight": 0.65, "context": "HuggingFace Transformers"},
        {"name": "Communication", "category": "soft", "required_proficiency": "intermediate", "role_weight": 0.5, "context": "communication skills"},
    ]


@pytest.fixture
def async_client():
    """Return an async test client for the FastAPI app."""
    from main import app
    transport = ASGITransport(app=app)
    return AsyncClient(transport=transport, base_url="http://testserver")
