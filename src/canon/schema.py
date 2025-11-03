from pydantic import BaseModel, Field
from typing import List, Optional, Literal, Dict, Any
import uuid

class Project(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    units: Literal["mm", "m", "inches"]

class Node(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    x: float
    y: float
    z: float

class MemberAttributes(BaseModel):
    length: Optional[float] = None
    centroid: Optional[List[float]] = None
    orientation: Optional[float] = None

class Member(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    type: Literal["column", "beam", "slab", "wall", "foundation", "grid", "opening", "unknown"]
    geometry: Dict[str, Any]  # Using dict for flexibility, could be a more specific model
    attributes: MemberAttributes = Field(default_factory=MemberAttributes)
    source_refs: List[str] = []

class Connection(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    node_id: str
    member_ids: List[str]

class CanonicalModel(BaseModel):
    project: Project
    nodes: List[Node] = []
    members: List[Member] = []
    connections: List[Connection] = []
