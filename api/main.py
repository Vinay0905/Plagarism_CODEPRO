"""
FastAPI Main Application

Plagiarism Detection REST API with Streamlit integration
"""

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
import base64
import io
import tempfile
from pathlib import Path
import pandas as pd

from api.models import (
    DetectionRequest, DetectionResponse, JobStatus,
    HealthResponse, NetworkGraphResponse, RiskLevel,
    GraphNode, GraphEdge, GraphCluster
)
from api.storage import storage
from core.detector import run_detection, load_submissions_from_csv
from core.report_generator import generate_pdf_report
from utils.graph_utils import (
    build_plagiarism_graph, detect_clusters,
    calculate_node_metrics
)


# Create FastAPI app
app = FastAPI(
    title="Plagiarism Detector API",
    description="REST API for code plagiarism detection using Winnowing algorithm",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
STREAMLIT_BASE_URL = "http://localhost:8501"


@app.get("/", tags=["root"])
async def root():
    """Root endpoint"""
    return {
        "message": "Plagiarism Detector API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/api/v1/health", response_model=HealthResponse, tags=["health"])
async def health_check():
    """Health check endpoint"""
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        endpoints=[
            "POST /api/v1/detect",
            "GET /api/v1/results/{job_id}",
            "GET /api/v1/report/pdf/{job_id}",
            "GET /api/v1/graph/{job_id}",
            "GET /api/v1/streamlit/{job_id}"
        ]
    )


@app.post("/api/v1/detect", response_model=DetectionResponse, tags=["detection"])
async def run_plagiarism_detection(request: DetectionRequest):
    """
    Run plagiarism detection on uploaded CSV data
    
    - **csv_content**: Base64 encoded CSV or raw CSV text
    - **parameters**: Detection parameters (k, w, threshold, project_name)
    
    Returns job_id and Streamlit URL for viewing results
    """
    try:
        # Create job
        job_id = storage.create_job()
        
        # Decode CSV content
        try:
            # Try base64 decode
            csv_bytes = base64.b64decode(request.csv_content)
            csv_text = csv_bytes.decode('utf-8')
        except:
            # Assume it's already plain text
            csv_text = request.csv_content
        
        # Save to temp file
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.csv') as tmp:
            tmp.write(csv_text)
            temp_csv_path = tmp.name
        
        try:
            # Run detection
            results_df = run_detection(
                csv_path=temp_csv_path,
                output_path=f"job_{job_id}_results.csv",
                k=request.parameters.k,
                w=request.parameters.w,
                threshold=request.parameters.threshold,
                log_file=f"job_{job_id}.log",
                verbose=False
            )
            
            # Load submissions for code viewing
            submissions, languages = load_submissions_from_csv(temp_csv_path)
            
            # Update job with results
            storage.update_job(
                job_id,
                status="completed",
                results_df=results_df,
                submissions=submissions,
                languages=languages,
                parameters=request.parameters.dict()
            )
            
            # Prepare response
            filtered_df = results_df[results_df['similarity_score'] >= request.parameters.threshold]
            
            pairs = []
            for _, row in filtered_df.head(50).iterrows():
                score = row['similarity_score']
                if score >= 0.8:
                    risk = RiskLevel.HIGH
                elif score >= 0.5:
                    risk = RiskLevel.MODERATE
                else:
                    risk = RiskLevel.LOW
                
                pairs.append({
                    "student1": row['student1'],
                    "student2": row['student2'],
                    "raw_similarity": float(row.get('raw_similarity', score)),
                    "similarity_score": float(score),
                    "risk_level": risk
                })
            
            streamlit_url = f"{STREAMLIT_BASE_URL}?job_id={job_id}"
            
            return DetectionResponse(
                job_id=job_id,
                status="completed",
                streamlit_url=streamlit_url,
                results={
                    "total_submissions": len(submissions),
                    "total_comparisons": len(results_df),
                    "flagged_pairs": len(filtered_df),
                    "perfect_matches": len(results_df[results_df['similarity_score'] >= 0.9999]),
                    "pairs": pairs
                }
            )
            
        finally:
            # Cleanup temp file
            Path(temp_csv_path).unlink(missing_ok=True)
    
    except Exception as e:
        storage.update_job(job_id, status="failed", error=str(e))
        raise HTTPException(status_code=500, detail=f"Detection failed: {str(e)}")


@app.get("/api/v1/results/{job_id}", response_model=JobStatus, tags=["results"])
async def get_results(job_id: str):
    """
    Get detection results for a job
    """
    job = storage.get_job(job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if job['status'] == 'failed':
        return JobStatus(
            job_id=job_id,
            status="failed",
            error=job.get('error')
        )
    
    if job['status'] == 'pending':
        return JobStatus(
            job_id=job_id,
            status="pending"
        )
    
    # Job completed
    results_df = job['results_df']
    params = job['parameters']
    threshold = params.get('threshold', 0.7)
    
    filtered_df = results_df[results_df['similarity_score'] >= threshold]
    
    pairs = []
    for _, row in filtered_df.head(50).iterrows():
        score = row['similarity_score']
        if score >= 0.8:
            risk = RiskLevel.HIGH
        elif score >= 0.5:
            risk = RiskLevel.MODERATE
        else:
            risk = RiskLevel.LOW
        
        pairs.append({
            "student1": row['student1'],
            "student2": row['student2'],
            "raw_similarity": float(row.get('raw_similarity', score)),
            "similarity_score": float(score),
            "risk_level": risk
        })
    
    return JobStatus(
        job_id=job_id,
        status="completed",
        streamlit_url=f"{STREAMLIT_BASE_URL}?job_id={job_id}",
        results={
            "total_submissions": len(job['submissions']),
            "total_comparisons": len(results_df),
            "flagged_pairs": len(filtered_df),
            "pairs": pairs
        }
    )


@app.get("/api/v1/streamlit/{job_id}", tags=["streamlit"])
async def get_streamlit_url(job_id: str):
    """
    Get Streamlit URL for interactive results viewing
    """
    if not storage.job_exists(job_id):
        raise HTTPException(status_code=404, detail="Job not found")
    
    return {
        "job_id": job_id,
        "streamlit_url": f"{STREAMLIT_BASE_URL}?job_id={job_id}",
        "description": "Open this URL to view interactive results with code comparison and network graphs"
    }


@app.get("/api/v1/report/pdf/{job_id}", tags=["reports"])
async def download_pdf_report(job_id: str):
    """
    Download PDF report for a job
    """
    job = storage.get_job(job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if job['status'] != 'completed':
        raise HTTPException(status_code=400, detail="Job not completed")
    
    results_df = job['results_df']
    params = job['parameters']
    
    # Generate PDF
    pdf_path = f"report_{job_id}.pdf"
    
    try:
        generate_pdf_report(
            results_df=results_df,
            output_path=pdf_path,
            project_name=params.get('project_name', 'Plagiarism Detection'),
            threshold=params.get('threshold', 0.7),
            k=params.get('k', 5),
            w=params.get('w', 10),
            total_submissions=len(job['submissions']),
            total_comparisons=len(results_df)
        )
        
        # Return PDF file
        return FileResponse(
            pdf_path,
            media_type="application/pdf",
            filename=f"plagiarism_report_{job_id}.pdf"
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {str(e)}")
    
    finally:
        # Cleanup will happen after response is sent
        pass


@app.get("/api/v1/graph/{job_id}", response_model=NetworkGraphResponse, tags=["graph"])
async def get_network_graph(job_id: str, threshold: float = 0.7):
    """
    Get network graph data for plagiarism visualization
    """
    job = storage.get_job(job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if job['status'] != 'completed':
        raise HTTPException(status_code=400, detail="Job not completed")
    
    results_df = job['results_df']
    filtered_df = results_df[results_df['similarity_score'] >= threshold]
    
    # Build graph
    graph = build_plagiarism_graph(filtered_df, threshold=threshold)
    
    # Get metrics
    metrics = calculate_node_metrics(graph)
    
    # Get clusters
    clusters = detect_clusters(graph)
    
    # Prepare nodes
    nodes = [
        GraphNode(
            id=node,
            connections=metrics[node]['degree'],
            avg_similarity=metrics[node]['avg_similarity']
        )
        for node in graph.nodes()
    ]
    
    # Prepare edges
    edges = [
        GraphEdge(
            source=edge[0],
            target=edge[1],
            weight=edge[2]['weight']
        )
        for edge in graph.edges(data=True)
    ]
    
    # Prepare clusters
    cluster_list = [
        GraphCluster(
            cluster_id=idx,
            size=len(cluster),
            members=list(cluster)
        )
        for idx, cluster in enumerate(clusters, 1)
        if len(cluster) >= 2
    ]
    
    return NetworkGraphResponse(
        job_id=job_id,
        nodes=nodes,
        edges=edges,
        clusters=cluster_list
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
