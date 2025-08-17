#!/usr/bin/env python3

import asyncio
import aiohttp
import json
from datetime import datetime, timedelta

API_BASE = "https://field-sync-1.preview.emergentagent.com/api"

async def create_sample_data():
    """Create sample users and jobs for testing the CRM system"""
    
    async with aiohttp.ClientSession() as session:
        print("Creating sample data for Client Core CRM...")
        
        # Create field agents
        agents = [
            {
                "name": "John Smith",
                "email": "john.smith@clientcore.com",
                "phone": "+1-555-0101",
                "role": "field_agent"
            },
            {
                "name": "Sarah Johnson",
                "email": "sarah.johnson@clientcore.com", 
                "phone": "+1-555-0102",
                "role": "field_agent"
            },
            {
                "name": "Mike Davis",
                "email": "mike.davis@clientcore.com",
                "phone": "+1-555-0103", 
                "role": "field_agent"
            }
        ]
        
        # Create office staff
        staff = [
            {
                "name": "Emma Wilson",
                "email": "emma.wilson@clientcore.com",
                "phone": "+1-555-0201",
                "role": "manager"
            },
            {
                "name": "David Brown",
                "email": "david.brown@clientcore.com",
                "phone": "+1-555-0202", 
                "role": "office_staff"
            }
        ]
        
        # Create users
        created_agents = []
        created_staff = []
        
        print("Creating field agents...")
        for agent in agents:
            try:
                async with session.post(f"{API_BASE}/users", json=agent) as resp:
                    if resp.status == 200:
                        user = await resp.json()
                        created_agents.append(user)
                        print(f"✓ Created agent: {user['name']}")
                    else:
                        print(f"✗ Failed to create agent: {agent['name']}")
            except Exception as e:
                print(f"✗ Error creating agent {agent['name']}: {e}")
        
        print("Creating office staff...")
        for person in staff:
            try:
                async with session.post(f"{API_BASE}/users", json=person) as resp:
                    if resp.status == 200:
                        user = await resp.json()
                        created_staff.append(user)
                        print(f"✓ Created staff: {user['name']}")
                    else:
                        print(f"✗ Failed to create staff: {person['name']}")
            except Exception as e:
                print(f"✗ Error creating staff {person['name']}: {e}")
        
        # Create sample jobs
        jobs = [
            {
                "client_name": "ABC Manufacturing",
                "client_email": "contact@abcmfg.com",
                "client_phone": "+1-555-1001",
                "title": "HVAC System Maintenance",
                "description": "Routine maintenance and inspection of HVAC system including filter replacement and system diagnostics",
                "location": {
                    "address": "123 Industrial Blvd, Manufacturing District",
                    "latitude": 40.7128,
                    "longitude": -74.0060
                },
                "priority": "high",
                "estimated_duration": 120
            },
            {
                "client_name": "TechStart Solutions", 
                "client_email": "admin@techstart.com",
                "client_phone": "+1-555-1002",
                "title": "Office Network Setup",
                "description": "Install and configure network infrastructure for new office space including routers, switches, and WiFi access points",
                "location": {
                    "address": "456 Tech Park Ave, Innovation District", 
                    "latitude": 40.7589,
                    "longitude": -73.9851
                },
                "priority": "medium",
                "estimated_duration": 180
            },
            {
                "client_name": "Green Energy Corp",
                "client_email": "service@greenenergy.com", 
                "client_phone": "+1-555-1003",
                "title": "Solar Panel Inspection",
                "description": "Quarterly inspection of solar panel installation, cleaning and performance testing",
                "location": {
                    "address": "789 Solar Way, Green District",
                    "latitude": 40.7505,
                    "longitude": -73.9934
                },
                "priority": "medium", 
                "estimated_duration": 90
            },
            {
                "client_name": "City Municipal Building",
                "client_email": "maintenance@city.gov",
                "client_phone": "+1-555-1004",
                "title": "Emergency Electrical Repair",
                "description": "URGENT: Power outage in main building, need immediate electrical system diagnosis and repair",
                "location": {
                    "address": "100 City Hall Plaza, Downtown",
                    "latitude": 40.7282,
                    "longitude": -74.0776
                },
                "priority": "urgent",
                "estimated_duration": 240
            },
            {
                "client_name": "Retail Plaza Inc",
                "client_email": "facilities@retailplaza.com",
                "client_phone": "+1-555-1005", 
                "title": "Security System Installation",
                "description": "Install comprehensive security camera system and access control for shopping center",
                "location": {
                    "address": "555 Shopping Center Dr, Retail District",
                    "latitude": 40.7614,
                    "longitude": -73.9776
                },
                "priority": "low",
                "estimated_duration": 300
            }
        ]
        
        print("Creating sample jobs...")
        created_jobs = []
        for job in jobs:
            try:
                async with session.post(f"{API_BASE}/jobs", json=job) as resp:
                    if resp.status == 200:
                        created_job = await resp.json()
                        created_jobs.append(created_job)
                        print(f"✓ Created job: {created_job['title']}")
                    else:
                        print(f"✗ Failed to create job: {job['title']}")
            except Exception as e:
                print(f"✗ Error creating job {job['title']}: {e}")
        
        # Assign some jobs to agents
        if created_agents and created_jobs:
            print("Assigning jobs to agents...")
            
            assignments = [
                (created_jobs[0]['id'], created_agents[0]['id']),  # HVAC to John
                (created_jobs[1]['id'], created_agents[1]['id']),  # Network to Sarah
                (created_jobs[3]['id'], created_agents[2]['id']),  # Emergency to Mike
            ]
            
            for job_id, agent_id in assignments:
                try:
                    url = f"{API_BASE}/jobs/{job_id}/assign?agent_id={agent_id}"
                    async with session.put(url) as resp:
                        if resp.status == 200:
                            print(f"✓ Assigned job {job_id[:8]}... to agent {agent_id[:8]}...")
                        else:
                            print(f"✗ Failed to assign job {job_id[:8]}...")
                except Exception as e:
                    print(f"✗ Error assigning job: {e}")
        
        # Update some agent locations
        if created_agents:
            print("Updating agent locations...")
            locations = [
                (created_agents[0]['id'], 40.7128, -74.0060),  # John at first job
                (created_agents[1]['id'], 40.7589, -73.9851),  # Sarah at second job  
                (created_agents[2]['id'], 40.7282, -74.0776),  # Mike at emergency job
            ]
            
            for agent_id, lat, lng in locations:
                try:
                    location_data = {
                        "user_id": agent_id,
                        "latitude": lat,
                        "longitude": lng
                    }
                    async with session.post(f"{API_BASE}/location-update", json=location_data) as resp:
                        if resp.status == 200:
                            print(f"✓ Updated location for agent {agent_id[:8]}...")
                        else:
                            print(f"✗ Failed to update location for agent {agent_id[:8]}...")
                except Exception as e:
                    print(f"✗ Error updating location: {e}")
        
        print("\n🎉 Sample data creation completed!")
        print(f"Created {len(created_agents)} field agents")
        print(f"Created {len(created_staff)} office staff")
        print(f"Created {len(created_jobs)} jobs")
        print("\nYou can now view the dashboard at: https://field-sync-1.preview.emergentagent.com")
        print("Switch to 'Field Agent' view to see the mobile interface!")

if __name__ == "__main__":
    asyncio.run(create_sample_data())