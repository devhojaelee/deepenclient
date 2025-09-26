import { useState, useEffect } from 'react';
import { Wifi, WifiOff, Building, Calendar, TrendingUp, MessageSquare } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useAuth } from '../components/ProtectedRoute';
import Breadcrumb from '../components/Breadcrumb';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { ClientAPI, MeetingAPI, type Client, type Meeting } from '@/lib/api';
import { useAPI } from '@/lib/api';
import toast from 'react-hot-toast';

export default function Dashboard() {
  const { user } = useAuth();
  const [clients, setClients] = useState<Client[]>([]);
  const [recentMeetings, setRecentMeetings] = useState<Meeting[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  // API hooks
  const { isConnected } = useAPI();

  // Load dashboard data
  useEffect(() => {
    const loadDashboardData = async () => {
      try {
        setIsLoading(true);
        const [clientsData, meetingsData] = await Promise.all([
          ClientAPI.getAll(),
          MeetingAPI.getRecent(5) // Get 5 most recent meetings
        ]);
        setClients(clientsData);
        setRecentMeetings(meetingsData);
      } catch (error) {
        console.error('Failed to load dashboard data:', error);
        toast.error('Failed to load dashboard data');
        // Set empty arrays on error to prevent crash
        setClients([]);
        setRecentMeetings([]);
      } finally {
        setIsLoading(false);
      }
    };

    if (user) {
      loadDashboardData();
    }
  }, [user]);

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-7xl mx-auto py-8 px-4 sm:px-6 lg:px-8">
        <Breadcrumb items={[{ label: 'Dashboard', current: true }]} />

        {/* Header */}
        <div className="mb-6">
          <div>
            <h1 className="text-2xl sm:text-3xl font-bold text-foreground">Dashboard</h1>
            <p className="text-muted-foreground mt-2 text-sm sm:text-base">
              Welcome back, {user?.name}. Here's your meeting overview.
            </p>
          </div>
        </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <Card>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">Total Clients</p>
                <p className="text-2xl font-bold">{clients.length}</p>
              </div>
              <Building className="h-8 w-8 text-blue-600" />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">Recent Meetings</p>
                <p className="text-2xl font-bold">{recentMeetings.length}</p>
              </div>
              <Calendar className="h-8 w-8 text-green-600" />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">Active Sessions</p>
                <p className="text-2xl font-bold">{isConnected ? '1' : '0'}</p>
              </div>
              <div className={`h-8 w-8 ${isConnected ? 'text-green-600' : 'text-red-600'}`}>
                {isConnected ? <Wifi className="h-8 w-8" /> : <WifiOff className="h-8 w-8" />}
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">Total Meetings</p>
                <p className="text-2xl font-bold">{clients.reduce((sum, client) => sum + (client.meeting_count || 0), 0)}</p>
              </div>
              <TrendingUp className="h-8 w-8 text-purple-600" />
            </div>
          </CardContent>
        </Card>
      </div>


      {/* Recent Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Clients */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Building className="h-5 w-5" />
              Recent Clients
            </CardTitle>
          </CardHeader>
          <CardContent>
            {isLoading ? (
              <div className="space-y-3">
                {[...Array(3)].map((_, i) => (
                  <div key={i} className="flex items-center justify-between p-3 rounded-lg bg-muted animate-pulse">
                    <div className="flex items-center gap-3">
                      <div className="h-8 w-8 bg-gray-300 rounded"></div>
                      <div>
                        <div className="h-4 w-24 bg-gray-300 rounded mb-1"></div>
                        <div className="h-3 w-16 bg-gray-300 rounded"></div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : clients.length === 0 ? (
              <div className="text-center py-8">
                <Building className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                <p className="text-muted-foreground mb-4">No clients yet</p>
                <Button variant="outline" asChild>
                  <Link to="/clients">Add Your First Client</Link>
                </Button>
              </div>
            ) : (
              <div className="space-y-3">
                {clients.slice(0, 5).map((client) => (
                  <div key={client.id} className="flex items-center justify-between p-3 rounded-lg hover:bg-muted/50 transition-colors">
                    <div className="flex items-center gap-3">
                      <Building className="h-6 w-6 text-blue-600" />
                      <div>
                        <p className="font-medium">{client.name}</p>
                        {client.industry && (
                          <p className="text-sm text-muted-foreground">{client.industry}</p>
                        )}
                      </div>
                    </div>
                    <Badge variant="outline">{client.meeting_count || 0} meetings</Badge>
                  </div>
                ))}
                {clients.length > 5 && (
                  <Button variant="outline" asChild className="w-full mt-3">
                    <Link to="/clients">View All Clients</Link>
                  </Button>
                )}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Recent Meetings */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Calendar className="h-5 w-5" />
              Recent Meetings
            </CardTitle>
          </CardHeader>
          <CardContent>
            {isLoading ? (
              <div className="space-y-3">
                {[...Array(3)].map((_, i) => (
                  <div key={i} className="flex items-center justify-between p-3 rounded-lg bg-muted animate-pulse">
                    <div className="flex items-center gap-3">
                      <div className="h-8 w-8 bg-gray-300 rounded"></div>
                      <div>
                        <div className="h-4 w-32 bg-gray-300 rounded mb-1"></div>
                        <div className="h-3 w-20 bg-gray-300 rounded"></div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : recentMeetings.length === 0 ? (
              <div className="text-center py-8">
                <Calendar className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                <p className="text-muted-foreground mb-4">No meetings yet</p>
                <Button variant="outline" asChild>
                  <Link to="/clients">Schedule Your First Meeting</Link>
                </Button>
              </div>
            ) : (
              <div className="space-y-3">
                {recentMeetings.map((meeting) => (
                  <div key={meeting.id} className="flex items-center justify-between p-3 rounded-lg hover:bg-muted/50 transition-colors">
                    <div className="flex items-center gap-3">
                      <MessageSquare className="h-6 w-6 text-green-600" />
                      <div>
                        <p className="font-medium">{meeting.title}</p>
                        <p className="text-sm text-muted-foreground">
                          {meeting.meeting_date
                            ? new Date(meeting.meeting_date).toLocaleDateString()
                            : new Date(meeting.created_at).toLocaleDateString()
                          }
                        </p>
                      </div>
                    </div>
                    <Badge variant="outline">{meeting.meeting_data_count || 0} entries</Badge>
                  </div>
                ))}
                <Button variant="outline" asChild className="w-full mt-3">
                  <Link to="/clients">View All Meetings</Link>
                </Button>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
      </div>
    </div>
  );
}