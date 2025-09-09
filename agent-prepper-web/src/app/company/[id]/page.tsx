'use client'

import { useState, useEffect } from 'react'
import { useRouter, useParams } from 'next/navigation'
import { 
  TrendingUp, 
  ArrowLeft,
  RefreshCw,
  Download,
  DollarSign,
  Users,
  Building,
  LogOut
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { LineChart, Line, BarChart, Bar, PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts'
import axios from 'axios'

interface User {
  id: number
  username: string
  full_name: string
  email: string
}

interface DashboardData {
  company: {
    id: number
    company_name: string
    industry: string
    industry_summary: string
    financial_summary: string
    employee_count: number
    hiring_status: string
    sales_insight: string
    narrative_report: string
    updated_at: string
  }
  charts: {
    revenue: Array<{ year: string; revenue: number; profit: number }>
    industryComparison: Array<{ name: string; value: number }>
    employees: Array<{ department: string; employees: number; color: string }>
  }
  insights: {
    strengths: string[]
    opportunities: string[]
    risks: string[]
    financial_health: {
      debt_ratio: string
      current_ratio: string
      roe: string
      credit_rating: string
    }
    hr_metrics: {
      avg_tenure: string
      rd_investment: string
      key_talent: string
      culture: string
    }
  }
}

export default function CompanyDashboard() {
  const router = useRouter()
  const params = useParams()
  const companyId = params.id as string
  
  const [user, setUser] = useState<User | null>(null)
  const [dashboardData, setDashboardData] = useState<DashboardData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    checkAuth()
    loadCompanyData()
  }, [companyId])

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

  const loadCompanyData = async () => {
    try {
      const token = localStorage.getItem('clientscan_token')
      if (!token) {
        router.push('/login')
        return
      }

      const response = await axios.get(`/api/company/${companyId}`, {
        headers: { Authorization: `Bearer ${token}` }
      })

      setDashboardData(response.data.data)
    } catch (error: any) {
      console.error('Failed to load company data:', error)
      if (error.response?.status === 401) {
        router.push('/login')
      } else if (error.response?.status === 404) {
        setError('회사 정보를 찾을 수 없습니다.')
      } else {
        setError('데이터를 불러오는 중 오류가 발생했습니다.')
      }
    } finally {
      setLoading(false)
    }
  }

  const handleLogout = () => {
    localStorage.removeItem('clientscan_token')
    localStorage.removeItem('clientscan_user')
    router.push('/login')
  }

  const goBackToDashboard = () => {
    router.push('/dashboard')
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-accent mx-auto mb-4"></div>
          <p className="text-muted-foreground">회사 분석 데이터를 로딩 중...</p>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center">
        <div className="text-center">
          <p className="text-red-500 mb-4">{error}</p>
          <Button onClick={goBackToDashboard}>
            <ArrowLeft className="w-4 h-4 mr-2" />
            대시보드로 돌아가기
          </Button>
        </div>
      </div>
    )
  }

  if (!dashboardData) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center">
        <div className="text-center">
          <p className="text-muted-foreground mb-4">데이터를 찾을 수 없습니다.</p>
          <Button onClick={goBackToDashboard}>
            <ArrowLeft className="w-4 h-4 mr-2" />
            대시보드로 돌아가기
          </Button>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Header */}
      <header className="bg-white border-b border-border sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-4">
              <Button variant="ghost" size="sm" onClick={goBackToDashboard}>
                <ArrowLeft className="w-4 h-4 mr-2" />
                회사 목록으로
              </Button>
              <div className="flex items-center space-x-2">
                <div className="w-8 h-8 bg-primary rounded-lg flex items-center justify-center">
                  <Building className="w-5 h-5 text-primary-foreground" />
                </div>
                <div>
                  <h1 className="text-lg font-semibold text-primary">{dashboardData.company.company_name}</h1>
                  <p className="text-sm text-muted-foreground">{dashboardData.company.industry}</p>
                </div>
              </div>
            </div>
            <div className="flex items-center space-x-2">
              <Button variant="outline" size="sm" onClick={loadCompanyData}>
                <RefreshCw className="w-4 h-4 mr-2" />
                새로고침
              </Button>
              <Button variant="outline" size="sm">
                <Download className="w-4 h-4 mr-2" />
                보고서 다운로드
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
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
          {/* Main Content */}
          <div className="lg:col-span-4 space-y-6">
            {/* Executive Summary */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center space-x-2">
                  <TrendingUp className="w-5 h-5 text-accent" />
                  <span>Executive Summary</span>
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="bg-gradient-to-r from-slate-50 to-blue-50 p-6 rounded-lg border-l-4 border-accent">
                  <div className="text-foreground leading-7 text-base whitespace-pre-wrap break-words">
                    {dashboardData.company.narrative_report?.replace(/^#{1,6}\s*/gm, '').split('\n').map((paragraph, index) => {
                      if (paragraph.trim() === '') return <br key={index} />;
                      return (
                        <p key={index} className="mb-4 first:mt-0 last:mb-0 text-slate-700 font-medium">
                          {paragraph}
                        </p>
                      );
                    })}
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* 산업 분석 */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center space-x-2">
                  <TrendingUp className="w-5 h-5 text-accent" />
                  <span>산업 분석</span>
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  <div>
                    <h4 className="mb-4">업계 경쟁력 비교</h4>
                    <ResponsiveContainer width="100%" height={200}>
                      <BarChart data={dashboardData.charts.industryComparison}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="name" />
                        <YAxis />
                        <Tooltip />
                        <Bar dataKey="value" fill="#ff6b35" />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                  <div>
                    <h4 className="mb-4">주요 인사이트</h4>
                    <div className="space-y-3">
                      {dashboardData.insights.strengths.map((strength, index) => (
                        <div key={`strength-${index}`} className="flex items-start space-x-3">
                          <Badge variant="outline" className="mt-1">강점</Badge>
                          <p className="text-sm">{strength}</p>
                        </div>
                      ))}
                      {dashboardData.insights.opportunities.map((opportunity, index) => (
                        <div key={`opportunity-${index}`} className="flex items-start space-x-3">
                          <Badge variant="outline" className="mt-1 border-orange-200 text-orange-600">기회</Badge>
                          <p className="text-sm">{opportunity}</p>
                        </div>
                      ))}
                      {dashboardData.insights.risks.map((risk, index) => (
                        <div key={`risk-${index}`} className="flex items-start space-x-3">
                          <Badge variant="outline" className="mt-1 border-red-200 text-red-600">위험</Badge>
                          <p className="text-sm">{risk}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* 재무 분석 */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center space-x-2">
                  <DollarSign className="w-5 h-5 text-accent" />
                  <span>재무 분석</span>
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  <div>
                    <h4 className="mb-4">매출 및 수익 추이 (조원)</h4>
                    <ResponsiveContainer width="100%" height={200}>
                      <LineChart data={dashboardData.charts.revenue}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="year" />
                        <YAxis />
                        <Tooltip />
                        <Legend />
                        <Line type="monotone" dataKey="revenue" stroke="#16213e" strokeWidth={2} name="매출" />
                        <Line type="monotone" dataKey="profit" stroke="#ff6b35" strokeWidth={2} name="순이익" />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                  <div>
                    <h4 className="mb-4">재무 건전성</h4>
                    <div className="space-y-4">
                      <div className="flex justify-between items-center">
                        <span className="text-sm">부채비율</span>
                        <Badge variant="outline" className="border-green-200 text-green-600">양호 ({dashboardData.insights.financial_health.debt_ratio})</Badge>
                      </div>
                      <div className="flex justify-between items-center">
                        <span className="text-sm">유동비율</span>
                        <Badge variant="outline" className="border-green-200 text-green-600">우수 ({dashboardData.insights.financial_health.current_ratio})</Badge>
                      </div>
                      <div className="flex justify-between items-center">
                        <span className="text-sm">ROE</span>
                        <Badge variant="outline" className="border-blue-200 text-blue-600">{dashboardData.insights.financial_health.roe}</Badge>
                      </div>
                      <div className="flex justify-between items-center">
                        <span className="text-sm">신용등급</span>
                        <Badge variant="outline" className="border-green-200 text-green-600">{dashboardData.insights.financial_health.credit_rating}</Badge>
                      </div>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* HR 분석 */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center space-x-2">
                  <Users className="w-5 h-5 text-accent" />
                  <span>HR 분석</span>
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  <div>
                    <h4 className="mb-4">부문별 인력 현황</h4>
                    <ResponsiveContainer width="100%" height={200}>
                      <PieChart>
                        <Pie
                          data={dashboardData.charts.employees}
                          cx="50%"
                          cy="50%"
                          labelLine={false}
                          label={({department, employees}) => `${department}: ${employees.toLocaleString()}`}
                          outerRadius={80}
                          fill="#8884d8"
                          dataKey="employees"
                        >
                          {dashboardData.charts.employees.map((entry, index) => (
                            <Cell key={`cell-${index}`} fill={entry.color} />
                          ))}
                        </Pie>
                        <Tooltip formatter={(value: any) => value.toLocaleString()} />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                  <div>
                    <h4 className="mb-4">조직 특성</h4>
                    <div className="space-y-3">
                      <div>
                        <span className="text-sm font-medium">평균 근속연수</span>
                        <p className="text-lg">{dashboardData.insights.hr_metrics.avg_tenure}</p>
                      </div>
                      <div>
                        <span className="text-sm font-medium">R&D 투자 비중</span>
                        <p className="text-lg">{dashboardData.insights.hr_metrics.rd_investment}</p>
                      </div>
                      <div>
                        <span className="text-sm font-medium">핵심 인재</span>
                        <p className="text-sm text-muted-foreground">{dashboardData.insights.hr_metrics.key_talent}</p>
                      </div>
                      <div>
                        <span className="text-sm font-medium">조직문화</span>
                        <p className="text-sm text-muted-foreground">{dashboardData.insights.hr_metrics.culture}</p>
                      </div>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* Sales Strategy */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center space-x-2">
                  <TrendingUp className="w-5 h-5 text-accent" />
                  <span>영업 전략 권고사항</span>
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="bg-gradient-to-r from-green-50 to-emerald-50 p-6 rounded-lg border-l-4 border-green-500">
                  <div className="text-foreground leading-7 text-base whitespace-pre-wrap break-words">
                    {dashboardData.company.sales_insight?.replace(/^#{1,6}\s*/gm, '').split('\n').map((paragraph, index) => {
                      if (paragraph.trim() === '') return <br key={index} />;
                      return (
                        <p key={index} className="mb-4 first:mt-0 last:mb-0 text-slate-700 font-medium">
                          {paragraph}
                        </p>
                      );
                    })}
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </div>
  )
}