from pydantic import BaseModel
from typing import List, Literal, Optional, Dict, Any

Category = Literal[
    "NO_FAILURE",
    "MAVEN_DEPENDENCY",
    "MAVEN_COMPILATION",
    "TEST_FAILURE",
    "BUILD_TOOLING",
    "DOCKER_BUILD",
    "K8S_IMAGE_PULL",
    "K8S_CRASH_LOOP",
    "K8S_PROBE_FAIL",
    "K8S_CONFIG_OR_SECRET",
    "K8S_RBAC",
    "NETWORK_TIMEOUT",
    "RESOURCE_OOM",
    "UNKNOWN"
]

class EvidenceItem(BaseModel):
    source: Literal["meta", "maven", "docker", "deploy"]
    line: str

class ActionItem(BaseModel):
    step: int
    action: str
    reason: str

class MissingInfoItem(BaseModel):
    need: str
    why: str
    example_command: str

class AnalysisResponse(BaseModel):
    primary_category: Category
    confidence: float
    primary_summary: str
    secondary_issues: List[str]
    evidence: List[EvidenceItem]
    recommended_actions: List[ActionItem]
    missing_info: List[MissingInfoItem]
    insights: Optional[Dict[str, Any]] = None
