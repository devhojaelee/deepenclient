'use client'

import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { 
  Search, 
  Users, 
  TrendingUp, 
  Plus,
  LogOut,
  Building,
  ArrowLeft,
  RefreshCw,
  Calendar,
  Send
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import { CompanyCard } from '@/components/CompanyCard'
import { AnalysisLoading } from '@/components/AnalysisLoading'
import axios from 'axios'

interface User {
  id: number
  username: string
  full_name: string
  email: string
}

interface Company {
  id: number
  company_name: string
  industry: string
  updated_at: string
  sales_insight?: string
  narrative_report?: string
  industry_summary?: string
  financial_summary?: string
  industry_report?: {
    industry_classification?: string
    business_model?: string
    competitive_landscape?: string
    recent_strategic_moves?: string
    summary?: string
  }
  financial_report?: {
    financial_health_summary?: string
    revenue_signal?: string
    investment_signal?: string
    major_investors?: string[]
  }
  hr_report?: {
    organization_size?: any
    key_hiring_areas?: string[]
    leadership_focus?: string
    organizational_change_signal?: string
  }
}

interface Customer {
  id: number
  customer_name: string
  company_name: string
  status: string
  updated_at: string
}

interface MeetingLog {
  id: number
  customer_name: string
  company_name: string
  meeting_date: string
  meeting_type: string
  sentiment_score?: number
}

export default function Dashboard() {
  const [user, setUser] = useState<User | null>(null)
  const [companies, setCompanies] = useState<Company[]>([])
  const [customers, setCustomers] = useState<Customer[]>([])
  const [recentMeetings, setRecentMeetings] = useState<MeetingLog[]>([])
  const [loading, setLoading] = useState(true)
  
  // 새 분석 관련 상태
  const [newCompanyName, setNewCompanyName] = useState('')
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [analysisProgress, setAnalysisProgress] = useState(0)
  const [currentAnalysisStep, setCurrentAnalysisStep] = useState('')
  
  const router = useRouter()

  useEffect(() => {
    checkAuth()
    loadDashboardData()
  }, [])

  const checkAuth = () => {
    const token = localStorage.getItem('clientscan_token')
    const userData = localStorage.getItem('clientscan_user')
    
    if (!token || !userData) {
      router.push('/login')
      return
    }

    try {
      setUser(JSON.parse(userData))
    } catch (e) {
      router.push('/login')
    }
  }

  const loadDashboardData = async () => {
    try {
      const token = localStorage.getItem('clientscan_token')
      if (!token) return

      // Load companies, customers, and recent meetings
      const [companiesRes, customersRes, meetingsRes] = await Promise.all([
        axios.get('/api/companies', { headers: { Authorization: `Bearer ${token}` }}),
        axios.get('/api/customers', { headers: { Authorization: `Bearer ${token}` }}),
        axios.get('/api/meetings', { headers: { Authorization: `Bearer ${token}` }})
      ])

      setCompanies(companiesRes.data.companies || [])
      setCustomers(customersRes.data.customers || [])
      setRecentMeetings(meetingsRes.data.meetings || [])
    } catch (error) {
      console.error('Failed to load dashboard data:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleLogout = () => {
    localStorage.removeItem('clientscan_token')
    localStorage.removeItem('clientscan_user')
    router.push('/login')
  }

  const handleNewAnalysis = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newCompanyName.trim() || isAnalyzing) return

    setIsAnalyzing(true)
    setAnalysisProgress(0)
    setCurrentAnalysisStep('데이터 수집 중...')

    try {
      const token = localStorage.getItem('clientscan_token')
      if (!token) {
        router.push('/login')
        return
      }

      // Simulate progress updates
      const progressInterval = setInterval(() => {
        setAnalysisProgress(prev => {
          if (prev >= 90) {
            clearInterval(progressInterval)
            return prev
          }
          const newProgress = prev + Math.random() * 10
          
          if (newProgress > 20 && newProgress <= 40) {
            setCurrentAnalysisStep('산업 분석 중...')
          } else if (newProgress > 40 && newProgress <= 60) {
            setCurrentAnalysisStep('HR 정보 분석 중...')
          } else if (newProgress > 60 && newProgress <= 80) {
            setCurrentAnalysisStep('재무 분석 중...')
          } else if (newProgress > 80) {
            setCurrentAnalysisStep('종합 전략 수립 중...')
          }
          
          return newProgress
        })
      }, 500)

      const response = await axios.post('/api/research', {
        companyName: newCompanyName.trim()
      }, {
        headers: { Authorization: `Bearer ${token}` }
      })

      clearInterval(progressInterval)
      setAnalysisProgress(100)
      setCurrentAnalysisStep('분석 완료!')

      // Wait a moment for the user to see completion
      await new Promise(resolve => setTimeout(resolve, 1000))

      if (response.data.success) {
        // Reload dashboard data to show the new company
        await loadDashboardData()
        setNewCompanyName('')
        
        if (response.data.companyId) {
          // Show success message and redirect after a moment
          setTimeout(() => {
            router.push(`/company/${response.data.companyId}`)
          }, 500)
        } else {
          // Show success message without redirect
          alert('분석이 완료되었습니다! 회사 목록에서 확인해주세요.')
        }
      } else {
        alert('분석 중 오류가 발생했습니다. 다시 시도해주세요.')
      }

    } catch (error) {
      console.error('Analysis failed:', error)
      // Still try to reload dashboard in case analysis completed but response failed
      try {
        await loadDashboardData()
        setNewCompanyName('')
        alert('분석이 완료되었을 수 있습니다. 회사 목록을 확인해주세요.')
      } catch (reloadError) {
        alert('분석 중 오류가 발생했습니다. 페이지를 새로고침 후 다시 시도해주세요.')
      }
    } finally {
      setIsAnalyzing(false)
      setAnalysisProgress(0)
      setCurrentAnalysisStep('')
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-accent mx-auto mb-4"></div>
          <p className="text-muted-foreground">대시보드를 로딩 중...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Analysis Loading Modal */}
      <AnalysisLoading 
        isVisible={isAnalyzing}
        progress={analysisProgress}
        currentStep={currentAnalysisStep}
      />

      {/* Header */}
      <header className="bg-white border-b border-border sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-4">
              <Button variant="ghost" size="sm" onClick={() => router.push('/')}>
                <ArrowLeft className="w-4 h-4 mr-2" />
                홈으로
              </Button>
              <div className="flex items-center space-x-2">
                <div className="w-8 h-8 bg-primary rounded-lg flex items-center justify-center">
                  <TrendingUp className="w-5 h-5 text-primary-foreground" />
                </div>
                <div>
                  <h1 className="text-lg font-semibold text-primary">ClientScan 대시보드</h1>
                  <p className="text-sm text-muted-foreground">환영합니다, {user?.full_name || '사용자'}님</p>
                </div>
              </div>
            </div>
            <div className="flex items-center space-x-2">
              <Button variant="outline" size="sm" onClick={loadDashboardData}>
                <RefreshCw className="w-4 h-4 mr-2" />
                새로고침
              </Button>
              <Button variant="ghost" size="sm" onClick={handleLogout}>
                <LogOut className="w-4 h-4 mr-2" />
                로그아웃
              </Button>
            </div>
          </div>
        </div>
      </header>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        <div className="space-y-6">
          {/* Summary Stats */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <Card className="bg-gradient-to-r from-blue-500 to-blue-600 text-white border-0">
              <CardContent className="p-4">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-blue-100 text-sm">분석한 회사</p>
                    <p className="text-2xl font-semibold">{companies.length}</p>
                  </div>
                  <Building className="w-8 h-8 text-blue-200" />
                </div>
              </CardContent>
            </Card>
            
            <Card className="bg-gradient-to-r from-green-500 to-green-600 text-white border-0">
              <CardContent className="p-4">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-green-100 text-sm">고객 수</p>
                    <p className="text-2xl font-semibold">{customers.length}</p>
                  </div>
                  <Users className="w-8 h-8 text-green-200" />
                </div>
              </CardContent>
            </Card>
            
            <Card className="bg-gradient-to-r from-orange-500 to-orange-600 text-white border-0">
              <CardContent className="p-4">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-orange-100 text-sm">이번 달 분석</p>
                    <p className="text-2xl font-semibold">{companies.filter(c => 
                      new Date(c.updated_at) > new Date(Date.now() - 30 * 24 * 60 * 60 * 1000)
                    ).length}</p>
                  </div>
                  <TrendingUp className="w-8 h-8 text-orange-200" />
                </div>
              </CardContent>
            </Card>
            
            <Card className="bg-gradient-to-r from-purple-500 to-purple-600 text-white border-0">
              <CardContent className="p-4">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-purple-100 text-sm">미팅 로그</p>
                    <p className="text-2xl font-semibold">{recentMeetings.length}</p>
                  </div>
                  <Calendar className="w-8 h-8 text-purple-200" />
                </div>
              </CardContent>
            </Card>
          </div>

          {/* New Analysis Form */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center space-x-2">
                <Plus className="w-5 h-5 text-accent" />
                <span>새 회사 분석</span>
              </CardTitle>
              <p className="text-sm text-muted-foreground">
                분석하고 싶은 회사 이름을 입력하고 AI 에이전트 분석을 시작하세요
              </p>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleNewAnalysis} className="flex space-x-4">
                <div className="flex-1">
                  <Input
                    placeholder="회사 이름을 입력하세요 (예: 삼성전자, Apple, Microsoft)"
                    value={newCompanyName}
                    onChange={(e) => setNewCompanyName(e.target.value)}
                    disabled={isAnalyzing}
                    className="text-base"
                  />
                </div>
                <Button 
                  type="submit" 
                  disabled={!newCompanyName.trim() || isAnalyzing}
                  className="px-6"
                >
                  <Search className="w-4 h-4 mr-2" />
                  분석 시작
                </Button>
              </form>
            </CardContent>
          </Card>

          {/* Companies List with Analyst Insights */}
          <div>
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-xl font-semibold text-foreground">분석된 회사 목록</h2>
              <Badge variant="secondary" className="text-sm">
                총 {companies.length}개 회사
              </Badge>
            </div>
            
            {companies.length === 0 ? (
              <Card>
                <CardContent className="p-12 text-center">
                  <Building className="w-12 h-12 text-muted-foreground mx-auto mb-4" />
                  <h3 className="text-lg font-semibold text-muted-foreground mb-2">
                    아직 분석된 회사가 없습니다
                  </h3>
                  <p className="text-sm text-muted-foreground">
                    위의 입력창에서 회사 이름을 입력하고 분석을 시작해보세요
                  </p>
                </CardContent>
              </Card>
            ) : (
              <div className="space-y-6">
                {companies.map((company) => (
                  <Card key={company.id} className="hover:shadow-lg transition-shadow cursor-pointer"
                    onClick={() => router.push(`/company/${company.id}`)}>
                    <CardHeader className="pb-4">
                      <div className="flex items-center justify-between">
                        <div>
                          <CardTitle className="text-lg">{company.company_name}</CardTitle>
                          <Badge variant="outline" className="mt-1">{company.industry}</Badge>
                        </div>
                        <div className="text-right">
                          <p className="text-sm text-muted-foreground">
                            {new Date(company.updated_at).toLocaleDateString('ko-KR')}
                          </p>
                        </div>
                      </div>
                    </CardHeader>
                    <CardContent className="space-y-6">
                      {/* Industry Analyst Section */}
                      {company.industry_report && (
                        <div className="bg-gradient-to-r from-blue-50 to-indigo-50 p-4 rounded-lg border-l-4 border-blue-500">
                          <h4 className="font-semibold text-blue-900 mb-2 flex items-center">
                            🏭 산업 분석가 (Industry Analyst)
                          </h4>
                          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm text-blue-800">
                            {company.industry_report.industry_classification && (
                              <div>
                                <span className="font-medium">산업 분류:</span>
                                <p className="text-xs mt-1">{company.industry_report.industry_classification}</p>
                              </div>
                            )}
                            {company.industry_report.business_model && (
                              <div>
                                <span className="font-medium">비즈니스 모델:</span>
                                <p className="text-xs mt-1">{company.industry_report.business_model}</p>
                              </div>
                            )}
                            {company.industry_report.competitive_landscape && (
                              <div>
                                <span className="font-medium">경쟁 환경:</span>
                                <p className="text-xs mt-1">{company.industry_report.competitive_landscape}</p>
                              </div>
                            )}
                            {company.industry_report.recent_strategic_moves && (
                              <div>
                                <span className="font-medium">최근 전략적 움직임:</span>
                                <p className="text-xs mt-1">{company.industry_report.recent_strategic_moves}</p>
                              </div>
                            )}
                          </div>
                        </div>
                      )}

                      {/* Financial Analyst Section */}
                      {company.financial_report && (
                        <div className="bg-gradient-to-r from-green-50 to-emerald-50 p-4 rounded-lg border-l-4 border-green-500">
                          <h4 className="font-semibold text-green-900 mb-2 flex items-center">
                            💰 재무 분석가 (Financial Analyst)
                          </h4>
                          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm text-green-800">
                            {company.financial_report.financial_health_summary && (
                              <div>
                                <span className="font-medium">재무 건전성:</span>
                                <p className="text-xs mt-1">{company.financial_report.financial_health_summary}</p>
                              </div>
                            )}
                            {company.financial_report.revenue_signal && (
                              <div>
                                <span className="font-medium">매출 신호:</span>
                                <p className="text-xs mt-1">{company.financial_report.revenue_signal}</p>
                              </div>
                            )}
                            {company.financial_report.investment_signal && (
                              <div>
                                <span className="font-medium">투자 신호:</span>
                                <p className="text-xs mt-1">{company.financial_report.investment_signal}</p>
                              </div>
                            )}
                            {company.financial_report.major_investors && company.financial_report.major_investors.length > 0 && (
                              <div>
                                <span className="font-medium">주요 투자자:</span>
                                <p className="text-xs mt-1">{company.financial_report.major_investors.join(', ')}</p>
                              </div>
                            )}
                          </div>
                        </div>
                      )}

                      {/* HR Analyst Section */}
                      {company.hr_report && (
                        <div className="bg-gradient-to-r from-purple-50 to-violet-50 p-4 rounded-lg border-l-4 border-purple-500">
                          <h4 className="font-semibold text-purple-900 mb-2 flex items-center">
                            👥 HR 분석가 (HR Analyst)
                          </h4>
                          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm text-purple-800">
                            {company.hr_report.organization_size && (
                              <div>
                                <span className="font-medium">조직 규모:</span>
                                <p className="text-xs mt-1">{company.hr_report.organization_size}</p>
                              </div>
                            )}
                            {company.hr_report.key_hiring_areas && company.hr_report.key_hiring_areas.length > 0 && (
                              <div>
                                <span className="font-medium">주요 채용 분야:</span>
                                <p className="text-xs mt-1">{company.hr_report.key_hiring_areas.join(', ')}</p>
                              </div>
                            )}
                            {company.hr_report.leadership_focus && (
                              <div>
                                <span className="font-medium">리더십 포커스:</span>
                                <p className="text-xs mt-1">{company.hr_report.leadership_focus}</p>
                              </div>
                            )}
                            {company.hr_report.organizational_change_signal && (
                              <div>
                                <span className="font-medium">조직 변화 신호:</span>
                                <p className="text-xs mt-1">{company.hr_report.organizational_change_signal}</p>
                              </div>
                            )}
                          </div>
                        </div>
                      )}

                      {/* View Details Button */}
                      <div className="pt-2 border-t">
                        <Button 
                          variant="outline" 
                          size="sm" 
                          className="w-full"
                          onClick={(e) => {
                            e.stopPropagation();
                            router.push(`/company/${company.id}`);
                          }}
                        >
                          상세 분석 보기
                        </Button>
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}