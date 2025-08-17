from fastapi import FastAPI, APIRouter, HTTPException, UploadFile, File, Form
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime
from enum import Enum
import base64
import json

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI(title="Client Core CRM")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Enums
class UserRole(str, Enum):
    admin = "admin"
    manager = "manager"
    office_staff = "office_staff"
    field_agent = "field_agent"

class JobStatus(str, Enum):
    pending = "pending"
    assigned = "assigned"
    in_progress = "in_progress"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"

class JobPriority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    urgent = "urgent"

# Data Models
class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    email: str
    phone: str
    role: UserRole
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
    current_location: Optional[Dict[str, float]] = None  # {lat, lng}
    last_seen: Optional[datetime] = None

class UserCreate(BaseModel):
    name: str
    email: str
    phone: str
    role: UserRole

class JobLocation(BaseModel):
    address: str
    latitude: float
    longitude: float
    
class Job(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    client_email: Optional[str] = None
    client_phone: Optional[str] = None
    title: str
    description: str
    location: JobLocation
    assigned_agent_id: Optional[str] = None
    assigned_agent_name: Optional[str] = None
    status: JobStatus = JobStatus.pending
    priority: JobPriority = JobPriority.medium
    estimated_duration: Optional[int] = None  # minutes
    scheduled_date: Optional[datetime] = None
    created_by: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

class JobCreate(BaseModel):
    client_name: str
    client_email: Optional[str] = None
    client_phone: Optional[str] = None
    title: str
    description: str
    location: JobLocation
    priority: JobPriority = JobPriority.medium
    estimated_duration: Optional[int] = None
    scheduled_date: Optional[datetime] = None

class JobUpdate(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    job_id: str
    agent_id: str
    agent_name: str
    update_type: str  # check_in, check_out, progress, image, report, safety_check
    message: Optional[str] = None
    location: Optional[Dict[str, float]] = None  # {lat, lng}
    images: Optional[List[str]] = None  # base64 encoded images
    metadata: Optional[Dict[str, Any]] = None  # for safety checklist, failure reasons etc.
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class JobUpdateCreate(BaseModel):
    job_id: str
    agent_id: str
    agent_name: str
    update_type: str
    message: Optional[str] = None
    location: Optional[Dict[str, float]] = None
    images: Optional[List[str]] = None
    metadata: Optional[Dict[str, Any]] = None

class LocationUpdate(BaseModel):
    user_id: str
    latitude: float
    longitude: float
    timestamp: datetime = Field(default_factory=datetime.utcnow)

# API Routes

# Health check
@api_router.get("/")
async def root():
    return {"message": "Client Core CRM API is running"}

# User Management
@api_router.post("/users", response_model=User)
async def create_user(user_data: UserCreate):
    user_dict = user_data.dict()
    user = User(**user_dict)
    await db.users.insert_one(user.dict())
    return user

@api_router.get("/users", response_model=List[User])
async def get_users(role: Optional[UserRole] = None):
    filter_query = {}
    if role:
        filter_query["role"] = role
    users = await db.users.find(filter_query).to_list(1000)
    return [User(**user) for user in users]

@api_router.get("/users/{user_id}", response_model=User)
async def get_user(user_id: str):
    user = await db.users.find_one({"id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return User(**user)

# Job Management
@api_router.post("/jobs", response_model=Job)
async def create_job(job_data: JobCreate, created_by: str = "system"):
    job_dict = job_data.dict()
    job_dict["created_by"] = created_by
    job = Job(**job_dict)
    await db.jobs.insert_one(job.dict())
    return job

@api_router.get("/jobs", response_model=List[Job])
async def get_jobs(
    status: Optional[JobStatus] = None,
    assigned_agent_id: Optional[str] = None,
    priority: Optional[JobPriority] = None
):
    filter_query = {}
    if status:
        filter_query["status"] = status
    if assigned_agent_id:
        filter_query["assigned_agent_id"] = assigned_agent_id
    if priority:
        filter_query["priority"] = priority
    
    jobs = await db.jobs.find(filter_query).to_list(1000)
    return [Job(**job) for job in jobs]

@api_router.get("/jobs/{job_id}", response_model=Job)
async def get_job(job_id: str):
    job = await db.jobs.find_one({"id": job_id})
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return Job(**job)

@api_router.put("/jobs/{job_id}/assign")
async def assign_job(job_id: str, agent_id: str):
    # Get agent details
    agent = await db.users.find_one({"id": agent_id, "role": "field_agent"})
    if not agent:
        raise HTTPException(status_code=404, detail="Field agent not found")
    
    # Update job
    update_data = {
        "assigned_agent_id": agent_id,
        "assigned_agent_name": agent["name"],
        "status": JobStatus.assigned
    }
    
    result = await db.jobs.update_one(
        {"id": job_id}, 
        {"$set": update_data}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return {"message": "Job assigned successfully"}

@api_router.put("/jobs/{job_id}/status")
async def update_job_status(job_id: str, status: JobStatus):
    update_data = {"status": status}
    
    if status == JobStatus.in_progress:
        update_data["started_at"] = datetime.utcnow()
    elif status in [JobStatus.completed, JobStatus.failed, JobStatus.cancelled]:
        update_data["completed_at"] = datetime.utcnow()
    
    result = await db.jobs.update_one(
        {"id": job_id},
        {"$set": update_data}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return {"message": "Job status updated successfully"}

# Job Updates and Reports
@api_router.post("/job-updates", response_model=JobUpdate)
async def create_job_update(update_data: JobUpdateCreate):
    update_dict = update_data.dict()
    job_update = JobUpdate(**update_dict)
    await db.job_updates.insert_one(job_update.dict())
    
    # Update job status if it's a check-in
    if update_data.update_type == "check_in":
        await db.jobs.update_one(
            {"id": update_data.job_id},
            {"$set": {"status": JobStatus.in_progress, "started_at": datetime.utcnow()}}
        )
    elif update_data.update_type == "check_out" and update_data.metadata and update_data.metadata.get("completed"):
        await db.jobs.update_one(
            {"id": update_data.job_id},
            {"$set": {"status": JobStatus.completed, "completed_at": datetime.utcnow()}}
        )
    
    return job_update

@api_router.get("/job-updates/{job_id}", response_model=List[JobUpdate])
async def get_job_updates(job_id: str):
    updates = await db.job_updates.find({"job_id": job_id}).to_list(1000)
    return [JobUpdate(**update) for update in updates]

# Location Tracking
@api_router.post("/location-update")
async def update_location(location_data: LocationUpdate):
    # Update user's current location
    await db.users.update_one(
        {"id": location_data.user_id},
        {
            "$set": {
                "current_location": {
                    "lat": location_data.latitude,
                    "lng": location_data.longitude
                },
                "last_seen": datetime.utcnow()
            }
        }
    )
    
    # Store location history
    await db.location_history.insert_one(location_data.dict())
    
    return {"message": "Location updated successfully"}

# Dashboard Data
@api_router.get("/dashboard")
async def get_dashboard_data():
    # Get job counts by status
    job_stats = {}
    for status in JobStatus:
        count = await db.jobs.count_documents({"status": status.value})
        job_stats[status.value] = count
    
    # Get active field agents with their current locations
    active_agents = await db.users.find({
        "role": "field_agent",
        "is_active": True,
        "last_seen": {"$gte": datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)}
    }).to_list(100)
    
    # Get today's jobs
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today_jobs = await db.jobs.find({
        "created_at": {"$gte": today_start}
    }).to_list(100)
    
    return {
        "job_stats": job_stats,
        "active_agents": [User(**agent) for agent in active_agents],
        "today_jobs": [Job(**job) for job in today_jobs],
        "total_jobs": sum(job_stats.values()),
        "active_agents_count": len(active_agents)
    }

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()