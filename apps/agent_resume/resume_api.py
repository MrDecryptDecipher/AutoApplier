"""
🚀 AutoApplier-X Resume Embedding API
REST endpoints /resume/json and /resume/embeds for external recruiter access
"""

import json
import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime
from fastapi import FastAPI, HTTPException, Depends, Security, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import structlog
from sentence_transformers import SentenceTransformer
import numpy as np
from .cv_parser import CVParser, ParsedResume
from .jd_analyzer import JDAnalyzer, AnalyzedJD
from .cv_tailor import CVTailor, TailoringStrategy
from .ats_optimizer import ATSOptimizer
from ..shared import get_logger, get_config, SecurityVault

logger = structlog.get_logger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="AutoApplier-X Resume API",
    description="Advanced resume processing and embedding API for recruiters and HR systems",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()
vault = SecurityVault()

# Initialize components
cv_parser = CVParser()
jd_analyzer = JDAnalyzer()
cv_tailor = CVTailor()
ats_optimizer = ATSOptimizer()

# Initialize sentence transformer for embeddings
try:
    embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
    logger.info("Sentence transformer model loaded")
except Exception as e:
    logger.error("Failed to load sentence transformer", error=str(e))
    embedding_model = None


# Pydantic models for API
class ResumeUploadRequest(BaseModel):
    file_content: str = Field(..., description="Base64 encoded resume file content")
    file_name: str = Field(..., description="Original file name")
    file_type: str = Field(default="docx", description="File type (docx, pdf)")


class JobDescriptionRequest(BaseModel):
    job_description: str = Field(..., description="Job description text")
    job_url: Optional[str] = Field(None, description="Job posting URL")


class TailoringRequest(BaseModel):
    resume_id: str = Field(..., description="Resume identifier")
    job_description: str = Field(..., description="Job description text")
    strategy: str = Field(default="moderate", description="Tailoring strategy")


class EmbeddingRequest(BaseModel):
    text: str = Field(..., description="Text to generate embeddings for")
    model: str = Field(default="sentence-transformer", description="Embedding model to use")


class ResumeResponse(BaseModel):
    resume_id: str
    parsed_resume: Dict[str, Any]
    processing_time: float
    created_at: str


class JobAnalysisResponse(BaseModel):
    analysis_id: str
    analyzed_jd: Dict[str, Any]
    processing_time: float
    created_at: str


class TailoringResponse(BaseModel):
    tailoring_id: str
    original_resume: Dict[str, Any]
    tailored_resume: Dict[str, Any]
    changes_made: List[Dict[str, Any]]
    match_improvement: float
    processing_time: float
    created_at: str


class EmbeddingResponse(BaseModel):
    embeddings: List[float]
    model_used: str
    dimension: int
    processing_time: float


class ATSOptimizationResponse(BaseModel):
    optimization_id: str
    compatibility_score: float
    compatibility_level: str
    issues_found: List[Dict[str, Any]]
    improvements_made: List[str]
    processing_time: float


# Authentication dependency
async def verify_token(credentials: HTTPAuthorizationCredentials = Security(security)):
    """Verify API token"""
    token = credentials.credentials
    
    # Get valid tokens from vault
    valid_tokens = vault.get_credential('api', 'tokens')
    if not valid_tokens or token not in valid_tokens.get('tokens', []):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return token


# API Endpoints
@app.get("/")
async def root():
    """API root endpoint"""
    return {
        "service": "AutoApplier-X Resume API",
        "version": "1.0.0",
        "status": "operational",
        "endpoints": {
            "resume_parsing": "/resume/parse",
            "resume_json": "/resume/json/{resume_id}",
            "resume_embeddings": "/resume/embeds/{resume_id}",
            "job_analysis": "/job/analyze",
            "resume_tailoring": "/resume/tailor",
            "ats_optimization": "/resume/ats-optimize"
        }
    }


@app.post("/resume/parse", response_model=ResumeResponse)
async def parse_resume(
    request: ResumeUploadRequest,
    token: str = Depends(verify_token)
):
    """Parse uploaded resume file"""
    try:
        start_time = datetime.utcnow()
        
        # Decode file content (simplified - would handle base64 in production)
        # For now, assume file_content is the file path
        file_path = request.file_content
        
        # Parse resume
        parsed_resume = cv_parser.parse_docx(file_path)
        
        # Generate unique ID
        resume_id = f"resume_{start_time.timestamp()}"
        
        # Store in database (simplified)
        # In production, would store in database with proper ID management
        
        processing_time = (datetime.utcnow() - start_time).total_seconds()
        
        logger.info("Resume parsed via API", resume_id=resume_id, processing_time=processing_time)
        
        return ResumeResponse(
            resume_id=resume_id,
            parsed_resume=json.loads(cv_parser.to_json(parsed_resume)),
            processing_time=processing_time,
            created_at=start_time.isoformat()
        )
        
    except Exception as e:
        logger.error("Resume parsing failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Resume parsing failed: {str(e)}")


@app.get("/resume/json/{resume_id}")
async def get_resume_json(
    resume_id: str,
    token: str = Depends(verify_token)
):
    """Get resume in JSON format"""
    try:
        # In production, would retrieve from database
        # For now, return a placeholder response
        
        return {
            "resume_id": resume_id,
            "message": "Resume JSON retrieval - would fetch from database in production",
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error("Resume JSON retrieval failed", resume_id=resume_id, error=str(e))
        raise HTTPException(status_code=404, detail="Resume not found")


@app.get("/resume/embeds/{resume_id}", response_model=EmbeddingResponse)
async def get_resume_embeddings(
    resume_id: str,
    token: str = Depends(verify_token)
):
    """Get resume embeddings for similarity matching"""
    try:
        start_time = datetime.utcnow()
        
        if not embedding_model:
            raise HTTPException(status_code=503, detail="Embedding model not available")
        
        # In production, would retrieve resume from database
        # For now, create a sample text
        resume_text = "Sample resume text for embedding generation"
        
        # Generate embeddings
        embeddings = embedding_model.encode(resume_text)
        
        processing_time = (datetime.utcnow() - start_time).total_seconds()
        
        logger.info("Resume embeddings generated", resume_id=resume_id, processing_time=processing_time)
        
        return EmbeddingResponse(
            embeddings=embeddings.tolist(),
            model_used="all-MiniLM-L6-v2",
            dimension=len(embeddings),
            processing_time=processing_time
        )
        
    except Exception as e:
        logger.error("Embedding generation failed", resume_id=resume_id, error=str(e))
        raise HTTPException(status_code=500, detail=f"Embedding generation failed: {str(e)}")


@app.post("/job/analyze", response_model=JobAnalysisResponse)
async def analyze_job_description(
    request: JobDescriptionRequest,
    token: str = Depends(verify_token)
):
    """Analyze job description and extract requirements"""
    try:
        start_time = datetime.utcnow()
        
        # Analyze job description
        analyzed_jd = await jd_analyzer.analyze_job_description(
            request.job_description,
            request.job_url
        )
        
        # Generate unique ID
        analysis_id = f"jd_analysis_{start_time.timestamp()}"
        
        processing_time = (datetime.utcnow() - start_time).total_seconds()
        
        logger.info("Job description analyzed via API", analysis_id=analysis_id, processing_time=processing_time)
        
        return JobAnalysisResponse(
            analysis_id=analysis_id,
            analyzed_jd=json.loads(jd_analyzer.to_json(analyzed_jd)),
            processing_time=processing_time,
            created_at=start_time.isoformat()
        )
        
    except Exception as e:
        logger.error("Job analysis failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Job analysis failed: {str(e)}")


@app.post("/resume/tailor", response_model=TailoringResponse)
async def tailor_resume(
    request: TailoringRequest,
    token: str = Depends(verify_token)
):
    """Tailor resume for specific job description"""
    try:
        start_time = datetime.utcnow()
        
        # In production, would retrieve resume from database
        # For now, create a sample resume
        sample_resume = ParsedResume()
        sample_resume.summary = "Sample professional summary"
        
        # Analyze job description
        analyzed_jd = await jd_analyzer.analyze_job_description(request.job_description)
        
        # Parse strategy
        try:
            strategy = TailoringStrategy(request.strategy)
        except ValueError:
            strategy = TailoringStrategy.MODERATE
        
        # Tailor resume
        tailoring_result = await cv_tailor.tailor_resume(sample_resume, analyzed_jd, strategy)
        
        # Generate unique ID
        tailoring_id = f"tailoring_{start_time.timestamp()}"
        
        processing_time = (datetime.utcnow() - start_time).total_seconds()
        
        logger.info("Resume tailored via API", tailoring_id=tailoring_id, processing_time=processing_time)
        
        return TailoringResponse(
            tailoring_id=tailoring_id,
            original_resume=json.loads(cv_parser.to_json(tailoring_result.original_resume)),
            tailored_resume=json.loads(cv_parser.to_json(tailoring_result.tailored_resume)),
            changes_made=[{
                "section": change.section,
                "type": change.change_type,
                "reason": change.reason,
                "confidence": change.confidence
            } for change in tailoring_result.changes_made],
            match_improvement=tailoring_result.match_score_improvement,
            processing_time=processing_time,
            created_at=start_time.isoformat()
        )
        
    except Exception as e:
        logger.error("Resume tailoring failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Resume tailoring failed: {str(e)}")


@app.post("/resume/ats-optimize", response_model=ATSOptimizationResponse)
async def optimize_resume_for_ats(
    request: ResumeUploadRequest,
    token: str = Depends(verify_token)
):
    """Optimize resume for ATS compatibility"""
    try:
        start_time = datetime.utcnow()
        
        # Parse resume (simplified)
        file_path = request.file_content
        parsed_resume = cv_parser.parse_docx(file_path)
        
        # Optimize for ATS
        optimization_result = ats_optimizer.optimize_resume(parsed_resume)
        
        # Generate unique ID
        optimization_id = f"ats_opt_{start_time.timestamp()}"
        
        processing_time = (datetime.utcnow() - start_time).total_seconds()
        
        logger.info("Resume ATS optimized via API", optimization_id=optimization_id, processing_time=processing_time)
        
        return ATSOptimizationResponse(
            optimization_id=optimization_id,
            compatibility_score=optimization_result.compatibility_score,
            compatibility_level=optimization_result.compatibility_level.value,
            issues_found=[{
                "type": issue.issue_type,
                "severity": issue.severity,
                "description": issue.description,
                "recommendation": issue.recommendation,
                "section": issue.section
            } for issue in optimization_result.issues_found],
            improvements_made=optimization_result.improvements_made,
            processing_time=processing_time
        )
        
    except Exception as e:
        logger.error("ATS optimization failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"ATS optimization failed: {str(e)}")


@app.post("/embeddings/generate", response_model=EmbeddingResponse)
async def generate_embeddings(
    request: EmbeddingRequest,
    token: str = Depends(verify_token)
):
    """Generate embeddings for arbitrary text"""
    try:
        start_time = datetime.utcnow()
        
        if not embedding_model:
            raise HTTPException(status_code=503, detail="Embedding model not available")
        
        # Generate embeddings
        embeddings = embedding_model.encode(request.text)
        
        processing_time = (datetime.utcnow() - start_time).total_seconds()
        
        logger.info("Embeddings generated via API", text_length=len(request.text), processing_time=processing_time)
        
        return EmbeddingResponse(
            embeddings=embeddings.tolist(),
            model_used=request.model,
            dimension=len(embeddings),
            processing_time=processing_time
        )
        
    except Exception as e:
        logger.error("Embedding generation failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Embedding generation failed: {str(e)}")


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "components": {
            "cv_parser": "operational",
            "jd_analyzer": "operational",
            "cv_tailor": "operational",
            "ats_optimizer": "operational",
            "embedding_model": "operational" if embedding_model else "unavailable"
        }
    }


@app.get("/metrics")
async def get_metrics(token: str = Depends(verify_token)):
    """Get API usage metrics"""
    return {
        "message": "Metrics endpoint - would return Prometheus metrics in production",
        "timestamp": datetime.utcnow().isoformat()
    }


# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    logger.error("HTTP exception", status_code=exc.status_code, detail=exc.detail)
    return {"error": exc.detail, "status_code": exc.status_code}


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logger.error("Unhandled exception", error=str(exc))
    return {"error": "Internal server error", "status_code": 500}


# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize API on startup"""
    logger.info("AutoApplier-X Resume API starting up")
    
    # Initialize API tokens if not exists
    existing_tokens = vault.get_credential('api', 'tokens')
    if not existing_tokens:
        # Generate a default token for development
        default_token = "autoapplier_dev_token_2024"
        vault.store_credential('api', 'tokens', {'tokens': [default_token]})
        logger.info("Default API token created for development")


# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("AutoApplier-X Resume API shutting down")


if __name__ == "__main__":
    import uvicorn
    
    config = get_config()
    
    uvicorn.run(
        "resume_api:app",
        host=config.api.host,
        port=config.api.port,
        reload=config.api.reload,
        workers=1 if config.api.reload else config.api.workers
    )
