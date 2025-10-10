import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { toast } from 'react-hot-toast';
import { useAuth } from '../components/ProtectedRoute';
import Breadcrumb from '../components/Breadcrumb';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Skeleton } from '../components/ui/skeleton';
import { ClientAPI, type Client, handleAPIError, withRetry } from '../lib/api';
import { Plus, Building2, Calendar, Users } from 'lucide-react';

export default function ClientsPage() {
  const [clients, setClients] = useState<Client[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [createForm, setCreateForm] = useState({
    name: '',
    industry: '',
    description: '',
    website: '',
    location: '',
  });
  const [isCreating, setIsCreating] = useState(false);
  const [withResearch, setWithResearch] = useState(false);

  const { user: _user } = useAuth();

  useEffect(() => {
    loadClients();
  }, []);

  const loadClients = async () => {
    try {
      setIsLoading(true);
      const clientsData = await withRetry(() => ClientAPI.getAll(), 2);
      setClients(clientsData);
    } catch (error) {
      const errorMessage = handleAPIError(error, 'loading clients');
      toast.error(errorMessage);
    } finally {
      setIsLoading(false);
    }
  };

  const handleCreateSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!createForm.name.trim()) {
      toast.error('Client name is required');
      return;
    }

    setIsCreating(true);

    try {
      const clientData = {
        name: createForm.name.trim(),
        industry: createForm.industry.trim() || undefined,
        description: createForm.description.trim() || undefined,
        website: createForm.website.trim() || undefined,
        location: createForm.location.trim() || undefined,
      };

      if (withResearch) {
        await withRetry(() => ClientAPI.createWithResearch(clientData), 1);
        toast.success('AI 리서치와 함께 클라이언트가 성공적으로 생성되었습니다');
      } else {
        await withRetry(() => ClientAPI.create(clientData), 1);
        toast.success('클라이언트가 성공적으로 생성되었습니다');
      }

      setCreateForm({ name: '', industry: '', description: '', website: '', location: '' });
      setShowCreateForm(false);
      setWithResearch(false);
      loadClients();
    } catch (error) {
      const errorMessage = handleAPIError(error, 'creating client');
      toast.error(errorMessage);
    } finally {
      setIsCreating(false);
    }
  };

  const handleDeleteClient = async (clientId: number, clientName: string) => {
    if (!confirm(`Are you sure you want to delete "${clientName}"? This will also delete all associated meetings.`)) {
      return;
    }

    try {
      await withRetry(() => ClientAPI.delete(clientId), 1);
      toast.success('클라이언트가 성공적으로 삭제되었습니다');
      loadClients();
    } catch (error) {
      const errorMessage = handleAPIError(error, 'deleting client');
      toast.error(errorMessage);
    }
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gray-50">
        <div className="max-w-7xl mx-auto py-8 px-4 sm:px-6 lg:px-8">
          <Breadcrumb items={[{ label: 'Clients', current: true }]} />
          <div className="mb-8">
            <div className="flex items-center justify-between">
              <div>
                <Skeleton className="h-8 w-48 mb-2" />
                <Skeleton className="h-5 w-80" />
              </div>
              <Skeleton className="h-10 w-28" />
            </div>
          </div>

          <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
            {[...Array(6)].map((_, i) => (
              <div key={i} className="bg-white rounded-lg shadow p-6">
                <div className="flex items-start justify-between mb-4">
                  <div className="flex items-center">
                    <Skeleton className="h-8 w-8 rounded mr-3" />
                    <div>
                      <Skeleton className="h-5 w-32 mb-1" />
                      <Skeleton className="h-4 w-20" />
                    </div>
                  </div>
                </div>
                <Skeleton className="h-4 w-full mb-2" />
                <Skeleton className="h-4 w-3/4 mb-4" />
                <div className="flex items-center justify-between">
                  <Skeleton className="h-4 w-24" />
                  <div className="flex gap-2">
                    <Skeleton className="h-8 w-24" />
                    <Skeleton className="h-8 w-16" />
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-7xl mx-auto py-8 px-4 sm:px-6 lg:px-8">
        <Breadcrumb items={[{ label: 'Clients', current: true }]} />
        <div className="mb-8">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Clients</h1>
              <p className="mt-2 text-gray-600">
                Manage your client companies and their meeting data
              </p>
            </div>
            <Button onClick={() => setShowCreateForm(true)} className="flex items-center gap-2">
              <Plus className="h-4 w-4" />
              Add Client
            </Button>
          </div>
        </div>

        {showCreateForm && (
          <div className="mb-8 bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">Create New Client</h2>
            <form onSubmit={handleCreateSubmit} className="space-y-4">
              <div>
                <Label htmlFor="client-name">Client Name *</Label>
                <Input
                  id="client-name"
                  type="text"
                  value={createForm.name}
                  onChange={(e) => setCreateForm({ ...createForm, name: e.target.value })}
                  placeholder="Enter client company name"
                  required
                />
              </div>

              <div>
                <Label htmlFor="client-industry">Industry</Label>
                <Input
                  id="client-industry"
                  type="text"
                  value={createForm.industry}
                  onChange={(e) => setCreateForm({ ...createForm, industry: e.target.value })}
                  placeholder="e.g., Technology, Healthcare, Manufacturing"
                />
              </div>

              <div>
                <Label htmlFor="client-website">Website</Label>
                <Input
                  id="client-website"
                  type="url"
                  value={createForm.website}
                  onChange={(e) => setCreateForm({ ...createForm, website: e.target.value })}
                  placeholder="https://company.com"
                />
              </div>

              <div>
                <Label htmlFor="client-location">Location</Label>
                <Input
                  id="client-location"
                  type="text"
                  value={createForm.location}
                  onChange={(e) => setCreateForm({ ...createForm, location: e.target.value })}
                  placeholder="e.g., Seoul, South Korea"
                />
              </div>

              <div>
                <Label htmlFor="client-description">Description</Label>
                <Input
                  id="client-description"
                  type="text"
                  value={createForm.description}
                  onChange={(e) => setCreateForm({ ...createForm, description: e.target.value })}
                  placeholder="Brief description or notes about the client"
                />
              </div>

              <div className="flex items-center space-x-2 pt-2">
                <input
                  type="checkbox"
                  id="with-research"
                  checked={withResearch}
                  onChange={(e) => setWithResearch(e.target.checked)}
                  className="rounded border-gray-300"
                />
                <Label htmlFor="with-research" className="text-sm font-medium">
                  🔬 Run AI Prospect Research (Phase 1)
                </Label>
              </div>
              {withResearch && (
                <div className="bg-blue-50 p-3 rounded-lg">
                  <p className="text-sm text-blue-800">
                    ✨ AI will automatically research this company using web data to provide industry insights, business model analysis, and competitive intelligence.
                  </p>
                </div>
              )}

              <div className="flex gap-3">
                <Button type="submit" disabled={isCreating}>
                  {isCreating ? (withResearch ? 'Creating with AI Research...' : 'Creating...') : (withResearch ? 'Create Client with AI Research' : 'Create Client')}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => {
                    setShowCreateForm(false);
                    setCreateForm({ name: '', industry: '', description: '', website: '', location: '' });
                    setWithResearch(false);
                  }}
                >
                  Cancel
                </Button>
              </div>
            </form>
          </div>
        )}

        {clients.length === 0 ? (
          <div className="bg-white rounded-lg shadow p-8 text-center">
            <Building2 className="h-12 w-12 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-gray-900 mb-2">No clients yet</h3>
            <p className="text-gray-600 mb-4">
              Get started by adding your first client company
            </p>
            <Button onClick={() => setShowCreateForm(true)} className="flex items-center gap-2">
              <Plus className="h-4 w-4" />
              Add Your First Client
            </Button>
          </div>
        ) : (
          <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
            {clients.map((client) => (
              <div key={client.id} className="bg-white rounded-lg shadow hover:shadow-md transition-shadow">
                <div className="p-6">
                  {/* Header with company icon and name */}
                  <div className="flex items-center mb-4">
                    <div className="w-12 h-12 bg-indigo-100 rounded-lg flex items-center justify-center mr-4">
                      <Building2 className="h-6 w-6 text-indigo-600" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <h3 className="text-lg font-semibold text-gray-900 truncate">{client.name}</h3>
                      {client.industry && (
                        <p className="text-sm text-gray-600 truncate">{client.industry}</p>
                      )}
                    </div>
                  </div>

                  {/* Description */}
                  {client.description && (
                    <p className="text-gray-600 text-sm mb-4 line-clamp-3">
                      {client.description}
                    </p>
                  )}

                  {/* Creation date */}
                  <div className="flex items-center text-sm text-gray-500 mb-4">
                    <Calendar className="h-4 w-4 mr-2" />
                    Created {new Date(client.created_at).toLocaleDateString()}
                  </div>

                  {/* Footer with meetings count and actions */}
                  <div className="flex items-center justify-between pt-4 border-t border-gray-100">
                    <div className="flex items-center text-sm text-gray-500">
                      <Users className="h-4 w-4 mr-2" />
                      <span className="font-medium">{client.meeting_count || 0}</span>
                      <span className="ml-1">meetings</span>
                    </div>
                    <div className="flex gap-2">
                      <Link to={`/clients/${client.id}/meetings`}>
                        <Button variant="outline" size="sm" className="text-xs">
                          View Meetings
                        </Button>
                      </Link>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => handleDeleteClient(client.id, client.name)}
                        className="text-red-600 hover:text-red-700 hover:bg-red-50 text-xs"
                      >
                        Delete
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