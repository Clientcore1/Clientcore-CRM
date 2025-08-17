#!/usr/bin/env python3
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from passlib.context import CryptContext
import uuid
from datetime import datetime
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv('/app/backend/.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

async def setup_demo_user():
    """Set up the demo user in the database"""
    
    print("🔍 Checking database for demo user...")
    
    # Check if demo user exists
    existing_user = await db.users.find_one({"email": "director@clientcore.com"})
    
    if existing_user:
        print("✅ Demo user already exists")
        print(f"   Name: {existing_user.get('name', 'Unknown')}")
        print(f"   Role: {existing_user.get('role', 'Unknown')}")
        print(f"   Created: {existing_user.get('created_at', 'Unknown')}")
        
        # Test password verification
        stored_hash = existing_user.get('password_hash', '')
        if pwd_context.verify('admin123', stored_hash):
            print("✅ Password verification successful")
        else:
            print("❌ Password verification failed - updating password")
            new_hash = pwd_context.hash('admin123')
            await db.users.update_one(
                {"email": "director@clientcore.com"},
                {"$set": {"password_hash": new_hash}}
            )
            print("✅ Password updated")
        
    else:
        print("❌ Demo user not found - creating new user")
        
        # Create demo user
        demo_user = {
            "id": str(uuid.uuid4()),
            "name": "System Director",
            "email": "director@clientcore.com",
            "phone": "+1-555-0000",
            "password_hash": pwd_context.hash("admin123"),
            "role": "director",
            "is_active": True,
            "created_at": datetime.utcnow(),
            "created_by": None,
            "current_location": None,
            "last_seen": None
        }
        
        await db.users.insert_one(demo_user)
        print("✅ Demo user created successfully")
        print(f"   Email: director@clientcore.com")
        print(f"   Password: admin123")
        print(f"   Role: director")
    
    # Test with a few more demo users
    demo_users = [
        {
            "name": "John Field Agent",
            "email": "john@clientcore.com", 
            "role": "field_agent"
        },
        {
            "name": "Sarah Planner",
            "email": "sarah@clientcore.com",
            "role": "planner"
        }
    ]
    
    for user_info in demo_users:
        existing = await db.users.find_one({"email": user_info["email"]})
        if not existing:
            user_data = {
                "id": str(uuid.uuid4()),
                "name": user_info["name"],
                "email": user_info["email"],
                "phone": "+1-555-0001",
                "password_hash": pwd_context.hash("password123"),
                "role": user_info["role"],
                "is_active": True,
                "created_at": datetime.utcnow(),
                "created_by": None,
                "current_location": None,
                "last_seen": None
            }
            await db.users.insert_one(user_data)
            print(f"✅ Created demo {user_info['role']}: {user_info['email']}")
    
    # Show all users
    print("\n📋 All users in database:")
    users = await db.users.find({}).to_list(100)
    for user in users:
        print(f"   • {user['name']} ({user['email']}) - {user['role']}")
    
    client.close()
    print("\n🎉 Database setup complete!")

if __name__ == "__main__":
    asyncio.run(setup_demo_user())