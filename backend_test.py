import requests
import sys
import json
from datetime import datetime
from typing import Dict, Any

class CRMAPITester:
    def __init__(self, base_url="https://field-sync-1.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.created_resources = {
            'users': [],
            'jobs': [],
            'job_updates': []
        }

    def run_test(self, name: str, method: str, endpoint: str, expected_status: int, 
                 data: Dict[Any, Any] = None, params: Dict[str, str] = None) -> tuple:
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers, params=params)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    if isinstance(response_data, dict) and 'id' in response_data:
                        print(f"   Created resource ID: {response_data['id']}")
                    return True, response_data
                except:
                    return True, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_detail = response.json()
                    print(f"   Error: {error_detail}")
                except:
                    print(f"   Response: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_health_check(self):
        """Test API health check"""
        success, response = self.run_test(
            "API Health Check",
            "GET",
            "",
            200
        )
        return success

    def test_create_users(self):
        """Create test users including field agents"""
        users_data = [
            {
                "name": "John Smith",
                "email": "john.smith@example.com",
                "phone": "+1234567890",
                "role": "field_agent"
            },
            {
                "name": "Sarah Johnson", 
                "email": "sarah.johnson@example.com",
                "phone": "+1234567891",
                "role": "field_agent"
            },
            {
                "name": "Mike Davis",
                "email": "mike.davis@example.com", 
                "phone": "+1234567892",
                "role": "field_agent"
            },
            {
                "name": "Emma Wilson",
                "email": "emma.wilson@example.com",
                "phone": "+1234567893", 
                "role": "office_staff"
            }
        ]

        all_success = True
        for user_data in users_data:
            success, response = self.run_test(
                f"Create User - {user_data['name']}",
                "POST",
                "users",
                200,
                data=user_data
            )
            if success and 'id' in response:
                self.created_resources['users'].append(response)
            all_success = all_success and success

        return all_success

    def test_get_users(self):
        """Test getting users with and without role filter"""
        # Get all users
        success1, response1 = self.run_test(
            "Get All Users",
            "GET", 
            "users",
            200
        )

        # Get field agents only
        success2, response2 = self.run_test(
            "Get Field Agents",
            "GET",
            "users",
            200,
            params={"role": "field_agent"}
        )

        if success2 and isinstance(response2, list):
            print(f"   Found {len(response2)} field agents")

        return success1 and success2

    def test_create_jobs(self):
        """Create test jobs"""
        jobs_data = [
            {
                "client_name": "ABC Corp",
                "client_email": "contact@abccorp.com",
                "client_phone": "+1555000001",
                "title": "Network Installation",
                "description": "Install and configure network equipment at client site",
                "location": {
                    "address": "123 Business Ave, New York, NY 10001",
                    "latitude": 40.7128,
                    "longitude": -74.0060
                },
                "priority": "high"
            },
            {
                "client_name": "XYZ Ltd",
                "client_email": "info@xyzltd.com", 
                "client_phone": "+1555000002",
                "title": "Equipment Maintenance",
                "description": "Routine maintenance check on existing equipment",
                "location": {
                    "address": "456 Industrial Blvd, Brooklyn, NY 11201",
                    "latitude": 40.6892,
                    "longitude": -73.9442
                },
                "priority": "medium"
            },
            {
                "client_name": "Tech Solutions Inc",
                "client_email": "support@techsolutions.com",
                "client_phone": "+1555000003", 
                "title": "Emergency Repair",
                "description": "Urgent repair needed for critical system failure",
                "location": {
                    "address": "789 Tech Park, Queens, NY 11101",
                    "latitude": 40.7505,
                    "longitude": -73.9934
                },
                "priority": "urgent"
            }
        ]

        all_success = True
        for job_data in jobs_data:
            success, response = self.run_test(
                f"Create Job - {job_data['title']}",
                "POST",
                "jobs",
                200,
                data=job_data
            )
            if success and 'id' in response:
                self.created_resources['jobs'].append(response)
            all_success = all_success and success

        return all_success

    def test_get_jobs(self):
        """Test getting jobs with various filters"""
        # Get all jobs
        success1, response1 = self.run_test(
            "Get All Jobs",
            "GET",
            "jobs", 
            200
        )

        # Get pending jobs
        success2, response2 = self.run_test(
            "Get Pending Jobs",
            "GET",
            "jobs",
            200,
            params={"status": "pending"}
        )

        # Get high priority jobs
        success3, response3 = self.run_test(
            "Get High Priority Jobs",
            "GET", 
            "jobs",
            200,
            params={"priority": "high"}
        )

        return success1 and success2 and success3

    def test_job_assignment(self):
        """Test assigning jobs to field agents"""
        if not self.created_resources['jobs'] or not self.created_resources['users']:
            print("❌ Cannot test job assignment - no jobs or users created")
            return False

        # Find a field agent
        field_agents = [u for u in self.created_resources['users'] if u['role'] == 'field_agent']
        if not field_agents:
            print("❌ No field agents available for assignment")
            return False

        # Assign first job to first field agent
        job = self.created_resources['jobs'][0]
        agent = field_agents[0]

        success, response = self.run_test(
            f"Assign Job to Agent",
            "PUT",
            f"jobs/{job['id']}/assign",
            200,
            params={"agent_id": agent['id']}
        )

        return success

    def test_job_updates(self):
        """Test job updates (check-in/check-out)"""
        if not self.created_resources['jobs'] or not self.created_resources['users']:
            print("❌ Cannot test job updates - no jobs or users created")
            return False

        # Find assigned job and agent
        field_agents = [u for u in self.created_resources['users'] if u['role'] == 'field_agent']
        if not field_agents:
            print("❌ No field agents available")
            return False

        job = self.created_resources['jobs'][0]
        agent = field_agents[0]

        # Test check-in
        check_in_data = {
            "job_id": job['id'],
            "agent_id": agent['id'],
            "agent_name": agent['name'],
            "update_type": "check_in",
            "message": "Arrived at job location",
            "location": {"lat": 40.7128, "lng": -74.0060}
        }

        success1, response1 = self.run_test(
            "Job Check-In",
            "POST",
            "job-updates",
            200,
            data=check_in_data
        )

        # Test check-out with completion
        check_out_data = {
            "job_id": job['id'],
            "agent_id": agent['id'], 
            "agent_name": agent['name'],
            "update_type": "check_out",
            "message": "Job completed successfully",
            "location": {"lat": 40.7128, "lng": -74.0060},
            "metadata": {"completed": True}
        }

        success2, response2 = self.run_test(
            "Job Check-Out (Complete)",
            "POST",
            "job-updates",
            200,
            data=check_out_data
        )

        return success1 and success2

    def test_location_update(self):
        """Test location tracking"""
        if not self.created_resources['users']:
            print("❌ Cannot test location update - no users created")
            return False

        field_agents = [u for u in self.created_resources['users'] if u['role'] == 'field_agent']
        if not field_agents:
            print("❌ No field agents available")
            return False

        agent = field_agents[0]
        location_data = {
            "user_id": agent['id'],
            "latitude": 40.7589,
            "longitude": -73.9851
        }

        success, response = self.run_test(
            "Update Agent Location",
            "POST",
            "location-update",
            200,
            data=location_data
        )

        return success

    def test_dashboard_data(self):
        """Test dashboard data endpoint"""
        success, response = self.run_test(
            "Get Dashboard Data",
            "GET",
            "dashboard",
            200
        )

        if success and isinstance(response, dict):
            print(f"   Job stats: {response.get('job_stats', {})}")
            print(f"   Active agents: {response.get('active_agents_count', 0)}")
            print(f"   Total jobs: {response.get('total_jobs', 0)}")

        return success

    def run_all_tests(self):
        """Run all API tests in sequence"""
        print("🚀 Starting CRM API Tests")
        print("=" * 50)

        # Test sequence
        tests = [
            ("Health Check", self.test_health_check),
            ("Create Users", self.test_create_users),
            ("Get Users", self.test_get_users),
            ("Create Jobs", self.test_create_jobs),
            ("Get Jobs", self.test_get_jobs),
            ("Job Assignment", self.test_job_assignment),
            ("Job Updates", self.test_job_updates),
            ("Location Update", self.test_location_update),
            ("Dashboard Data", self.test_dashboard_data)
        ]

        print(f"\n📋 Running {len(tests)} test suites...")

        for test_name, test_func in tests:
            print(f"\n{'='*20} {test_name} {'='*20}")
            try:
                result = test_func()
                if not result:
                    print(f"⚠️  {test_name} had some failures")
            except Exception as e:
                print(f"💥 {test_name} crashed: {str(e)}")

        # Print final results
        print("\n" + "="*50)
        print("📊 FINAL RESULTS")
        print("="*50)
        print(f"Tests run: {self.tests_run}")
        print(f"Tests passed: {self.tests_passed}")
        print(f"Success rate: {(self.tests_passed/self.tests_run*100):.1f}%" if self.tests_run > 0 else "0%")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed!")
            return 0
        else:
            print(f"❌ {self.tests_run - self.tests_passed} tests failed")
            return 1

def main():
    tester = CRMAPITester()
    return tester.run_all_tests()

if __name__ == "__main__":
    sys.exit(main())