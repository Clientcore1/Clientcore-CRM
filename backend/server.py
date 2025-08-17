from fastapi import FastAPI, APIRouter, HTTPException, UploadFile, File, Form, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timedelta
from enum import Enum
import base64
import json
import jwt
from passlib.context import CryptContext
import hashlib

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Configuration
JWT_SECRET = os.environ.get('JWT_SECRET', 'your-super-secret-key-change-in-production')
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

# Create the main app
app = FastAPI(title="Client Core CRM")
api_router = APIRouter(prefix="/api")

# Enums
class UserRole(str, Enum):
    director = "director"
    manager = "manager" 
    planner = "planner"
    admin_staff = "admin_staff"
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

class LeadStatus(str, Enum):
    new = "new"
    contacted = "contacted"
    qualified = "qualified"
    quoted = "quoted"
    won = "won"
    lost = "lost"

# Authentication Models
class UserLogin(BaseModel):
    email: str
    password: str
    role: UserRole

class UserCreate(BaseModel):
    name: str
    email: str
    phone: str
    password: str
    role: UserRole

class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    email: str
    phone: str
    password_hash: str
    role: UserRole
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
    created_by: Optional[str] = None
    current_location: Optional[Dict[str, float]] = None
    last_seen: Optional[datetime] = None

class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    phone: str
    role: UserRole
    is_active: bool
    created_at: datetime
    current_location: Optional[Dict[str, float]] = None
    last_seen: Optional[datetime] = None

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

# Lead Models
class Lead(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    client_email: Optional[str] = None
    client_phone: Optional[str] = None
    company: Optional[str] = None
    source: str  # website, referral, cold_call, etc.
    estimated_value: Optional[float] = None
    description: str
    status: LeadStatus = LeadStatus.new
    follow_up_date: Optional[datetime] = None
    assigned_to: Optional[str] = None
    assigned_to_name: Optional[str] = None
    created_by: str
    created_by_name: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    notes: Optional[List[str]] = None

class LeadCreate(BaseModel):
    client_name: str
    client_email: Optional[str] = None
    client_phone: Optional[str] = None
    company: Optional[str] = None
    source: str
    estimated_value: Optional[float] = None
    description: str
    follow_up_date: Optional[datetime] = None

# Job Models (Updated)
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
    estimated_duration: Optional[int] = None
    estimated_value: Optional[float] = None
    scheduled_date: Optional[datetime] = None
    created_by: str
    created_by_name: str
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
    estimated_value: Optional[float] = None
    scheduled_date: Optional[datetime] = None

class JobUpdate(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    job_id: str
    agent_id: str
    agent_name: str
    update_type: str
    message: Optional[str] = None
    location: Optional[Dict[str, float]] = None
    images: Optional[List[str]] = None
    metadata: Optional[Dict[str, Any]] = None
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

# Authentication Functions
def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(hours=JWT_EXPIRATION_HOURS)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> User:
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user = await db.users.find_one({"id": user_id})
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    
    return User(**user)

def check_permission(required_roles: List[UserRole]):
    async def permission_check(current_user: User = Depends(get_current_user)):
        if current_user.role not in required_roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return current_user
    return permission_check

# API Routes

# Health check
@api_router.get("/")
async def root():
    return {"message": "Client Core CRM API is running", "version": "1.0.0"}

# Authentication Routes
@api_router.post("/register", response_model=TokenResponse)
async def register(user_data: UserCreate, current_user: User = Depends(check_permission([UserRole.director, UserRole.manager]))):
    # Check if user already exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create new user
    hashed_password = hash_password(user_data.password)
    user_dict = user_data.dict()
    user_dict["password_hash"] = hashed_password
    user_dict["created_by"] = current_user.id
    del user_dict["password"]
    
    user = User(**user_dict)
    await db.users.insert_one(user.dict())
    
    # Create token
    access_token = create_access_token(data={"sub": user.id})
    user_response = UserResponse(**user.dict())
    
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user=user_response
    )

@api_router.post("/login", response_model=TokenResponse)
async def login(login_data: UserLogin):
    user = await db.users.find_one({"email": login_data.email, "role": login_data.role})
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    if not verify_password(login_data.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    if not user["is_active"]:
        raise HTTPException(status_code=401, detail="Account is deactivated")
    
    # Update last seen
    await db.users.update_one(
        {"id": user["id"]},
        {"$set": {"last_seen": datetime.utcnow()}}
    )
    
    access_token = create_access_token(data={"sub": user["id"]})
    user_response = UserResponse(**user)
    
    return TokenResponse(
        access_token=access_token,
        token_type="bearer", 
        user=user_response
    )

@api_router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    return UserResponse(**current_user.dict())

# User Management Routes
@api_router.get("/users", response_model=List[UserResponse])
async def get_users(
    role: Optional[UserRole] = None,
    current_user: User = Depends(get_current_user)
):
    filter_query = {}
    if role:
        filter_query["role"] = role
    
    users = await db.users.find(filter_query).to_list(1000)
    return [UserResponse(**user) for user in users]

@api_router.delete("/users/{user_id}")
async def delete_user(
    user_id: str,
    current_user: User = Depends(check_permission([UserRole.director, UserRole.manager]))
):
    result = await db.users.delete_one({"id": user_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": "User deleted successfully"}

# Lead Management Routes
@api_router.post("/leads", response_model=Lead)
async def create_lead(
    lead_data: LeadCreate,
    current_user: User = Depends(get_current_user)
):
    lead_dict = lead_data.dict()
    lead_dict["created_by"] = current_user.id
    lead_dict["created_by_name"] = current_user.name
    
    lead = Lead(**lead_dict)
    await db.leads.insert_one(lead.dict())
    return lead

@api_router.get("/leads", response_model=List[Lead])
async def get_leads(
    status: Optional[LeadStatus] = None,
    assigned_to: Optional[str] = None,
    current_user: User = Depends(get_current_user)
):
    filter_query = {}
    if status:
        filter_query["status"] = status
    if assigned_to:
        filter_query["assigned_to"] = assigned_to
    
    leads = await db.leads.find(filter_query).to_list(1000)
    return [Lead(**lead) for lead in leads]

@api_router.put("/leads/{lead_id}/assign")
async def assign_lead(
    lead_id: str,
    assigned_to: str,
    current_user: User = Depends(check_permission([UserRole.director, UserRole.manager, UserRole.planner]))
):
    # Get assignee details
    assignee = await db.users.find_one({"id": assigned_to})
    if not assignee:
        raise HTTPException(status_code=404, detail="Assignee not found")
    
    result = await db.leads.update_one(
        {"id": lead_id},
        {
            "$set": {
                "assigned_to": assigned_to,
                "assigned_to_name": assignee["name"]
            }
        }
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Lead not found")
    
    return {"message": "Lead assigned successfully"}

@api_router.put("/leads/{lead_id}/status")
async def update_lead_status(
    lead_id: str,
    status: LeadStatus,
    current_user: User = Depends(get_current_user)
):
    result = await db.leads.update_one(
        {"id": lead_id},
        {"$set": {"status": status}}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Lead not found")
    
    return {"message": "Lead status updated successfully"}

# Job Management Routes (Updated)
@api_router.post("/jobs", response_model=Job)
async def create_job(
    job_data: JobCreate,
    current_user: User = Depends(check_permission([UserRole.director, UserRole.manager, UserRole.planner]))
):
    job_dict = job_data.dict()
    job_dict["created_by"] = current_user.id
    job_dict["created_by_name"] = current_user.name
    
    job = Job(**job_dict)
    await db.jobs.insert_one(job.dict())
    return job

@api_router.get("/jobs", response_model=List[Job])
async def get_jobs(
    status: Optional[JobStatus] = None,
    assigned_agent_id: Optional[str] = None,
    priority: Optional[JobPriority] = None,
    current_user: User = Depends(get_current_user)
):
    filter_query = {}
    
    # Field agents can only see their own jobs
    if current_user.role == UserRole.field_agent:
        filter_query["assigned_agent_id"] = current_user.id
    else:
        if status:
            filter_query["status"] = status
        if assigned_agent_id:
            filter_query["assigned_agent_id"] = assigned_agent_id
        if priority:
            filter_query["priority"] = priority
    
    jobs = await db.jobs.find(filter_query).to_list(1000)
    return [Job(**job) for job in jobs]

@api_router.put("/jobs/{job_id}/assign")
async def assign_job(
    job_id: str,
    agent_id: str,
    current_user: User = Depends(check_permission([UserRole.director, UserRole.manager, UserRole.planner]))
):
    agent = await db.users.find_one({"id": agent_id, "role": "field_agent"})
    if not agent:
        raise HTTPException(status_code=404, detail="Field agent not found")
    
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
async def update_job_status(
    job_id: str,
    status: JobStatus,
    current_user: User = Depends(get_current_user)
):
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
async def create_job_update(
    update_data: JobUpdateCreate,
    current_user: User = Depends(get_current_user)
):
    # Verify the user can update this job
    if current_user.role == UserRole.field_agent:
        job = await db.jobs.find_one({"id": update_data.job_id, "assigned_agent_id": current_user.id})
        if not job:
            raise HTTPException(status_code=403, detail="Not authorized to update this job")
    
    update_dict = update_data.dict()
    job_update = JobUpdate(**update_dict)
    await db.job_updates.insert_one(job_update.dict())
    
    # Auto-update job status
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
async def get_job_updates(job_id: str, current_user: User = Depends(get_current_user)):
    updates = await db.job_updates.find({"job_id": job_id}).to_list(1000)
    return [JobUpdate(**update) for update in updates]

# Location Tracking
@api_router.post("/location-update")
async def update_location(
    location_data: LocationUpdate,
    current_user: User = Depends(get_current_user)
):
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

# Dashboard Routes
@api_router.get("/dashboard")
async def get_dashboard_data(current_user: User = Depends(get_current_user)):
    # Role-specific dashboard data
    if current_user.role == UserRole.field_agent:
        # Field agent dashboard
        my_jobs = await db.jobs.find({"assigned_agent_id": current_user.id}).to_list(100)
        return {
            "user_role": current_user.role,
            "my_jobs": [Job(**job) for job in my_jobs],
            "active_jobs": len([j for j in my_jobs if j["status"] == "in_progress"]),
            "completed_today": len([j for j in my_jobs if j["status"] == "completed" and 
                                   j.get("completed_at", {}).date() == datetime.utcnow().date()])
        }
    
    else:
        # Management dashboard
        job_stats = {}
        for status in JobStatus:
            count = await db.jobs.count_documents({"status": status.value})
            job_stats[status.value] = count
        
        lead_stats = {}
        for status in LeadStatus:
            count = await db.leads.count_documents({"status": status.value})
            lead_stats[status.value] = count
        
        active_agents = await db.users.find({
            "role": "field_agent",
            "is_active": True
        }).to_list(100)
        
        today_jobs = await db.jobs.find({
            "created_at": {"$gte": datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)}
        }).to_list(100)
        
        return {
            "user_role": current_user.role,
            "job_stats": job_stats,
            "lead_stats": lead_stats,
            "active_agents": [UserResponse(**agent) for agent in active_agents],
            "today_jobs": [Job(**job) for job in today_jobs],
            "total_jobs": sum(job_stats.values()),
            "total_leads": sum(lead_stats.values()),
            "active_agents_count": len(active_agents)
        }

# Create initial admin user
@api_router.post("/setup")
async def create_initial_admin():
    # Check if any users exist
    user_count = await db.users.count_documents({})
    if user_count > 0:
        raise HTTPException(status_code=400, detail="System already set up")
    
    # Create initial director account
    admin_user = User(
        name="System Director",
        email="director@clientcore.com",
        phone="+1-555-0000",
        password_hash=hash_password("admin123"),
        role=UserRole.director
    )
    
    await db.users.insert_one(admin_user.dict())
    
    return {
        "message": "Initial director account created",
        "email": "director@clientcore.com",
        "password": "admin123",
        "note": "Please change the password after first login"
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