'use client'

import { useState, useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { Search, TrendingUp, Users, DollarSign, Clock, ArrowRight } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent } from '@/components/ui/card'
import axios from 'axios'

interface ResearchResult {
  companyName: string
  salesReport: string
  narrativeReport: string
  intermediateSteps: string[]
  rawOutput: string
}

export default function Home() {
  const [companyName, setCompanyName] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<ResearchResult | null>(null)
  const [error, setError] = useState('')
  const router = useRouter()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!companyName.trim()) return

    setLoading(true)
    setError('')
    setResult(null)

    try {
      const response = await axios.post('/api/research', { 
        companyName: companyName.trim() 
      })
      setResult(response.data)
    } catch (err: any) {
      setError(err.response?.data?.error || 'An error occurred while processing your request')
      console.error('Research error:', err)
    } finally {
      setLoading(false)
    }
  }

  const features = [
    {
      icon: TrendingUp,
      title: '산업 분석',
      description: '업계 동향 및 경쟁사 현황을 파악합니다'
    },
    {
      icon: DollarSign,
      title: '재무 분석',
      description: '재무 상태 및 성장 가능성을 분석합니다'
    },
    {
      icon: Users,
      title: 'HR 분석',
      description: '조직 구조 및 핵심 인력을 파악합니다'
    },
    {
      icon: Clock,
      title: '실시간 리포트',
      description: '1분 내 최신 분석 결과를 제공합니다'
    }
  ];

  // Check if user is authenticated (client-side only to avoid hydration mismatch)
  const [isAuthenticated, setIsAuthenticated] = useState(false)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    const token = localStorage.getItem('clientscan_token')
    setIsAuthenticated(!!token)
    setIsLoading(false)
  }, [])

  if (result) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50">
        <div className="container mx-auto px-4 py-8 max-w-6xl">
          {/* Header with Back Button */}
          <div className="mb-8">
            <Button 
              variant="ghost" 
              onClick={() => setResult(null)}
              className="mb-4"
            >
              <ArrowRight className="w-4 h-4 mr-2 rotate-180" />
              새 검색
            </Button>
            <div className="text-center">
              <div className="flex items-center justify-center space-x-2 mb-4">
                <div className="w-8 h-8 bg-primary rounded-lg flex items-center justify-center">
                  <TrendingUp className="w-5 h-5 text-primary-foreground" />
                </div>
                <span className="text-xl font-semibold text-primary">ClientScan</span>
              </div>
              <h1 className="text-3xl font-bold text-primary mb-2">
                {result.companyName} 분석 결과
              </h1>
            </div>
          </div>

          {/* Results Cards */}
          <div className="space-y-6">
            {/* Intermediate Steps */}
            {result.intermediateSteps.length > 0 && (
              <Card className="border-border hover:shadow-lg transition-shadow">
                <CardContent className="p-6">
                  <h3 className="text-lg font-semibold text-primary mb-4">
                    분석 프로세스
                  </h3>
                  <div className="space-y-2">
                    {result.intermediateSteps.map((step, index) => (
                      <div key={index} className="flex items-start space-x-3">
                        <div className="w-2 h-2 bg-accent rounded-full mt-2 flex-shrink-0" />
                        <p className="text-sm text-muted-foreground">{step}</p>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            )}

            {/* Sales Strategy Report */}
            {result.salesReport && (
              <Card className="border-border hover:shadow-lg transition-shadow">
                <CardContent className="p-6">
                  <h3 className="text-lg font-semibold text-primary mb-4">
                    영업 전략 보고서 (빠른 브리핑)
                  </h3>
                  <div className="prose max-w-none">
                    <pre className="whitespace-pre-wrap text-muted-foreground leading-relaxed text-sm">
                      {result.salesReport}
                    </pre>
                  </div>
                </CardContent>
              </Card>
            )}

            {/* Comprehensive Narrative Report */}
            {result.narrativeReport && (
              <Card className="border-border hover:shadow-lg transition-shadow">
                <CardContent className="p-6">
                  <h3 className="text-lg font-semibold text-primary mb-4">
                    종합 분석 보고서 (상세 분석)
                  </h3>
                  <div className="prose max-w-none">
                    <pre className="whitespace-pre-wrap text-muted-foreground leading-relaxed text-sm">
                      {result.narrativeReport}
                    </pre>
                  </div>
                </CardContent>
              </Card>
            )}
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50">
      {/* Header */}
      <header className="bg-white border-b border-border">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-2">
              <div className="w-8 h-8 bg-primary rounded-lg flex items-center justify-center">
                <TrendingUp className="w-5 h-5 text-primary-foreground" />
              </div>
              <span className="text-xl font-semibold text-primary">ClientScan</span>
            </div>
            <div className="hidden sm:flex items-center space-x-4">
              <span className="text-sm text-muted-foreground">AI 기반 고객 분석</span>
              {!isLoading && (
                isAuthenticated ? (
                  <Button 
                    variant="outline" 
                    size="sm"
                    onClick={() => router.push('/dashboard')}
                  >
                    대시보드
                  </Button>
                ) : (
                  <Button 
                    variant="outline" 
                    size="sm"
                    onClick={() => router.push('/login')}
                  >
                    로그인
                  </Button>
                )
              )}
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        {/* Hero Section */}
        <div className="text-center mb-16">
          <h1 className="text-4xl sm:text-5xl mb-6 text-primary">
            AI가 분석하는<br />
            <span className="text-accent">스마트한 고객 분석</span>
          </h1>
          <p className="text-lg text-muted-foreground mb-8 max-w-2xl mx-auto">
            세일즈 엔지니어를 위한 AI 기반 고객 분석 플랫폼. 
            회사명만 입력하면 1분 내 핵심 인사이트를 얻으실 수 있습니다.
          </p>

          {/* Search Form */}
          <form onSubmit={handleSubmit} className="max-w-2xl mx-auto mb-12">
            <div className="relative">
              <div className="absolute inset-y-0 left-0 pl-4 flex items-center pointer-events-none">
                <Search className="h-5 w-5 text-muted-foreground" />
              </div>
              <Input
                type="text"
                placeholder="분석할 회사명을 입력하세요 (예: 삼성전자, Apple, Microsoft)"
                value={companyName}
                onChange={(e) => setCompanyName(e.target.value)}
                className="pl-12 pr-4 py-6 text-lg border-2 border-border focus:border-accent"
                disabled={loading}
              />
              <Button 
                type="submit"
                disabled={!companyName.trim() || loading}
                className="absolute right-2 top-2 h-12 px-6 bg-accent hover:bg-accent/90"
              >
                {loading ? (
                  <div className="flex items-center space-x-2">
                    <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                    <span>분석중...</span>
                  </div>
                ) : (
                  <div className="flex items-center space-x-2">
                    <span>분석 시작</span>
                    <ArrowRight className="w-4 h-4" />
                  </div>
                )}
              </Button>
            </div>
          </form>

          <p className="text-sm text-muted-foreground mb-8">
            ✨ 무료 체험 3회 제공 · 🔒 안전한 데이터 처리
          </p>
        </div>

        {/* Error Message */}
        {error && (
          <Card className="border-destructive bg-red-50 mb-8">
            <CardContent className="p-6">
              <div className="flex items-center space-x-2">
                <div className="text-destructive font-medium">오류</div>
              </div>
              <p className="text-destructive mt-1">{error}</p>
            </CardContent>
          </Card>
        )}

        {/* Features */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
          {features.map((feature, index) => {
            const Icon = feature.icon;
            return (
              <Card key={index} className="border-border hover:shadow-lg transition-shadow">
                <CardContent className="p-6 text-center">
                  <div className="w-12 h-12 bg-accent/10 rounded-lg flex items-center justify-center mx-auto mb-4">
                    <Icon className="w-6 h-6 text-accent" />
                  </div>
                  <h3 className="mb-2 text-primary">{feature.title}</h3>
                  <p className="text-sm text-muted-foreground">{feature.description}</p>
                </CardContent>
              </Card>
            );
          })}
        </div>

        {/* Sample Companies */}
        <div className="text-center mt-16">
          <p className="text-sm text-muted-foreground mb-4">인기 검색 회사</p>
          <div className="flex flex-wrap justify-center gap-2">
            {['삼성전자', 'LG전자', '현대자동차', 'SK하이닉스', 'NAVER', '카카오'].map((name) => (
              <Button
                key={name}
                variant="outline"
                size="sm"
                onClick={() => setCompanyName(name)}
                className="hover:bg-accent hover:text-accent-foreground hover:border-accent"
              >
                {name}
              </Button>
            ))}
          </div>
        </div>
      </main>
    </div>
  )
}