import { useState, useEffect } from 'react';
import { Link, useParams, useNavigate } from 'react-router-dom';
import { toast } from 'react-hot-toast';
import Navigation from '../components/Navigation';
import Breadcrumb from '../components/Breadcrumb';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { ClientAPI, MeetingAPI, type Client, type Meeting } from '../lib/api';
import { ArrowLeft, Plus, Calendar, Clock, FileText, Trash2 } from 'lucide-react';

export default function ClientMeetingsPage() {
  const { clientId } = useParams<{ clientId: string }>();
  const navigate = useNavigate();

  const [client, setClient] = useState<Client | null>(null);
  const [meetings, setMeetings] = useState<Meeting[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [createForm, setCreateForm] = useState({
    title: '',
    description: '',
    meeting_date: '',
  });
  const [isCreating, setIsCreating] = useState(false);

  useEffect(() => {
    if (!clientId) {
      navigate('/clients');
      return;
    }

    loadClientData();
  }, [clientId, navigate]);

  const loadClientData = async () => {
    if (!clientId) return;

    try {
      setIsLoading(true);
      const [clientData, meetingsData] = await Promise.all([
        ClientAPI.getById(parseInt(clientId)),
        MeetingAPI.getByClient(parseInt(clientId))
      ]);

      setClient(clientData);
      setMeetings(meetingsData);
    } catch (error) {
      toast.error('Failed to load client data');
      console.error('Error loading client data:', error);
      navigate('/clients');
    } finally {
      setIsLoading(false);
    }
  };

  const handleCreateSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!createForm.title.trim() || !clientId) {
      toast.error('Meeting title is required');
      return;
    }

    setIsCreating(true);

    try {
      await MeetingAPI.create({
        client_id: parseInt(clientId),
        title: createForm.title.trim(),
        description: createForm.description.trim() || undefined,
        meeting_date: createForm.meeting_date || undefined,
      });

      toast.success('Meeting created successfully');
      setCreateForm({ title: '', description: '', meeting_date: '' });
      setShowCreateForm(false);
      loadClientData();
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Failed to create meeting');
    } finally {
      setIsCreating(false);
    }
  };

  const handleDeleteMeeting = async (meetingId: number, meetingTitle: string) => {
    if (!confirm(`Are you sure you want to delete "${meetingTitle}"? This will also delete all meeting data.`)) {
      return;
    }

    try {
      await MeetingAPI.delete(meetingId);
      toast.success('Meeting deleted successfully');
      loadClientData();
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Failed to delete meeting');
    }
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
    });
  };

  const formatDateTime = (dateString: string) => {
    return new Date(dateString).toLocaleString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-indigo-600"></div>
      </div>
    );
  }

  if (!client) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <h1 className="text-2xl font-bold text-gray-900 mb-4">Client not found</h1>
          <Button onClick={() => navigate('/clients')}>
            <ArrowLeft className="h-4 w-4 mr-2" />
            Back to Clients
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Navigation />
      <div className="max-w-7xl mx-auto py-8 px-4 sm:px-6 lg:px-8">
        <Breadcrumb
          items={[
            { label: 'Clients', href: '/clients' },
            { label: client?.name || 'Loading...', current: true }
          ]}
        />

        <div className="mb-8">

          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">{client.name}</h1>
              <p className="mt-2 text-gray-600">
                {client.industry && `${client.industry} • `}
                Meetings and discussion history
              </p>
              {client.description && (
                <p className="mt-1 text-gray-500 text-sm">{client.description}</p>
              )}
            </div>
            <Button onClick={() => setShowCreateForm(true)} className="flex items-center gap-2">
              <Plus className="h-4 w-4" />
              New Meeting
            </Button>
          </div>
        </div>

        {showCreateForm && (
          <div className="mb-8 bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">Create New Meeting</h2>
            <form onSubmit={handleCreateSubmit} className="space-y-4">
              <div>
                <Label htmlFor="meeting-title">Meeting Title *</Label>
                <Input
                  id="meeting-title"
                  type="text"
                  value={createForm.title}
                  onChange={(e) => setCreateForm({ ...createForm, title: e.target.value })}
                  placeholder="Enter meeting title or topic"
                  required
                />
              </div>

              <div>
                <Label htmlFor="meeting-date">Meeting Date</Label>
                <Input
                  id="meeting-date"
                  type="datetime-local"
                  value={createForm.meeting_date}
                  onChange={(e) => setCreateForm({ ...createForm, meeting_date: e.target.value })}
                />
              </div>

              <div>
                <Label htmlFor="meeting-description">Description</Label>
                <Textarea
                  id="meeting-description"
                  value={createForm.description}
                  onChange={(e) => setCreateForm({ ...createForm, description: e.target.value })}
                  placeholder="Meeting agenda, objectives, or notes..."
                  rows={3}
                />
              </div>

              <div className="flex gap-3">
                <Button type="submit" disabled={isCreating}>
                  {isCreating ? 'Creating...' : 'Create Meeting'}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => {
                    setShowCreateForm(false);
                    setCreateForm({ title: '', description: '', meeting_date: '' });
                  }}
                >
                  Cancel
                </Button>
              </div>
            </form>
          </div>
        )}

        {meetings.length === 0 ? (
          <div className="bg-white rounded-lg shadow p-8 text-center">
            <Calendar className="h-12 w-12 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-gray-900 mb-2">No meetings yet</h3>
            <p className="text-gray-600 mb-4">
              Start your first meeting with {client.name}
            </p>
            <Button onClick={() => setShowCreateForm(true)} className="flex items-center gap-2">
              <Plus className="h-4 w-4" />
              Create First Meeting
            </Button>
          </div>
        ) : (
          <div className="space-y-4">
            {meetings.map((meeting) => (
              <div key={meeting.id} className="bg-white rounded-lg shadow hover:shadow-md transition-shadow">
                <div className="p-6">
                  <div className="flex items-start justify-between mb-4">
                    <div className="flex-1">
                      <h3 className="text-lg font-semibold text-gray-900 mb-2">
                        {meeting.title}
                      </h3>

                      <div className="flex items-center gap-4 text-sm text-gray-600 mb-2">
                        {meeting.meeting_date && (
                          <div className="flex items-center">
                            <Calendar className="h-4 w-4 mr-1" />
                            {formatDate(meeting.meeting_date)}
                          </div>
                        )}
                        <div className="flex items-center">
                          <Clock className="h-4 w-4 mr-1" />
                          Created {formatDateTime(meeting.created_at)}
                        </div>
                      </div>

                      {meeting.description && (
                        <p className="text-gray-600 text-sm line-clamp-2 mb-4">
                          {meeting.description}
                        </p>
                      )}
                    </div>
                  </div>

                  <div className="flex items-center justify-between">
                    <div className="flex items-center text-sm text-gray-500">
                      <FileText className="h-4 w-4 mr-1" />
                      {meeting.meeting_data_count || 0} data entries
                    </div>

                    <div className="flex gap-2">
                      <Link to={`/meetings/${meeting.id}`}>
                        <Button variant="outline" size="sm">
                          View Details
                        </Button>
                      </Link>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => handleDeleteMeeting(meeting.id, meeting.title)}
                        className="text-red-600 hover:text-red-700"
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}