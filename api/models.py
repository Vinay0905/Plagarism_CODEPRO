"""
Pydantic models for API request/response schemas
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum


class RiskLevel(str, Enum):
    """Risk level classification"""
    HIGH = "HIGH"
    MODERATE = "MODERATE"
    LOW = "LOW"


class DetectionParameters(BaseModel):
    """Parameters for plagiarism detection"""
    k: int = Field(default=5, ge=3, le=15, description="K-gram size")
    w: int = Field(default=10, ge=5, le=30, description="Window size")
    threshold: float = Field(default=0.7, ge=0.0, le=1.0, description="Similarity threshold")
    project_name: Optional[str] = Field(default=None, description="Project/assignment name")


class DetectionRequest(BaseModel):
    """Request to run plagiarism detection"""
    csv_content: str = Field(..., description="Base64 encoded CSV content or raw CSV text")
    parameters: DetectionParameters = Field(default_factory=DetectionParameters)


class PlagiarismPair(BaseModel):
    """A single plagiarism pair result"""
    student1: str
    student2: str
    raw_similarity: float
    similarity_score: float
    risk_level: RiskLevel


class DetectionResponse(BaseModel):
    """Response from plagiarism detection"""
    job_id: str
    status: str
    streamlit_url: str
    results: Dict[str, Any]


class JobStatus(BaseModel):
    """Job status response"""
    job_id: str
    status: str
    streamlit_url: Optional[str] = None
    results: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    version: str
    endpoints: List[str]


class GraphNode(BaseModel):
    """Network graph node"""
    id: str
    connections: int
    avg_similarity: float


class GraphEdge(BaseModel):
    """Network graph edge"""
    source: str
    target: str
    weight: float


class GraphCluster(BaseModel):
    """Detected plagiarism cluster"""
    cluster_id: int
    size: int
    members: List[str]


class NetworkGraphResponse(BaseModel):
    """Network graph data response"""
    job_id: str
    nodes: List[GraphNode]
    edges: List[GraphEdge]
    clusters: List[GraphCluster]
