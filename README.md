# AI-Adaptive Onboarding Engine

This repository contains the complete source code for the AI-Adaptive Onboarding Engine (Digital Twin of the Workforce), split into two main components:
- **`front/`**: A Next.js 15 / React frontend featuring a premium dark glassmorphic "Technical Luxury" design.
- **`backend/`**: A FastAPI backend powered by LangGraph, Supabase, and Groq LLMs that dynamically generates personalized learning pathways based on resume and job description gap analysis.

youtube url = https://www.youtube.com/watch?v=rn_sJ9c8PVo

## Repository Structure

- [`/front`](./front/) - The Next.js frontend application.
- [`/backend`](./backend/) - The FastAPI + LangGraph backend engine.

## Getting Started

### 1. Backend Setup
Navigate to the `backend/` directory to setup and start the API and LangGraph pipeline.

```bash
cd backend
cp .env.example .env
# Fill in your .env with required keys (Groq, Supabase, etc.)

# Start the backend services
docker-compose up --build -d
```
See the [Backend README](./backend/README.md) for full documentation and API specifications.

### 2. Frontend Setup
Navigate to the `front/` directory to install dependencies and run the development server.

```bash
cd front
npm install
npm run dev
```
The application will be accessible at `http://localhost:3000`.

## Architecture Overview

1. **Client**: The Next.js frontend sends resumes and JDs to the backend.
2. **Analysis**: The FastAPI backend extracts text via PyMuPDF/DOCX, embeds it using SentenceTransformer, and runs a semantic gap analysis.
3. **Graph Generation**: LangGraph orchestrates the logic, resolving prerequisites via NetworkX and dynamically fetching course resources via the YouTube API.
4. **Result**: The user is presented with a grounded, interactive learning pathway to bridge their specific skill gaps.
