'use client'

import { useState, useEffect } from 'react'
import { useRouter, useParams } from 'next/navigation'
import { 
  ArrowLeft,
  Building,
  User,
  Phone,
  Mail,
  MapPin,
  Calendar,
  Plus,
  Search,
  FileText,
  TrendingUp,
  MessageSquare,
  AlertCircle
} from 'lucide-react'
import axios from 'axios'

interface Customer {
  id: number
  customer_name: string
  company_name: string
  title: string
  email: string
  phone: string
  address: string
  notes: string
  status: string
  created_at: string
}

interface CompanyResearch {
  id: number
  industry: string
  keywords: string[]
  industry_summary: string
  revenue_growth: string
  funding_info: string
  financial_summary: string
  employee_count: number
  hiring_roles: string[]
  hiring_status: string
  sales_insight: string
  narrative_report: string
  updated_at: string
}

interface MeetingLog {
  id: number
  meeting_date: string
  meeting_type: string
  attendees: string
  meeting_content: string
  ai_analysis: any
  sentiment_score: number
  created_at: string
}

export default function CustomerDetailPage() {
  const [customer, setCustomer] = useState<Customer | null>(null)
  const [companyResearch, setCompanyResearch] = useState<CompanyResearch | null>(null)
  const [meetingLogs, setMeetingLogs] = useState<MeetingLog[]>([])
  const [loading, setLoading] = useState(true)
  const [researchLoading, setResearchLoading] = useState(false)
  const [activeTab, setActiveTab] = useState('overview')
  const [showNewMeeting, setShowNewMeeting] = useState(false)
  
  const router = useRouter()
  const params = useParams()
  const customerId = params.id as string

  const [newMeeting, setNewMeeting] = useState({
    meeting_date: new Date().toISOString().split('T')[0],
    meeting_type: 'meeting',
    attendees: '',
    meeting_content: ''
  })

  useEffect(() => {
    loadCustomerData()
  }, [customerId])

  const loadCustomerData = async () => {
    try {
      const token = localStorage.getItem('clientscan_token')
      if (!token) {
        router.push('/login')
        return
      }

      // Load customer details, company research, and meeting logs
      const [customerRes, researchRes, meetingsRes] = await Promise.all([
        axios.get(`/api/customers/${customerId}`, { 
          headers: { Authorization: `Bearer ${token}` }
        }),
        axios.get(`/api/customers/${customerId}/research`, { 
          headers: { Authorization: `Bearer ${token}` }
        }).catch(() => ({ data: { research: null } })),
        axios.get(`/api/customers/${customerId}/meetings`, { 
          headers: { Authorization: `Bearer ${token}` }
        })
      ])

      setCustomer(customerRes.data.customer)
      setCompanyResearch(researchRes.data.research)
      setMeetingLogs(meetingsRes.data.meetings || [])
      
      // Set attendees default to customer name
      setNewMeeting(prev => ({
        ...prev,
        attendees: customerRes.data.customer?.customer_name || ''
      }))

    } catch (error) {
      console.error('Failed to load customer data:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleResearchCompany = async () => {
    if (!customer?.company_name) return
    
    setResearchLoading(true)
    try {
      const token = localStorage.getItem('clientscan_token')
      const response = await axios.post('/api/research', {
        companyName: customer.company_name,
        customerId: customerId
      }, {
        headers: { Authorization: `Bearer ${token}` }
      })

      if (response.data.success) {
        await loadCustomerData() // Reload to get updated research
        setActiveTab('research')
      }
    } catch (error) {
      console.error('Research failed:', error)
    } finally {
      setResearchLoading(false)
    }
  }

  const handleSubmitMeeting = async () => {
    try {
      const token = localStorage.getItem('clientscan_token')
      
      const response = await axios.post('/api/meetings', {
        customer_id: customerId,
        ...newMeeting,
        // Include research context for analysis
        company_research: companyResearch,
        previous_meetings: meetingLogs
      }, {
        headers: { Authorization: `Bearer ${token}` }
      })

      if (response.data.success) {
        await loadCustomerData() // Reload to get updated meetings
        setShowNewMeeting(false)
        setNewMeeting({
          meeting_date: new Date().toISOString().split('T')[0],
          meeting_type: 'meeting',
          attendees: customer?.customer_name || '',
          meeting_content: ''
        })
        setActiveTab('meetings')
      }
    } catch (error) {
      console.error('Failed to create meeting:', error)
    }
  }

  const isFirstMeeting = meetingLogs.length === 0
  const hasResearch = companyResearch !== null

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-indigo-600 mx-auto mb-4"></div>
          <p className="text-gray-600">Loading customer data...</p>
        </div>
      </div>
    )
  }

  if (!customer) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <AlertCircle className="h-12 w-12 text-red-400 mx-auto mb-4" />
          <p className="text-gray-600">Customer not found</p>
          <button 
            onClick={() => router.push('/dashboard')}
            className="mt-4 text-indigo-600 hover:text-indigo-500"
          >
            Back to Dashboard
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200">
        <div className="px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-4">
              <button
                onClick={() => router.push('/dashboard')}
                className="text-gray-600 hover:text-gray-800"
              >
                <ArrowLeft className="h-5 w-5" />
              </button>
              <div>
                <h1 className="text-2xl font-bold text-gray-800">{customer.customer_name}</h1>
                <p className="text-gray-600">{customer.company_name} • {customer.title}</p>
              </div>
            </div>
            <div className="flex items-center space-x-3">
              {/* Research Button - Show for first meeting or to refresh */}
              {(!hasResearch || isFirstMeeting) && (
                <button
                  onClick={handleResearchCompany}
                  disabled={researchLoading || !customer.company_name}
                  className="bg-blue-600 text-white px-4 py-2 rounded-md hover:bg-blue-700 disabled:opacity-50 flex items-center gap-2"
                >
                  {researchLoading ? (
                    <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></div>
                  ) : (
                    <Search className="h-4 w-4" />
                  )}
                  {isFirstMeeting ? 'Research Company' : 'Refresh Research'}
                </button>
              )}
              
              {/* New Meeting Button */}
              <button
                onClick={() => setShowNewMeeting(true)}
                className="bg-indigo-600 text-white px-4 py-2 rounded-md hover:bg-indigo-700 flex items-center gap-2"
              >
                <Plus className="h-4 w-4" />
                {isFirstMeeting ? 'First Meeting' : 'New Meeting'}
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Navigation Tabs */}
      <div className="bg-white border-b border-gray-200">
        <div className="px-6">
          <div className="flex space-x-8">
            {['overview', 'research', 'meetings'].map((tab) => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={`py-3 px-1 border-b-2 font-medium text-sm capitalize ${
                  activeTab === tab
                    ? 'border-indigo-500 text-indigo-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700'
                }`}
              >
                {tab === 'overview' && <User className="h-4 w-4 inline mr-2" />}
                {tab === 'research' && <Building className="h-4 w-4 inline mr-2" />}
                {tab === 'meetings' && <MessageSquare className="h-4 w-4 inline mr-2" />}
                {tab}
                {tab === 'meetings' && meetingLogs.length > 0 && (
                  <span className="ml-2 bg-indigo-100 text-indigo-600 text-xs px-2 py-0.5 rounded-full">
                    {meetingLogs.length}
                  </span>
                )}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="px-6 py-8">
        {/* Workflow Status */}
        <div className="bg-white rounded-lg shadow p-6 mb-8">
          <h2 className="text-lg font-semibold mb-4">Customer Journey Status</h2>
          <div className="flex items-center space-x-6">
            <div className={`flex items-center space-x-2 ${hasResearch ? 'text-green-600' : 'text-gray-400'}`}>
              <div className={`w-3 h-3 rounded-full ${hasResearch ? 'bg-green-500' : 'bg-gray-300'}`}></div>
              <span>Company Research</span>
            </div>
            <div className="w-8 h-0.5 bg-gray-200"></div>
            <div className={`flex items-center space-x-2 ${meetingLogs.length > 0 ? 'text-green-600' : 'text-gray-400'}`}>
              <div className={`w-3 h-3 rounded-full ${meetingLogs.length > 0 ? 'bg-green-500' : 'bg-gray-300'}`}></div>
              <span>First Meeting</span>
            </div>
            <div className="w-8 h-0.5 bg-gray-200"></div>
            <div className={`flex items-center space-x-2 ${meetingLogs.length > 1 ? 'text-green-600' : 'text-gray-400'}`}>
              <div className={`w-3 h-3 rounded-full ${meetingLogs.length > 1 ? 'bg-green-500' : 'bg-gray-300'}`}></div>
              <span>Follow-up Meetings</span>
            </div>
          </div>
          
          {/* Next Steps */}
          <div className="mt-4 p-4 bg-blue-50 rounded-lg">
            <h3 className="font-medium text-blue-900 mb-2">Next Steps:</h3>
            <p className="text-blue-800 text-sm">
              {!hasResearch ? 
                "Research the customer's company to gather intelligence before your first meeting." :
                !meetingLogs.length ?
                "Create your first meeting log to start building the relationship history." :
                "Continue adding meeting logs to build comprehensive customer insights."
              }
            </p>
          </div>
        </div>

        {/* Tab Content */}
        {activeTab === 'overview' && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            {/* Customer Info */}
            <div className="bg-white rounded-lg shadow p-6">
              <h2 className="text-lg font-semibold mb-4">Customer Information</h2>
              <div className="space-y-4">
                <div className="flex items-center space-x-3">
                  <User className="h-5 w-5 text-gray-400" />
                  <div>
                    <p className="font-medium">{customer.customer_name}</p>
                    <p className="text-sm text-gray-600">{customer.title}</p>
                  </div>
                </div>
                <div className="flex items-center space-x-3">
                  <Building className="h-5 w-5 text-gray-400" />
                  <p>{customer.company_name}</p>
                </div>
                {customer.email && (
                  <div className="flex items-center space-x-3">
                    <Mail className="h-5 w-5 text-gray-400" />
                    <p>{customer.email}</p>
                  </div>
                )}
                {customer.phone && (
                  <div className="flex items-center space-x-3">
                    <Phone className="h-5 w-5 text-gray-400" />
                    <p>{customer.phone}</p>
                  </div>
                )}
                {customer.address && (
                  <div className="flex items-center space-x-3">
                    <MapPin className="h-5 w-5 text-gray-400" />
                    <p>{customer.address}</p>
                  </div>
                )}
              </div>
              
              {customer.notes && (
                <div className="mt-6 pt-6 border-t border-gray-200">
                  <h3 className="font-medium mb-2">Notes</h3>
                  <p className="text-gray-600 text-sm">{customer.notes}</p>
                </div>
              )}
            </div>

            {/* Quick Stats */}
            <div className="bg-white rounded-lg shadow p-6">
              <h2 className="text-lg font-semibold mb-4">Relationship Stats</h2>
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <span className="text-gray-600">Total Meetings</span>
                  <span className="font-semibold">{meetingLogs.length}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-gray-600">Company Research</span>
                  <span className={`px-2 py-1 rounded text-xs ${hasResearch ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'}`}>
                    {hasResearch ? 'Complete' : 'Pending'}
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-gray-600">Customer Since</span>
                  <span className="font-semibold">
                    {new Date(customer.created_at).toLocaleDateString()}
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-gray-600">Status</span>
                  <span className={`px-2 py-1 rounded text-xs capitalize ${
                    customer.status === 'active' ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-800'
                  }`}>
                    {customer.status}
                  </span>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Research Tab */}
        {activeTab === 'research' && (
          <div className="bg-white rounded-lg shadow p-6">
            {companyResearch ? (
              <div>
                <div className="flex items-center justify-between mb-6">
                  <h2 className="text-lg font-semibold">Company Research: {customer.company_name}</h2>
                  <button
                    onClick={handleResearchCompany}
                    disabled={researchLoading}
                    className="text-indigo-600 hover:text-indigo-500 text-sm flex items-center gap-2"
                  >
                    {researchLoading ? (
                      <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-indigo-600"></div>
                    ) : (
                      <Search className="h-4 w-4" />
                    )}
                    Refresh Research
                  </button>
                </div>
                
                {/* Research Content - You can expand this based on your research data structure */}
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  <div>
                    <h3 className="font-medium mb-2">Industry Information</h3>
                    <p className="text-sm text-gray-600 mb-4">{companyResearch.industry_summary}</p>
                    
                    <h3 className="font-medium mb-2">Keywords</h3>
                    <div className="flex flex-wrap gap-2 mb-4">
                      {companyResearch.keywords?.map((keyword, idx) => (
                        <span key={idx} className="px-2 py-1 bg-blue-100 text-blue-800 text-xs rounded">
                          {keyword}
                        </span>
                      ))}
                    </div>
                  </div>
                  
                  <div>
                    <h3 className="font-medium mb-2">Financial Information</h3>
                    <p className="text-sm text-gray-600 mb-4">{companyResearch.financial_summary}</p>
                    
                    <h3 className="font-medium mb-2">HR Information</h3>
                    <p className="text-sm text-gray-600">{companyResearch.hiring_status}</p>
                  </div>
                </div>
                
                {companyResearch.sales_insight && (
                  <div className="mt-6 pt-6 border-t border-gray-200">
                    <h3 className="font-medium mb-2">Sales Strategy</h3>
                    <div className="bg-green-50 p-4 rounded-lg">
                      <pre className="text-sm text-green-800 whitespace-pre-wrap">
                        {companyResearch.sales_insight}
                      </pre>
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="text-center py-12">
                <Building className="h-16 w-16 text-gray-300 mx-auto mb-4" />
                <h3 className="text-lg font-medium text-gray-800 mb-2">No Company Research Yet</h3>
                <p className="text-gray-600 mb-6">
                  Research {customer.company_name} to get AI-powered insights before your first meeting.
                </p>
                <button
                  onClick={handleResearchCompany}
                  disabled={researchLoading || !customer.company_name}
                  className="bg-indigo-600 text-white px-6 py-3 rounded-md hover:bg-indigo-700 disabled:opacity-50 flex items-center gap-2 mx-auto"
                >
                  {researchLoading ? (
                    <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-white"></div>
                  ) : (
                    <Search className="h-5 w-5" />
                  )}
                  Start Company Research
                </button>
              </div>
            )}
          </div>
        )}

        {/* Meetings Tab */}
        {activeTab === 'meetings' && (
          <div className="bg-white rounded-lg shadow p-6">
            <div className="flex items-center justify-between mb-6">
              <h2 className="text-lg font-semibold">Meeting History</h2>
              <button
                onClick={() => setShowNewMeeting(true)}
                className="bg-indigo-600 text-white px-4 py-2 rounded-md hover:bg-indigo-700 flex items-center gap-2"
              >
                <Plus className="h-4 w-4" />
                New Meeting
              </button>
            </div>
            
            {meetingLogs.length > 0 ? (
              <div className="space-y-6">
                {meetingLogs.map((meeting, index) => (
                  <div key={meeting.id} className="border border-gray-200 rounded-lg p-6">
                    <div className="flex items-center justify-between mb-4">
                      <div>
                        <h3 className="font-medium">
                          {index === 0 ? '🎯 First Meeting' : `📅 Meeting #${index + 1}`}
                        </h3>
                        <p className="text-sm text-gray-600">
                          {new Date(meeting.meeting_date).toLocaleDateString()} • {meeting.meeting_type}
                        </p>
                      </div>
                      {meeting.sentiment_score !== undefined && (
                        <div className="flex items-center gap-2">
                          <div className={`w-3 h-3 rounded-full ${
                            meeting.sentiment_score > 0.3 ? 'bg-green-400' :
                            meeting.sentiment_score < -0.3 ? 'bg-red-400' : 'bg-yellow-400'
                          }`}></div>
                          <span className="text-sm text-gray-600">
                            {meeting.sentiment_score > 0.3 ? 'Positive' :
                             meeting.sentiment_score < -0.3 ? 'Negative' : 'Neutral'}
                          </span>
                        </div>
                      )}
                    </div>
                    
                    <div className="mb-4">
                      <h4 className="font-medium text-sm mb-2">Meeting Content</h4>
                      <p className="text-sm text-gray-600 bg-gray-50 p-3 rounded">
                        {meeting.meeting_content.substring(0, 200)}...
                      </p>
                    </div>
                    
                    {meeting.ai_analysis && (
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
                        <div>
                          <h5 className="font-medium mb-1">Key Topics</h5>
                          <div className="flex flex-wrap gap-1">
                            {meeting.ai_analysis.key_topics?.slice(0, 3).map((topic: string, idx: number) => (
                              <span key={idx} className="px-2 py-1 bg-blue-100 text-blue-800 text-xs rounded">
                                {topic}
                              </span>
                            ))}
                          </div>
                        </div>
                        <div>
                          <h5 className="font-medium mb-1">Next Steps</h5>
                          <div className="flex flex-wrap gap-1">
                            {meeting.ai_analysis.action_items?.slice(0, 2).map((action: string, idx: number) => (
                              <span key={idx} className="px-2 py-1 bg-green-100 text-green-800 text-xs rounded">
                                {action}
                              </span>
                            ))}
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-12">
                <MessageSquare className="h-16 w-16 text-gray-300 mx-auto mb-4" />
                <h3 className="text-lg font-medium text-gray-800 mb-2">No Meetings Yet</h3>
                <p className="text-gray-600 mb-6">
                  Start building your relationship history by adding your first meeting.
                </p>
                <button
                  onClick={() => setShowNewMeeting(true)}
                  className="bg-indigo-600 text-white px-6 py-3 rounded-md hover:bg-indigo-700 flex items-center gap-2 mx-auto"
                >
                  <Plus className="h-5 w-5" />
                  Add First Meeting
                </button>
              </div>
            )}
          </div>
        )}
      </div>

      {/* New Meeting Modal */}
      {showNewMeeting && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-lg p-6 w-full max-w-2xl max-h-90vh overflow-y-auto">
            <div className="flex items-center justify-between mb-6">
              <h2 className="text-lg font-semibold">
                {isFirstMeeting ? '🎯 First Meeting with ' + customer.customer_name : '📅 New Meeting Log'}
              </h2>
              <button
                onClick={() => setShowNewMeeting(false)}
                className="text-gray-400 hover:text-gray-600"
              >
                ✕
              </button>
            </div>
            
            {/* Meeting Form */}
            <div className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium mb-1">Meeting Date</label>
                  <input
                    type="date"
                    value={newMeeting.meeting_date}
                    onChange={(e) => setNewMeeting(prev => ({...prev, meeting_date: e.target.value}))}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Meeting Type</label>
                  <select
                    value={newMeeting.meeting_type}
                    onChange={(e) => setNewMeeting(prev => ({...prev, meeting_type: e.target.value}))}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
                  >
                    <option value="meeting">In-Person Meeting</option>
                    <option value="call">Phone Call</option>
                    <option value="video">Video Call</option>
                    <option value="email">Email</option>
                    <option value="demo">Product Demo</option>
                    <option value="presentation">Presentation</option>
                  </select>
                </div>
              </div>
              
              <div>
                <label className="block text-sm font-medium mb-1">Attendees</label>
                <input
                  type="text"
                  value={newMeeting.attendees}
                  onChange={(e) => setNewMeeting(prev => ({...prev, attendees: e.target.value}))}
                  placeholder="e.g., John Smith, Sarah Johnson"
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
                />
              </div>
              
              <div>
                <label className="block text-sm font-medium mb-1">Meeting Content</label>
                <textarea
                  value={newMeeting.meeting_content}
                  onChange={(e) => setNewMeeting(prev => ({...prev, meeting_content: e.target.value}))}
                  placeholder={`Enter detailed meeting notes. ${isFirstMeeting ? 'This will be analyzed along with the company research to provide comprehensive insights.' : 'This will be analyzed with your previous meeting history and company research for contextual insights.'}`}
                  rows={8}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
                />
                <p className="text-sm text-gray-600 mt-1">
                  💡 {isFirstMeeting ? 
                    'AI will analyze this with company research data to identify opportunities and next steps.' :
                    `AI will analyze this with ${meetingLogs.length} previous meeting(s) and company research for trend analysis.`
                  }
                </p>
              </div>
              
              {/* Action Buttons */}
              <div className="flex items-center justify-end space-x-3 pt-4 border-t">
                <button
                  onClick={() => setShowNewMeeting(false)}
                  className="px-4 py-2 text-gray-600 border border-gray-300 rounded-md hover:bg-gray-50"
                >
                  Cancel
                </button>
                <button
                  onClick={handleSubmitMeeting}
                  disabled={!newMeeting.meeting_content.trim()}
                  className="px-6 py-2 bg-indigo-600 text-white rounded-md hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {isFirstMeeting ? 'Create First Meeting' : 'Add Meeting Log'}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}