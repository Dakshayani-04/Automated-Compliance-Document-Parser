"""FastAPI backend for Compliance Document Parser."""
from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from typing import Optional, List
import uuid
import os
import logging
from pathlib import Path
from datetime import datetime

from config import get_settings, ensure_directories
from src.analyzer import ComplianceAnalyzer

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Compliance Document Parser API",
    description="AI-powered compliance document analysis using RAG",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure directories exist
ensure_directories()
settings = get_settings()

# In-memory storage for analysis jobs (use database in production)
analysis_jobs = {}


class AnalysisRequest(BaseModel):
    """Request model for document analysis."""
    standard: str
    document_name: Optional[str] = None


class AnalysisResponse(BaseModel):
    """Response model for analysis results."""
    job_id: str
    status: str
    message: str


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Compliance Document Parser API",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "standards": "/standards",
            "upload": "/upload",
            "analyze": "/analyze/{job_id}",
            "results": "/results/{job_id}"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/standards")
async def get_standards():
    """Get available compliance standards."""
    try:
        analyzer = ComplianceAnalyzer(
            api_key=settings.openai_api_key,
            vector_db_path=settings.vector_db_path
        )
        standards = analyzer.get_available_standards()
        
        return {
            "standards": standards,
            "count": len(standards)
        }
    except Exception as e:
        logger.error(f"Error fetching standards: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    """
    Upload a PDF document for analysis.
    
    Returns a job_id for tracking the upload.
    """
    # Validate file type
    if not file.filename.endswith('.pdf'):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported"
        )
    
    # Generate unique job ID
    job_id = str(uuid.uuid4())
    
    # Save file
    upload_path = Path(settings.upload_dir) / f"{job_id}_{file.filename}"
    
    try:
        content = await file.read()
        with open(upload_path, 'wb') as f:
            f.write(content)
        
        # Store job info
        analysis_jobs[job_id] = {
            "job_id": job_id,
            "filename": file.filename,
            "file_path": str(upload_path),
            "status": "uploaded",
            "uploaded_at": datetime.utcnow().isoformat(),
            "file_size": len(content)
        }
        
        logger.info(f"File uploaded: {job_id} - {file.filename}")
        
        return {
            "job_id": job_id,
            "filename": file.filename,
            "status": "uploaded",
            "message": "File uploaded successfully. Use /analyze endpoint to start analysis."
        }
        
    except Exception as e:
        logger.error(f"Error uploading file: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to upload file: {str(e)}")


@app.post("/analyze/{job_id}")
async def analyze_document(
    job_id: str,
    request: AnalysisRequest,
    background_tasks: BackgroundTasks
):
    """
    Start compliance analysis on an uploaded document.
    
    The analysis runs in the background.
    """
    # Check if job exists
    if job_id not in analysis_jobs:
        raise HTTPException(status_code=404, detail="Job ID not found")
    
    job = analysis_jobs[job_id]
    
    if job["status"] != "uploaded":
        raise HTTPException(
            status_code=400,
            detail=f"Job already in state: {job['status']}"
        )
    
    # Update job status
    job["status"] = "analyzing"
    job["standard"] = request.standard
    job["analysis_started_at"] = datetime.utcnow().isoformat()
    
    # Run analysis in background
    background_tasks.add_task(
        run_analysis,
        job_id=job_id,
        pdf_path=job["file_path"],
        standard=request.standard,
        document_name=request.document_name or job["filename"]
    )
    
    return {
        "job_id": job_id,
        "status": "analyzing",
        "message": "Analysis started. Check /results/{job_id} for results."
    }


def run_analysis(job_id: str, pdf_path: str, standard: str, document_name: str):
    """
    Run compliance analysis (background task).
    
    Args:
        job_id: Job identifier
        pdf_path: Path to PDF file
        standard: Compliance standard
        document_name: Document name
    """
    try:
        logger.info(f"Starting analysis for job {job_id}")
        
        # Initialize analyzer
        analyzer = ComplianceAnalyzer(
            api_key=settings.openai_api_key,
            vector_db_path=f"{settings.vector_db_path}/{job_id}"
        )
        
        # Run analysis
        results = analyzer.analyze_document(
            pdf_path=pdf_path,
            standard=standard,
            document_name=document_name
        )
        
        # Update job with results
        analysis_jobs[job_id]["status"] = "completed"
        analysis_jobs[job_id]["results"] = results
        analysis_jobs[job_id]["completed_at"] = datetime.utcnow().isoformat()
        
        logger.info(f"Analysis completed for job {job_id}")
        
    except Exception as e:
        logger.error(f"Analysis failed for job {job_id}: {e}")
        analysis_jobs[job_id]["status"] = "failed"
        analysis_jobs[job_id]["error"] = str(e)
        analysis_jobs[job_id]["failed_at"] = datetime.utcnow().isoformat()


@app.get("/status/{job_id}")
async def get_job_status(job_id: str):
    """Get the status of an analysis job."""
    if job_id not in analysis_jobs:
        raise HTTPException(status_code=404, detail="Job ID not found")
    
    job = analysis_jobs[job_id]
    
    return {
        "job_id": job_id,
        "status": job["status"],
        "filename": job.get("filename"),
        "uploaded_at": job.get("uploaded_at"),
        "analysis_started_at": job.get("analysis_started_at"),
        "completed_at": job.get("completed_at"),
        "failed_at": job.get("failed_at"),
        "error": job.get("error")
    }


@app.get("/results/{job_id}")
async def get_analysis_results(job_id: str, detail: bool = True):
    """
    Get analysis results for a job.
    
    Args:
        job_id: Job identifier
        detail: Include detailed results (default: True)
    """
    if job_id not in analysis_jobs:
        raise HTTPException(status_code=404, detail="Job ID not found")
    
    job = analysis_jobs[job_id]
    
    if job["status"] != "completed":
        return {
            "job_id": job_id,
            "status": job["status"],
            "message": f"Analysis is {job['status']}. Results not yet available.",
            "error": job.get("error")
        }
    
    results = job["results"]
    
    if not detail:
        # Return summary only
        return {
            "job_id": job_id,
            "status": "completed",
            "summary": results.get("summary"),
            "executive_summary": results.get("executive_summary"),
            "metadata": results.get("metadata")
        }
    
    # Return full results
    return {
        "job_id": job_id,
        "status": "completed",
        **results
    }


@app.get("/results/{job_id}/summary")
async def get_summary(job_id: str):
    """Get only the summary for a completed analysis."""
    if job_id not in analysis_jobs:
        raise HTTPException(status_code=404, detail="Job ID not found")
    
    job = analysis_jobs[job_id]
    
    if job["status"] != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Analysis is {job['status']}. Results not yet available."
        )
    
    results = job["results"]
    
    return {
        "job_id": job_id,
        "document_name": results.get("document_name"),
        "standard": results.get("standard"),
        "summary": results.get("summary"),
        "executive_summary": results.get("executive_summary")
    }


@app.get("/results/{job_id}/gaps")
async def get_compliance_gaps(job_id: str):
    """Get compliance gaps for a completed analysis."""
    if job_id not in analysis_jobs:
        raise HTTPException(status_code=404, detail="Job ID not found")
    
    job = analysis_jobs[job_id]
    
    if job["status"] != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Analysis is {job['status']}. Results not yet available."
        )
    
    results = job["results"]
    summary = results.get("summary", {})
    
    return {
        "job_id": job_id,
        "document_name": results.get("document_name"),
        "standard": results.get("standard"),
        "compliance_score": summary.get("overall_compliance_score"),
        "gaps": summary.get("compliance_gaps", [])
    }


@app.delete("/jobs/{job_id}")
async def delete_job(job_id: str):
    """Delete a job and its associated files."""
    if job_id not in analysis_jobs:
        raise HTTPException(status_code=404, detail="Job ID not found")
    
    job = analysis_jobs[job_id]
    
    # Delete uploaded file
    try:
        file_path = Path(job["file_path"])
        if file_path.exists():
            file_path.unlink()
    except Exception as e:
        logger.warning(f"Failed to delete file: {e}")
    
    # Delete job
    del analysis_jobs[job_id]
    
    return {
        "job_id": job_id,
        "message": "Job deleted successfully"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=True
    )
