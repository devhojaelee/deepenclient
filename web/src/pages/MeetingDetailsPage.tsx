import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { toast } from 'react-hot-toast';
import Navigation from '../components/Navigation';
import Breadcrumb from '../components/Breadcrumb';
import { Button } from '../components/ui/button';
import { Textarea } from '../components/ui/textarea';
import { MeetingAPI, MeetingDataAPI, ClientAPI, type Meeting, type MeetingData, type Client } from '../lib/api';
import { ArrowLeft, Calendar, Clock, FileText, Bot } from 'lucide-react';

export default function MeetingDetailsPage() {
  const { meetingId } = useParams<{ meetingId: string }>();
  const navigate = useNavigate();

  const [meeting, setMeeting] = useState<Meeting | null>(null);
  const [client, setClient] = useState<Client | null>(null);
  const [meetingData, setMeetingData] = useState<MeetingData | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isProcessingAI, setIsProcessingAI] = useState(false);
  const [newLogContent, setNewLogContent] = useState('');
  const [isAddingLog, setIsAddingLog] = useState(false);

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
        MeetingAPI.get(parseInt(meetingId)),
        MeetingDataAPI.get(parseInt(meetingId))
      ]);

      setMeeting(meetingResponse);
      setMeetingData(dataResponse);

      // Load client data for breadcrumb
      if (meetingResponse.client_id) {
        try {
          const clientResponse = await ClientAPI.get(meetingResponse.client_id);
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

  const handleAddLog = async () => {
    if (!meetingId || !newLogContent.trim()) {
      toast.error('Log content cannot be empty');
      return;
    }

    setIsAddingLog(true);
    try {
      await MeetingDataAPI.addLog(parseInt(meetingId), newLogContent.trim());
      toast.success('Log added successfully');
      setNewLogContent('');
      loadMeetingData();
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Failed to add log');
    } finally {
      setIsAddingLog(false);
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
            </div>
          </div>
        </div>

        {/* Meeting Logs */}
        <div className="mb-6 bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Meeting Logs ({meetingData?.logs_count || 0})</h2>

          {meetingData && meetingData.meeting_logs && meetingData.meeting_logs.length > 0 ? (
            <div className="space-y-3 mb-4">
              {meetingData.meeting_logs.map((log) => (
                <div key={log.id} className="border-l-4 border-indigo-500 pl-4 py-2">
                  <div className="flex items-center justify-between">
                    <p className="text-sm text-gray-700">{log.content}</p>
                    <span className="text-xs text-gray-500">{formatDateTime(log.timestamp)}</span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-gray-500 mb-4">No logs yet</p>
          )}

          {/* Add New Log */}
          <div className="border-t pt-4">
            <Textarea
              value={newLogContent}
              onChange={(e) => setNewLogContent(e.target.value)}
              placeholder="Add a new meeting log..."
              rows={3}
              className="mb-2"
            />
            <Button onClick={handleAddLog} disabled={isAddingLog}>
              {isAddingLog ? 'Adding...' : 'Add Log'}
            </Button>
          </div>
        </div>

        {/* Meeting Summary */}
        {meetingData?.meeting_summary && (
          <div className="mb-6 bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">Meeting Summary</h2>
            <div className="prose max-w-none">
              <pre className="whitespace-pre-wrap text-sm text-gray-700 font-sans">
                {meetingData.meeting_summary}
              </pre>
            </div>
          </div>
        )}

        {/* Strategic Questions */}
        {meetingData?.strategic_questions && meetingData.strategic_questions.length > 0 && (
          <div className="mb-6 bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">Strategic Questions</h2>
            <ul className="list-disc list-inside space-y-2">
              {meetingData.strategic_questions.map((question, index) => (
                <li key={index} className="text-gray-700">{question}</li>
              ))}
            </ul>
          </div>
        )}

        {/* Captured Context */}
        {meetingData?.captured_context && Object.keys(meetingData.captured_context).length > 0 && (
          <div className="mb-6 bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">Captured Context</h2>
            <div className="prose max-w-none">
              <pre className="whitespace-pre-wrap text-sm text-gray-700 font-sans">
                {JSON.stringify(meetingData.captured_context, null, 2)}
              </pre>
            </div>
          </div>
        )}

        {/* Empty State */}
        {(!meetingData || (meetingData.logs_count === 0 && !meetingData.meeting_summary)) && (
          <div className="bg-white rounded-lg shadow p-8 text-center">
            <FileText className="h-12 w-12 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-gray-900 mb-2">No meeting data yet</h3>
            <p className="text-gray-600 mb-4">
              Start by adding meeting logs above or process with AI to generate analysis
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
