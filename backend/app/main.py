"""FastAPI entry point:  uvicorn app.main:app --reload"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import config
from .api import router

app = FastAPI(
    title="CareerPath AI",
    version="1.0.0",
    description="Resume analysis, job matching and career guidance. Resumes are processed in memory and never stored.",
)
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS, allow_methods=["GET", "POST"], allow_headers=["*"])
app.include_router(router)
