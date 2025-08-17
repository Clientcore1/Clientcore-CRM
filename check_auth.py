#!/usr/bin/env python3
import asyncio
import aiohttp
import json
import hashlib
from passlib.context import CryptContext

API_BASE = "https://field-sync-1.preview.emergentagent.com/api"

# Password hashing (same as backend)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

async def check_and_create_demo_user():
    """Check existing users and create demo user if needed"""
    
    async with aiohttp.ClientSession() as session:
        print("🔍 Checking Client Core CRM authentication...")
        
        # Try to login with demo credentials first
        login_data = {
            "email": "director@clientcore.com",
            "password": "admin123",
            "role": "director"
        }
        
        try:
            async with session.post(f"{API_BASE}/login", json=login_data) as resp:
                if resp.status == 200:
                    result = await resp.json()
                    print("✅ Demo user login successful!")
                    print(f"Token: {result.get('access_token', '')[:50]}...")
                    print(f"User: {result.get('user', {}).get('name', 'Unknown')}")
                    return
                else:
                    error_detail = await resp.text()
                    print(f"❌ Login failed: {error_detail}")
        except Exception as e:
            print(f"❌ Login error: {e}")
        
        # Check if we can access the API at all
        try:
            async with session.get(f"{API_BASE}/") as resp:
                if resp.status == 200:
                    result = await resp.json()
                    print(f"✅ API is accessible: {result.get('message', '')}")
                else:
                    print(f"❌ API not accessible: {resp.status}")
        except Exception as e:
            print(f"❌ API connection error: {e}")
        
        # Try to set up system (this should fail if already set up)
        try:
            async with session.post(f"{API_BASE}/setup") as resp:
                if resp.status == 200:
                    result = await resp.json()
                    print("✅ System setup successful!")
                    print(f"Demo credentials: {result}")
                    
                    # Try logging in again after setup
                    async with session.post(f"{API_BASE}/login", json=login_data) as login_resp:
                        if login_resp.status == 200:
                            login_result = await login_resp.json()
                            print("✅ Login after setup successful!")
                            print(f"User: {login_result.get('user', {}).get('name', 'Unknown')}")
                        else:
                            print(f"❌ Login after setup failed: {await login_resp.text()}")
                            
                elif resp.status == 400:
                    error_detail = await resp.text()
                    print(f"ℹ️ System already set up: {error_detail}")
                else:
                    print(f"❌ Setup failed: {resp.status} - {await resp.text()}")
        except Exception as e:
            print(f"❌ Setup error: {e}")

if __name__ == "__main__":
    asyncio.run(check_and_create_demo_user())