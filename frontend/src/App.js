import React, { useState, useEffect, createContext, useContext } from 'react';
import { BrowserRouter, Routes, Route, Navigate, useNavigate } from 'react-router-dom';
import axios from 'axios';
import './App.css';

// Import UI components
import { Button } from './components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './components/ui/card';
import { Badge } from './components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './components/ui/tabs';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from './components/ui/dialog';
import { Input } from './components/ui/input';
import { Label } from './components/ui/label';
import { Textarea } from './components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './components/ui/select';

// Import icons
import { 
  MapPin, 
  Users, 
  Briefcase, 
  Clock, 
  CheckCircle, 
  XCircle, 
  AlertTriangle, 
  Plus, 
  Calendar, 
  Phone, 
  Mail,
  Navigation2,
  Camera,
  FileText,
  Activity,
  Settings,
  LogOut,
  DollarSign,
  Target,
  UserPlus,
  Eye,
  Shield,
  Home,
  ClipboardList,
  TrendingUp,
  UserCheck
} from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Auth Context
const AuthContext = createContext();

const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

// Auth Provider
const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(localStorage.getItem('token'));
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (token) {
      axios.defaults.headers.common['Authorization'] = `Bearer ${token}`;
      fetchCurrentUser();
    } else {
      setLoading(false);
    }
  }, [token]);

  const fetchCurrentUser = async () => {
    try {
      const response = await axios.get(`${API}/me`);
      setUser(response.data);
    } catch (error) {
      console.error('Error fetching user:', error);
      logout();
    } finally {
      setLoading(false);
    }
  };

  const login = async (credentials) => {
    try {
      console.log('Login attempt with credentials:', credentials);
      const response = await axios.post(`${API}/login`, credentials);
      console.log('Login response:', response.data);
      const { access_token, user: userData } = response.data;
      
      localStorage.setItem('token', access_token);
      setToken(access_token);
      setUser(userData);
      axios.defaults.headers.common['Authorization'] = `Bearer ${access_token}`;
      
      return { success: true };
    } catch (error) {
      console.error('Login error:', error.response?.data);
      return { 
        success: false, 
        error: error.response?.data?.detail || 'Login failed' 
      };
    }
  };

  const logout = () => {
    localStorage.removeItem('token');
    setToken(null);
    setUser(null);
    delete axios.defaults.headers.common['Authorization'];
  };

  const value = {
    user,
    token,
    loading,
    login,
    logout,
    isAuthenticated: !!user
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
};

// Login Component
const LoginPage = () => {
  const [formData, setFormData] = useState({
    email: 'director@clientcore.com',
    password: 'admin123',
    role: 'director'
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const { login } = useAuth();

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.role) {
      setError('Please select your role');
      return;
    }

    setLoading(true);
    setError('');

    console.log('Attempting login with:', formData);
    const result = await login(formData);
    
    if (!result.success) {
      setError(result.error);
      console.error('Login failed:', result.error);
    }
    
    setLoading(false);
  };

  const roleOptions = [
    { value: 'director', label: 'Director' },
    { value: 'manager', label: 'Manager' },
    { value: 'planner', label: 'Planner' },
    { value: 'admin_staff', label: 'Admin Staff' },
    { value: 'field_agent', label: 'Field Agent' }
  ];

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 via-white to-purple-50">
      <Card className="w-full max-w-md shadow-xl">
        <CardHeader className="text-center space-y-4">
          <div className="flex justify-center">
            <div className="bg-blue-600 p-3 rounded-full">
              <Shield className="h-8 w-8 text-white" />
            </div>
          </div>
          <div>
            <CardTitle className="text-2xl font-bold text-gray-900">Client Core</CardTitle>
            <CardDescription className="text-gray-600">Sign in to your account</CardDescription>
          </div>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="role">Select Your Role</Label>
              <select
                id="role"
                value={formData.role}
                onChange={(e) => setFormData({ ...formData, role: e.target.value })}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                required
              >
                <option value="">Choose your role</option>
                {roleOptions.map((role) => (
                  <option key={role.value} value={role.value}>
                    {role.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="space-y-2">
              <Label htmlFor="email">Email</Label>
              <Input
                id="email"
                type="email"
                value={formData.email}
                onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                required
                placeholder="Enter your email"
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="password">Password</Label>
              <Input
                id="password"
                type="password"
                value={formData.password}
                onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                required
                placeholder="Enter your password"
              />
            </div>

            {error && (
              <div className="bg-red-50 border border-red-200 text-red-600 px-4 py-3 rounded-md text-sm">
                {error}
              </div>
            )}

            <Button type="submit" className="w-full" disabled={loading}>
              {loading ? 'Signing in...' : 'Sign In'}
            </Button>
          </form>

          <div className="mt-6 text-center text-sm text-gray-600">
            <p><strong>Demo Credentials:</strong></p>
            <p>Email: director@clientcore.com</p>
            <p>Password: admin123</p>
            <p>Role: Director</p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

// Protected Route Component
const ProtectedRoute = ({ children, allowedRoles = [] }) => {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (allowedRoles.length > 0 && !allowedRoles.includes(user.role)) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <Card>
          <CardContent className="pt-6">
            <div className="text-center">
              <AlertTriangle className="h-12 w-12 text-red-500 mx-auto mb-4" />
              <h2 className="text-xl font-semibold mb-2">Access Denied</h2>
              <p className="text-gray-600">You don't have permission to access this area.</p>
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  return children;
};

// Navigation Component
const AppNavigation = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const getRoleDisplay = (role) => {
    const roleMap = {
      director: 'Director',
      manager: 'Manager',
      planner: 'Planner',
      admin_staff: 'Admin Staff',
      field_agent: 'Field Agent'
    };
    return roleMap[role] || role;
  };

  return (
    <nav className="bg-white shadow-sm border-b border-gray-200">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between h-16">
          <div className="flex items-center space-x-4">
            <div className="flex items-center space-x-2">
              <Shield className="h-6 w-6 text-blue-600" />
              <span className="text-xl font-bold text-gray-900">Client Core</span>
            </div>
            
            <div className="hidden md:flex items-center space-x-2 text-sm text-gray-600">
              <span>|</span>
              <Badge variant="outline">{getRoleDisplay(user?.role)}</Badge>
            </div>
          </div>
          
          <div className="flex items-center space-x-4">
            <span className="text-sm font-medium text-gray-700">{user?.name}</span>
            <Button variant="ghost" size="sm" onClick={handleLogout}>
              <LogOut className="h-4 w-4 mr-2" />
              Logout
            </Button>
          </div>
        </div>
      </div>
    </nav>
  );
};

// Director/Manager Dashboard
const ManagementDashboard = () => {
  const [dashboardData, setDashboardData] = useState(null);
  const [jobs, setJobs] = useState([]);
  const [leads, setLeads] = useState([]);
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const { user } = useAuth();

  const fetchData = async () => {
    try {
      const [dashResponse, jobsResponse, leadsResponse, usersResponse] = await Promise.all([
        axios.get(`${API}/dashboard`),
        axios.get(`${API}/jobs`),
        axios.get(`${API}/leads`),
        axios.get(`${API}/users`)
      ]);

      setDashboardData(dashResponse.data);
      setJobs(jobsResponse.data);
      setLeads(leadsResponse.data);
      setUsers(usersResponse.data);
    } catch (error) {
      console.error('Error fetching data:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
  }, []);

  if (loading) {
    return <div className="flex items-center justify-center min-h-screen">
      <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
    </div>;
  }

  return (
    <div className="p-6 max-w-7xl mx-auto">
      {/* Header Stats */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Jobs</CardTitle>
            <Briefcase className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{dashboardData?.total_jobs || 0}</div>
            <p className="text-xs text-muted-foreground">
              {dashboardData?.job_stats?.pending || 0} pending
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Leads</CardTitle>
            <Target className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{dashboardData?.total_leads || 0}</div>
            <p className="text-xs text-muted-foreground">
              {dashboardData?.lead_stats?.new || 0} new
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Active Agents</CardTitle>
            <Users className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{dashboardData?.active_agents_count || 0}</div>
            <p className="text-xs text-muted-foreground">Field agents</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Revenue</CardTitle>
            <DollarSign className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">$45,231</div>
            <p className="text-xs text-muted-foreground">This month</p>
          </CardContent>
        </Card>
      </div>

      <Tabs defaultValue="overview" className="w-full">
        <TabsList className="grid w-full grid-cols-5">
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="jobs">Jobs</TabsTrigger>
          <TabsTrigger value="leads">Leads</TabsTrigger>
          <TabsTrigger value="agents">Agents</TabsTrigger>
          <TabsTrigger value="users">Users</TabsTrigger>
        </TabsList>

        <TabsContent value="overview">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle>Recent Jobs</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {jobs.slice(0, 5).map((job) => (
                    <div key={job.id} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                      <div>
                        <p className="font-medium">{job.title}</p>
                        <p className="text-sm text-gray-600">{job.client_name}</p>
                      </div>
                      <Badge className={getStatusColor(job.status)}>
                        {job.status.replace('_', ' ')}
                      </Badge>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Recent Leads</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {leads.slice(0, 5).map((lead) => (
                    <div key={lead.id} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                      <div>
                        <p className="font-medium">{lead.client_name}</p>
                        <p className="text-sm text-gray-600">{lead.description}</p>
                      </div>
                      <div className="text-right">
                        <Badge className={getLeadStatusColor(lead.status)}>
                          {lead.status}
                        </Badge>
                        {lead.estimated_value && (
                          <p className="text-sm text-green-600 font-medium mt-1">
                            ${lead.estimated_value}
                          </p>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="jobs">
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-xl font-semibold">Job Management</h2>
            <CreateJobDialog onJobCreated={fetchData} />
          </div>
          <JobsList jobs={jobs} onUpdate={fetchData} />
        </TabsContent>

        <TabsContent value="leads">
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-xl font-semibold">Lead Management</h2>
            <CreateLeadDialog onLeadCreated={fetchData} />
          </div>
          <LeadsList leads={leads} users={users} onUpdate={fetchData} />
        </TabsContent>

        <TabsContent value="agents">
          <h2 className="text-xl font-semibold mb-4">Field Agent Management</h2>
          <AgentsList agents={dashboardData?.active_agents || []} />
        </TabsContent>

        <TabsContent value="users">
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-xl font-semibold">User Management</h2>
            {(user.role === 'director' || user.role === 'manager') && (
              <CreateUserDialog onUserCreated={fetchData} />
            )}
          </div>
          <UsersList users={users} onUpdate={fetchData} currentUser={user} />
        </TabsContent>
      </Tabs>
    </div>
  );
};

// Planner Dashboard
const PlannerDashboard = () => {
  const [jobs, setJobs] = useState([]);
  const [agents, setAgents] = useState([]);
  const [leads, setLeads] = useState([]);
  const [loading, setLoading] = useState(true);

  const fetchData = async () => {
    try {
      const [jobsResponse, agentsResponse, leadsResponse] = await Promise.all([
        axios.get(`${API}/jobs`),
        axios.get(`${API}/users?role=field_agent`),
        axios.get(`${API}/leads`)
      ]);

      setJobs(jobsResponse.data);
      setAgents(agentsResponse.data);
      setLeads(leadsResponse.data);
    } catch (error) {
      console.error('Error fetching data:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
  }, []);

  if (loading) {
    return <div className="flex items-center justify-center min-h-screen">
      <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
    </div>;
  }

  return (
    <div className="p-6 max-w-7xl mx-auto">
      <div className="mb-8">
        <h1 className="text-2xl font-bold mb-2">Planning Dashboard</h1>
        <p className="text-gray-600">Manage job assignments and resource allocation</p>
      </div>

      <Tabs defaultValue="assignments" className="w-full">
        <TabsList className="grid w-full grid-cols-4">
          <TabsTrigger value="assignments">Job Assignments</TabsTrigger>
          <TabsTrigger value="schedule">Schedule</TabsTrigger>
          <TabsTrigger value="leads">Lead Allocation</TabsTrigger>
          <TabsTrigger value="resources">Resources</TabsTrigger>
        </TabsList>

        <TabsContent value="assignments">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <Card className="lg:col-span-2">
              <CardHeader>
                <CardTitle>Unassigned Jobs</CardTitle>
                <CardDescription>Jobs waiting for assignment</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {jobs.filter(job => !job.assigned_agent_id).map((job) => (
                    <JobAssignmentCard key={job.id} job={job} agents={agents} onUpdate={fetchData} />
                  ))}
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Agent Workload</CardTitle>
                <CardDescription>Current assignments per agent</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {agents.map((agent) => {
                    const assignedJobs = jobs.filter(job => job.assigned_agent_id === agent.id);
                    return (
                      <div key={agent.id} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                        <div>
                          <p className="font-medium">{agent.name}</p>
                          <p className="text-sm text-gray-600">{assignedJobs.length} active jobs</p>
                        </div>
                        <div className={`w-3 h-3 rounded-full ${
                          agent.last_seen && new Date(agent.last_seen).getTime() > Date.now() - 3600000 
                            ? 'bg-green-500' 
                            : 'bg-gray-300'
                        }`} />
                      </div>
                    );
                  })}
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="schedule">
          <Card>
            <CardHeader>
              <CardTitle>Job Schedule</CardTitle>
              <CardDescription>Overview of scheduled jobs</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid gap-4">
                {jobs.filter(job => job.assigned_agent_id).map((job) => (
                  <div key={job.id} className="flex items-center justify-between p-4 border rounded-lg">
                    <div>
                      <h3 className="font-medium">{job.title}</h3>
                      <p className="text-sm text-gray-600">{job.client_name}</p>
                      <p className="text-sm text-gray-500">Agent: {job.assigned_agent_name}</p>
                    </div>
                    <div className="text-right">
                      <Badge className={getStatusColor(job.status)}>
                        {job.status.replace('_', ' ')}
                      </Badge>
                      <p className="text-sm text-gray-500 mt-1">
                        {job.estimated_duration} mins
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="leads">
          <LeadAllocationView leads={leads} agents={agents} onUpdate={fetchData} />
        </TabsContent>

        <TabsContent value="resources">
          <ResourceOverview agents={agents} jobs={jobs} />
        </TabsContent>
      </Tabs>
    </div>
  );
};

// Field Agent Dashboard
const FieldAgentDashboard = () => {
  const [jobs, setJobs] = useState([]);
  const [currentLocation, setCurrentLocation] = useState(null);
  const [selectedJob, setSelectedJob] = useState(null);
  const { user } = useAuth();

  useEffect(() => {
    fetchJobs();
    getCurrentLocation();
  }, []);

  const fetchJobs = async () => {
    try {
      const response = await axios.get(`${API}/jobs`);
      setJobs(response.data);
    } catch (error) {
      console.error('Error fetching jobs:', error);
    }
  };

  const getCurrentLocation = () => {
    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (position) => {
          const location = {
            lat: position.coords.latitude,
            lng: position.coords.longitude
          };
          setCurrentLocation(location);
          updateLocation(location);
        },
        (error) => console.error('Location error:', error)
      );
    }
  };

  const updateLocation = async (location) => {
    try {
      await axios.post(`${API}/location-update`, {
        user_id: user.id,
        latitude: location.lat,
        longitude: location.lng
      });
    } catch (error) {
      console.error('Error updating location:', error);
    }
  };

  const handleJobAction = async (jobId, action, metadata = {}) => {
    try {
      await axios.post(`${API}/job-updates`, {
        job_id: jobId,
        agent_id: user.id,
        agent_name: user.name,
        update_type: action,
        message: `${action.replace('_', ' ')} at ${new Date().toLocaleTimeString()}`,
        location: currentLocation,
        metadata
      });
      fetchJobs();
    } catch (error) {
      console.error(`Error with ${action}:`, error);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-2xl mx-auto p-4">
        {/* Header */}
        <Card className="mb-6">
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="text-lg">Welcome, {user?.name}</CardTitle>
                <CardDescription>Field Agent Dashboard</CardDescription>
              </div>
              <div className="flex items-center gap-2">
                {currentLocation && (
                  <Badge className="bg-green-100 text-green-800">
                    <Navigation2 className="h-3 w-3 mr-1" />
                    Location Active
                  </Badge>
                )}
              </div>
            </div>
          </CardHeader>
        </Card>

        {/* Quick Stats */}
        <div className="grid grid-cols-3 gap-4 mb-6">
          <Card>
            <CardContent className="pt-4">
              <div className="text-center">
                <div className="text-2xl font-bold text-blue-600">
                  {jobs.filter(j => j.status === 'assigned').length}
                </div>
                <p className="text-sm text-gray-600">Assigned</p>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="pt-4">
              <div className="text-center">
                <div className="text-2xl font-bold text-purple-600">
                  {jobs.filter(j => j.status === 'in_progress').length}
                </div>
                <p className="text-sm text-gray-600">In Progress</p>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="pt-4">
              <div className="text-center">
                <div className="text-2xl font-bold text-green-600">
                  {jobs.filter(j => j.status === 'completed').length}
                </div>
                <p className="text-sm text-gray-600">Completed</p>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Jobs List */}
        <div className="space-y-4">
          <h2 className="text-xl font-semibold">Your Jobs</h2>
          
          {jobs.length === 0 ? (
            <Card>
              <CardContent className="pt-6 text-center">
                <ClipboardList className="h-12 w-12 text-gray-400 mx-auto mb-4" />
                <p className="text-gray-600">No jobs assigned yet</p>
              </CardContent>
            </Card>
          ) : (
            jobs.map((job) => (
              <FieldJobCard
                key={job.id}
                job={job}
                onAction={handleJobAction}
                onViewDetails={setSelectedJob}
                currentLocation={currentLocation}
              />
            ))
          )}
        </div>

        {/* Job Details Modal */}
        {selectedJob && (
          <JobDetailsModal
            job={selectedJob}
            onClose={() => setSelectedJob(null)}
            onAction={handleJobAction}
            currentLocation={currentLocation}
          />
        )}
      </div>
    </div>
  );
};

// Helper Functions
const getStatusColor = (status) => {
  const colors = {
    pending: 'bg-yellow-100 text-yellow-800',
    assigned: 'bg-blue-100 text-blue-800',
    in_progress: 'bg-purple-100 text-purple-800',
    completed: 'bg-green-100 text-green-800',
    failed: 'bg-red-100 text-red-800',
    cancelled: 'bg-gray-100 text-gray-800'
  };
  return colors[status] || 'bg-gray-100 text-gray-800';
};

const getLeadStatusColor = (status) => {
  const colors = {
    new: 'bg-blue-100 text-blue-800',
    contacted: 'bg-yellow-100 text-yellow-800',
    qualified: 'bg-purple-100 text-purple-800',
    quoted: 'bg-orange-100 text-orange-800',
    won: 'bg-green-100 text-green-800',
    lost: 'bg-red-100 text-red-800'
  };
  return colors[status] || 'bg-gray-100 text-gray-800';
};

const getPriorityColor = (priority) => {
  const colors = {
    low: 'bg-green-100 text-green-800',
    medium: 'bg-yellow-100 text-yellow-800',
    high: 'bg-orange-100 text-orange-800',
    urgent: 'bg-red-100 text-red-800'
  };
  return colors[priority] || 'bg-gray-100 text-gray-800';
};

// Additional Components (simplified versions for space)
const CreateJobDialog = ({ onJobCreated }) => <div>Job Creation Dialog</div>;
const CreateLeadDialog = ({ onLeadCreated }) => <div>Lead Creation Dialog</div>;
const CreateUserDialog = ({ onUserCreated }) => <div>User Creation Dialog</div>;
const JobsList = ({ jobs, onUpdate }) => <div>Jobs List Component</div>;
const LeadsList = ({ leads, users, onUpdate }) => <div>Leads List Component</div>;
const AgentsList = ({ agents }) => <div>Agents List Component</div>;
const UsersList = ({ users, onUpdate, currentUser }) => <div>Users List Component</div>;
const JobAssignmentCard = ({ job, agents, onUpdate }) => <div>Job Assignment Component</div>;
const LeadAllocationView = ({ leads, agents, onUpdate }) => <div>Lead Allocation Component</div>;
const ResourceOverview = ({ agents, jobs }) => <div>Resource Overview Component</div>;
const FieldJobCard = ({ job, onAction, onViewDetails, currentLocation }) => <div>Field Job Card Component</div>;
const JobDetailsModal = ({ job, onClose, onAction, currentLocation }) => <div>Job Details Modal Component</div>;

// Main App Component
function App() {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  return (
    <div className="App">
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={
            user ? <Navigate to="/" replace /> : <LoginPage />
          } />
          
          <Route path="/" element={
            <ProtectedRoute>
              <AppNavigation />
              {user?.role === 'field_agent' ? (
                <FieldAgentDashboard />
              ) : user?.role === 'planner' ? (
                <PlannerDashboard />
              ) : (
                <ManagementDashboard />
              )}
            </ProtectedRoute>
          } />
        </Routes>
      </BrowserRouter>
    </div>
  );
}

function AppWrapper() {
  return (
    <AuthProvider>
      <App />
    </AuthProvider>
  );
}

export default AppWrapper;