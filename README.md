# Tula: RAG-Powered Skill Verification Platform

Tula is a full-stack application designed to streamline the technical hiring process by automating skill verification. It addresses the challenges of the "AI-vs-AI hiring loop" where AI-generated resumes are filtered by keyword-based AI tools, often leading to the rejection of qualified candidates. Tula ensures a fair, skill-first, and intelligence-driven hiring process.

## 💡 What Tula Does

Tula verifies resume claims using adaptive, reasoning-based skill assessments. Instead of relying on keyword filtering, Tula evaluates the real capability behind every line on a resume.

-   **RAG-Powered Analysis:** Tula uses a Retrieval-Augmented Generation (RAG) pipeline to analyze resumes and job descriptions.
-   **Adaptive Assessments:** It generates dynamic, real-time questions to assess a candidate's skills.
-   **Skill-Based Ranking:** Applicants are ranked based on their verified skill performance, providing a mathematically validated shortlist of candidates.
-   **Fair and Efficient:** Tula makes hiring faster, fairer, and more reliable.

## 🏛️ Architecture

Tula is built with a modern, scalable architecture:

-   **Frontend:** A Next.js/React application with TypeScript, providing a user-friendly interface for hiring managers and candidates.
-   **Backend:** A Python-based backend powered by FastAPI, serving the core business logic and the RAG pipeline.
-   **Multi-Agent System:** A system of specialized agents (Parser, Retriever, Generator) that work together to process documents, retrieve relevant information, and generate assessment content.
-   **RAG Pipeline:** The core of Tula, this pipeline orchestrates the multi-agent system to deliver adaptive assessments.
-   **Vector Database:** Milvus is used for efficient storage and retrieval of vector embeddings of resumes and skills.
-   **Object Storage:** MinIO is used for storing and managing documents like resumes and job descriptions.
-   **Containerization:** The entire application is containerized with Docker for easy deployment and scalability.

## 🛠️ Technologies Used

-   **Frontend:** Next.js, React, TypeScript, Tailwind CSS
-   **Backend:** Python, FastAPI
-   **RAG & AI:** Multi-Agent Systems
-   **Databases:** Milvus (Vector DB), MinIO (Object Storage)
-   **Deployment:** Docker, Docker Compose

## 🚀 Getting Started

### Prerequisites

-   Docker and Docker Compose
-   Node.js and npm (for frontend development)
-   Python 3.10+ and pip (for backend development)

### Installation & Setup

1.  **Clone the repository:**
    ```bash
    git clone <repository-url>
    cd <repository-directory>
    ```

2.  **Set up environment variables:**
    Create a `.env` file in the root of the project and add the necessary environment variables. You can use the `.env.example` as a template.

3.  **Run the application:**
    ```bash
    docker-compose up --build
    ```
    This will start all the services, including the frontend, backend, Milvus, and MinIO.

-   The frontend will be available at `http://localhost:3000`.
-   The backend API will be available at `http://localhost:8000`.

## Usage

1.  **Submit a Job Application:** Candidates can apply for a job, and their resumes will be uploaded to the system.
2.  **Skill Verification:** Tula's RAG pipeline analyzes the resume and generates a set of questions to verify the skills mentioned.
3.  **Adaptive Assessment:** The candidate takes an adaptive test, with questions generated in real-time.
4.  **Candidate Shortlisting:** Hiring managers receive a shortlist of candidates ranked by their verified skills.
