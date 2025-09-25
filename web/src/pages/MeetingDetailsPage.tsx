import { useState, useEffect } from 'react';
import { Link, useParams, useNavigate } from 'react-router-dom';
import { toast } from 'react-hot-toast';
import Navigation from '../components/Navigation';
import Breadcrumb from '../components/Breadcrumb';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { MeetingAPI, MeetingDataAPI, ClientAPI, type Meeting, type MeetingData, type Client } from '../lib/api';
import { ArrowLeft, Plus, Calendar, Clock, FileText, Trash2, Save, MessageSquare, Bot } from 'lucide-react';

const MEETING_DATA_TYPES = [
  { value: 'summary', label: 'Meeting Summary' },
  { value: 'technical_analysis', label: 'Technical Analysis' },
  { value: 'strategic_questions', label: 'Strategic Questions' },
  { value: 'captured_context', label: 'Captured Context' },
  { value: 'raw_logs', label: 'Raw Meeting Logs' },
  { value: 'notes', label: 'Additional Notes' },
];

export default function MeetingDetailsPage() {
  const { meetingId } = useParams<{ meetingId: string }>();
  const navigate = useNavigate();

  const [meeting, setMeeting] = useState<Meeting | null>(null);
  const [client, setClient] = useState<Client | null>(null);
  const [meetingData, setMeetingData] = useState<MeetingData[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [createForm, setCreateForm] = useState({
    data_type: '',
    content: '',
  });
  const [isCreating, setIsCreating] = useState(false);
  const [editingData, setEditingData] = useState<{ id: number; content: string } | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const [isProcessingAI, setIsProcessingAI] = useState(false);

  useEffect(() => {
    if (!meetingId) {
      navigate('/clients');
      return;
    }

    loadMeetingData();
  }, [meetingId, navigate]);

  const loadMeetingData = async () => {
    if (!meetingId) return;

    try {
      setIsLoading(true);
      const [meetingResponse, dataResponse] = await Promise.all([
        MeetingAPI.getById(parseInt(meetingId)),
        MeetingDataAPI.getByMeeting(parseInt(meetingId))
      ]);

      setMeeting(meetingResponse);
      setMeetingData(dataResponse);

      // Load client data for breadcrumb
      if (meetingResponse.client_id) {
        try {
          const clientResponse = await ClientAPI.getById(meetingResponse.client_id);
          setClient(clientResponse);
        } catch (error) {
          console.error('Error loading client data:', error);
        }
      }
    } catch (error) {
      toast.error('Failed to load meeting data');
      console.error('Error loading meeting data:', error);
      navigate('/clients');
    } finally {
      setIsLoading(false);
    }
  };

  const handleCreateSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!createForm.data_type || !createForm.content.trim() || !meetingId) {
      toast.error('Data type and content are required');
      return;
    }

    setIsCreating(true);

    try {
      await MeetingDataAPI.create({
        meeting_id: parseInt(meetingId),
        data_type: createForm.data_type,
        content: createForm.content.trim(),
      });

      toast.success('Meeting data created successfully');
      setCreateForm({ data_type: '', content: '' });
      setShowCreateForm(false);
      loadMeetingData();
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Failed to create meeting data');
    } finally {
      setIsCreating(false);
    }
  };

  const handleSaveEdit = async (dataId: number, newContent: string) => {
    if (!newContent.trim()) {
      toast.error('Content cannot be empty');
      return;
    }

    setIsSaving(true);

    try {
      await MeetingDataAPI.update(dataId, { content: newContent.trim() });
      toast.success('Meeting data updated successfully');
      setEditingData(null);
      loadMeetingData();
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Failed to update meeting data');
    } finally {
      setIsSaving(false);
    }
  };

  const handleDeleteData = async (dataId: number, dataType: string) => {
    if (!confirm(`Are you sure you want to delete this ${dataType}?`)) {
      return;
    }

    try {
      await MeetingDataAPI.delete(dataId);
      toast.success('Meeting data deleted successfully');
      loadMeetingData();
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Failed to delete meeting data');
    }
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

  const getDataTypeLabel = (type: string) => {
    const typeObj = MEETING_DATA_TYPES.find(t => t.value === type);
    return typeObj ? typeObj.label : type;
  };

  const getDataTypeColor = (type: string) => {
    const colors = {
      summary: 'bg-blue-100 text-blue-800',
      technical_analysis: 'bg-green-100 text-green-800',
      strategic_questions: 'bg-purple-100 text-purple-800',
      captured_context: 'bg-orange-100 text-orange-800',
      raw_logs: 'bg-gray-100 text-gray-800',
      notes: 'bg-yellow-100 text-yellow-800',
    };
    return colors[type as keyof typeof colors] || 'bg-gray-100 text-gray-800';
  };

  const handleProcessWithAI = async () => {
    if (!meetingId) return;

    setIsProcessingAI(true);
    try {
      const result = await MeetingDataAPI.processWithAI(parseInt(meetingId));
      toast.success(`AI processing completed! Created: ${result.results_created.length} entries`);

      // Show detailed results
      result.results_created.forEach((resultDesc) => {
        toast.success(resultDesc, { duration: 3000 });
      });

      // Reload meeting data to show new entries
      loadMeetingData();
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Failed to process with AI');
    } finally {
      setIsProcessingAI(false);
    }
  };

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-indigo-600"></div>
      </div>
    );
  }

  if (!meeting) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <h1 className="text-2xl font-bold text-gray-900 mb-4">Meeting not found</h1>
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
            { label: client?.name || 'Loading...', href: `/clients/${meeting?.client_id}/meetings` },
            { label: meeting?.title || 'Meeting Details', current: true }
          ]}
        />

        <div className="mb-8">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">{meeting.title}</h1>
              <div className="flex items-center gap-4 text-sm text-gray-600 mt-2">
                {meeting.meeting_date && (
                  <div className="flex items-center">
                    <Calendar className="h-4 w-4 mr-1" />
                    {new Date(meeting.meeting_date).toLocaleDateString()}
                  </div>
                )}
                <div className="flex items-center">
                  <Clock className="h-4 w-4 mr-1" />
                  Created {formatDateTime(meeting.created_at)}
                </div>
              </div>
              {meeting.description && (
                <p className="mt-2 text-gray-600">{meeting.description}</p>
              )}
            </div>
            <div className="flex items-center gap-3">
              <Button onClick={handleProcessWithAI} disabled={isProcessingAI} variant="outline" className="flex items-center gap-2">
                <Bot className="h-4 w-4" />
                {isProcessingAI ? 'Processing with AI...' : 'Process with AI'}
              </Button>
              <Button onClick={() => setShowCreateForm(true)} className="flex items-center gap-2">
                <Plus className="h-4 w-4" />
                Add Data
              </Button>
            </div>
          </div>
        </div>

        {showCreateForm && (
          <div className="mb-8 bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">Add Meeting Data</h2>
            <form onSubmit={handleCreateSubmit} className="space-y-4">
              <div>
                <Label htmlFor="data-type">Data Type *</Label>
                <Select value={createForm.data_type} onValueChange={(value) => setCreateForm({ ...createForm, data_type: value })}>
                  <SelectTrigger>
                    <SelectValue placeholder="Select data type..." />
                  </SelectTrigger>
                  <SelectContent>
                    {MEETING_DATA_TYPES.map((type) => (
                      <SelectItem key={type.value} value={type.value}>
                        {type.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div>
                <Label htmlFor="content">Content *</Label>
                <Textarea
                  id="content"
                  value={createForm.content}
                  onChange={(e) => setCreateForm({ ...createForm, content: e.target.value })}
                  placeholder="Enter the meeting data content..."
                  rows={6}
                  required
                />
              </div>

              <div className="flex gap-3">
                <Button type="submit" disabled={isCreating}>
                  {isCreating ? 'Creating...' : 'Add Data'}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => {
                    setShowCreateForm(false);
                    setCreateForm({ data_type: '', content: '' });
                  }}
                >
                  Cancel
                </Button>
              </div>
            </form>
          </div>
        )}

        {meetingData.length === 0 ? (
          <div className="bg-white rounded-lg shadow p-8 text-center">
            <FileText className="h-12 w-12 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-gray-900 mb-2">No meeting data yet</h3>
            <p className="text-gray-600 mb-4">
              Start by adding meeting summaries, notes, or analysis data
            </p>
            <Button onClick={() => setShowCreateForm(true)} className="flex items-center gap-2">
              <Plus className="h-4 w-4" />
              Add First Data Entry
            </Button>
          </div>
        ) : (
          <div className="space-y-4">
            {meetingData.map((data) => (
              <div key={data.id} className="bg-white rounded-lg shadow">
                <div className="p-6">
                  <div className="flex items-start justify-between mb-4">
                    <div className="flex items-center gap-3">
                      <span className={`px-3 py-1 rounded-full text-xs font-medium ${getDataTypeColor(data.data_type)}`}>
                        {getDataTypeLabel(data.data_type)}
                      </span>
                      <div className="flex items-center text-sm text-gray-500">
                        <Clock className="h-4 w-4 mr-1" />
                        {formatDateTime(data.created_at)}
                      </div>
                    </div>
                    <div className="flex gap-2">
                      {editingData?.id === data.id ? (
                        <>
                          <Button
                            size="sm"
                            onClick={() => handleSaveEdit(data.id, editingData.content)}
                            disabled={isSaving}
                          >
                            <Save className="h-4 w-4 mr-1" />
                            {isSaving ? 'Saving...' : 'Save'}
                          </Button>
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => setEditingData(null)}
                          >
                            Cancel
                          </Button>
                        </>
                      ) : (
                        <>
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => setEditingData({ id: data.id, content: data.content })}
                          >
                            Edit
                          </Button>
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => handleDeleteData(data.id, getDataTypeLabel(data.data_type))}
                            className="text-red-600 hover:text-red-700"
                          >
                            <Trash2 className="h-4 w-4" />
                          </Button>
                        </>
                      )}
                    </div>
                  </div>

                  {editingData?.id === data.id ? (
                    <Textarea
                      value={editingData.content}
                      onChange={(e) => setEditingData({ ...editingData, content: e.target.value })}
                      rows={6}
                      className="w-full"
                    />
                  ) : (
                    <div className="prose max-w-none">
                      <pre className="whitespace-pre-wrap text-sm text-gray-700 font-sans">
                        {data.content}
                      </pre>
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}