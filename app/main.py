from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers.pipeline import router as pipeline_router
from app.routers import test_session
from app.routers.auth_router import router as auth_router # Import auth_router

origins = [
    "http://localhost:3000",  # React/Next.js dev server
    "http://127.0.0.1:3000"
]

app = FastAPI(
    title="TULA Resume Skill Verification API",
    version="1.0.0",
    description="RAG-powered skill validation system backend"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(pipeline_router, prefix="/pipeline", tags=["pipeline"])
app.include_router(test_session.router)
app.include_router(auth_router) # Add auth_router

# Root endpoint
@app.get("/")
def root():
    return {"message": "Backend running successfully!"}
