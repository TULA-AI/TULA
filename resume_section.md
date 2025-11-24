**Tula: RAG-Powered Skill Verification Platform**

*   Developed a full-stack application to address inefficiencies in technical hiring by automating skill verification. Tula leverages a multi-agent architecture and a Retrieval-Augmented Generation (RAG) pipeline to analyze resumes, generate adaptive skill assessments, and provide a ranked shortlist of candidates.
*   **Key Contributions:**
    *   Designed and implemented a multi-agent system comprising **Generator, Parser, and Retriever agents** to intelligently process documents and generate dynamic assessment content.
    *   Developed the backend API using Python and FastAPI, creating endpoints for the RAG pipeline, user authentication, and test sessions.
    *   Engineered the core RAG pipeline to extract skills from resumes, match them against job descriptions, and generate relevant, real-time questions to assess candidate capabilities.
    *   Built the frontend with Next.js, React, and TypeScript, creating a user-friendly interface for hiring managers to review candidates and for candidates to take assessments.
    *   Integrated Milvus for vector storage and retrieval, and MinIO for object storage, within a containerized Docker environment.
*   **Technologies:** Python, FastAPI, Next.js, React, TypeScript, Docker, Milvus, MinIO, RAG, Multi-Agent Systems.
