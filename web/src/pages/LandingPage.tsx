import { Building, MessageSquare, ArrowRight, Zap, Target, Brain, Users, LogIn, UserPlus } from 'lucide-react';
import { Link } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import AuthService from '@/lib/auth';

export default function LandingPage() {
  const isAuthenticated = AuthService.isAuthenticated();

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50">
      {/* Navigation */}
      <nav className="container mx-auto px-4 py-6">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center">
              <Building className="h-5 w-5 text-white" />
            </div>
            <span className="text-xl font-bold text-gray-900">DeepenClient</span>
          </div>
          <div className="flex items-center gap-3">
            {isAuthenticated ? (
              <>
                <Button variant="outline" asChild>
                  <Link to="/dashboard">Dashboard</Link>
                </Button>
                <Button onClick={async () => await AuthService.logout()}>
                  Logout
                </Button>
              </>
            ) : (
              <>
                <Button variant="outline" asChild>
                  <Link to="/login" className="flex items-center gap-2">
                    <LogIn className="h-4 w-4" />
                    Login
                  </Link>
                </Button>
                <Button asChild>
                  <Link to="/register" className="flex items-center gap-2">
                    <UserPlus className="h-4 w-4" />
                    Sign Up
                  </Link>
                </Button>
              </>
            )}
          </div>
        </div>
      </nav>

      {/* Hero Section */}
      <div className="container mx-auto px-4 py-12 lg:py-20">
        <div className="text-center max-w-4xl mx-auto">
          <Badge variant="outline" className="mb-4 text-sm px-3 py-1">
            🚀 AI-Powered Sales Intelligence Platform
          </Badge>
          <h1 className="text-4xl md:text-6xl font-bold text-gray-900 mb-6 leading-tight">
            <span className="text-blue-600">DeepenClient</span>
            <br />
            Fill your tech gap fast with AI
          </h1>
          <p className="text-xl text-gray-600 mb-8 leading-relaxed max-w-2xl mx-auto">
            AI 영업 엔지니어링 플랫폼으로 회사 조사부터 미팅 분석까지,
            기술적 전문성이 부족한 영업팀을 위한 종합 솔루션입니다.
          </p>

          {/* CTA Buttons */}
          <div className="flex flex-col sm:flex-row gap-4 justify-center mb-16">
            {isAuthenticated ? (
              <>
                <Button size="lg" asChild className="bg-blue-600 hover:bg-blue-700 text-white px-8 py-3">
                  <Link to="/dashboard" className="flex items-center gap-2">
                    <Building className="h-5 w-5" />
                    Dashboard 로 이동
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </Button>
                <Button size="lg" variant="outline" asChild className="px-8 py-3">
                  <Link to="/clients" className="flex items-center gap-2">
                    <MessageSquare className="h-5 w-5" />
                    클라이언트 관리
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </Button>
              </>
            ) : (
              <>
                <Button size="lg" asChild className="bg-blue-600 hover:bg-blue-700 text-white px-8 py-3">
                  <Link to="/register" className="flex items-center gap-2">
                    <UserPlus className="h-5 w-5" />
                    회원가입하고 시작하기
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </Button>
                <Button size="lg" variant="outline" asChild className="px-8 py-3">
                  <Link to="/login" className="flex items-center gap-2">
                    <LogIn className="h-5 w-5" />
                    기존 계정으로 로그인
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </Button>
              </>
            )}
          </div>
        </div>

        {/* Features Grid */}
        <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6 max-w-6xl mx-auto">
          <Card className="border-0 shadow-lg hover:shadow-xl transition-shadow duration-300 bg-white/80 backdrop-blur-sm">
            <CardHeader className="text-center pb-4">
              <div className="w-12 h-12 bg-blue-100 rounded-lg flex items-center justify-center mx-auto mb-4">
                <Building className="h-6 w-6 text-blue-600" />
              </div>
              <CardTitle className="text-lg">Phase 1: 회사 조사</CardTitle>
            </CardHeader>
            <CardContent className="text-center">
              <p className="text-gray-600 text-sm leading-relaxed">
                DuckDuckGo API를 활용한 멀티 에이전트 시스템으로 잠재고객의 산업, 비즈니스 모델, 경쟁사를 종합 분석
              </p>
            </CardContent>
          </Card>

          <Card className="border-0 shadow-lg hover:shadow-xl transition-shadow duration-300 bg-white/80 backdrop-blur-sm">
            <CardHeader className="text-center pb-4">
              <div className="w-12 h-12 bg-green-100 rounded-lg flex items-center justify-center mx-auto mb-4">
                <MessageSquare className="h-6 w-6 text-green-600" />
              </div>
              <CardTitle className="text-lg">Phase 2: 미팅 분석</CardTitle>
            </CardHeader>
            <CardContent className="text-center">
              <p className="text-gray-600 text-sm leading-relaxed">
                실시간 미팅 로그 분석으로 기술적 요구사항 파악과 전략적 질문 생성을 통한 미팅 품질 향상
              </p>
            </CardContent>
          </Card>

          <Card className="border-0 shadow-lg hover:shadow-xl transition-shadow duration-300 bg-white/80 backdrop-blur-sm">
            <CardHeader className="text-center pb-4">
              <div className="w-12 h-12 bg-purple-100 rounded-lg flex items-center justify-center mx-auto mb-4">
                <Zap className="h-6 w-6 text-purple-600" />
              </div>
              <CardTitle className="text-lg">AI 기반 분석</CardTitle>
            </CardHeader>
            <CardContent className="text-center">
              <p className="text-gray-600 text-sm leading-relaxed">
                GPT-5 모델을 활용한 지능형 분석으로 복잡한 기술적 맥락을 이해하고 실용적인 인사이트 제공
              </p>
            </CardContent>
          </Card>

          <Card className="border-0 shadow-lg hover:shadow-xl transition-shadow duration-300 bg-white/80 backdrop-blur-sm">
            <CardHeader className="text-center pb-4">
              <div className="w-12 h-12 bg-orange-100 rounded-lg flex items-center justify-center mx-auto mb-4">
                <Target className="h-6 w-6 text-orange-600" />
              </div>
              <CardTitle className="text-lg">전략적 질문</CardTitle>
            </CardHeader>
            <CardContent className="text-center">
              <p className="text-gray-600 text-sm leading-relaxed">
                미팅 내용을 바탕으로 고객의 pain point를 파악하고 기술적 해결책 도출을 위한 맞춤형 질문 생성
              </p>
            </CardContent>
          </Card>
        </div>

        {/* Workflow Section */}
        <div className="mt-20 max-w-4xl mx-auto">
          <h2 className="text-3xl font-bold text-center text-gray-900 mb-12">
            간단한 3단계 워크플로우
          </h2>

          <div className="grid md:grid-cols-3 gap-8">
            <div className="text-center">
              <div className="w-16 h-16 bg-blue-600 rounded-full flex items-center justify-center mx-auto mb-4">
                <span className="text-2xl font-bold text-white">1</span>
              </div>
              <h3 className="text-xl font-semibold text-gray-900 mb-2">회사 정보 입력</h3>
              <p className="text-gray-600">
                조사하고자 하는 회사의 기본 정보를 입력하면 AI가 자동으로 종합적인 기업 분석을 수행합니다.
              </p>
            </div>

            <div className="text-center">
              <div className="w-16 h-16 bg-green-600 rounded-full flex items-center justify-center mx-auto mb-4">
                <span className="text-2xl font-bold text-white">2</span>
              </div>
              <h3 className="text-xl font-semibold text-gray-900 mb-2">미팅 로그 입력</h3>
              <p className="text-gray-600">
                미팅 중 실시간으로 대화 내용을 입력하면 AI가 지속적으로 분석하여 핵심 포인트를 추출합니다.
              </p>
            </div>

            <div className="text-center">
              <div className="w-16 h-16 bg-purple-600 rounded-full flex items-center justify-center mx-auto mb-4">
                <span className="text-2xl font-bold text-white">3</span>
              </div>
              <h3 className="text-xl font-semibold text-gray-900 mb-2">전략적 인사이트</h3>
              <p className="text-gray-600">
                수집된 데이터를 바탕으로 고객의 요구사항 파악과 맞춤형 솔루션 제안을 위한 전략을 받아보세요.
              </p>
            </div>
          </div>
        </div>

        {/* Benefits Section */}
        <div className="mt-20 bg-white/60 backdrop-blur-sm rounded-2xl p-8 lg:p-12">
          <div className="grid lg:grid-cols-2 gap-8 items-center">
            <div>
              <h2 className="text-3xl font-bold text-gray-900 mb-6">
                Why DeepenClient?
              </h2>
              <div className="space-y-4">
                <div className="flex items-start gap-3">
                  <div className="w-6 h-6 bg-blue-100 rounded-full flex items-center justify-center flex-shrink-0 mt-1">
                    <Brain className="h-3 w-3 text-blue-600" />
                  </div>
                  <div>
                    <h3 className="font-semibold text-gray-900">기술 격차 해소</h3>
                    <p className="text-gray-600 text-sm">비기술 영업팀도 복잡한 기술적 요구사항을 정확히 파악하고 대응할 수 있습니다.</p>
                  </div>
                </div>
                <div className="flex items-start gap-3">
                  <div className="w-6 h-6 bg-green-100 rounded-full flex items-center justify-center flex-shrink-0 mt-1">
                    <Zap className="h-3 w-3 text-green-600" />
                  </div>
                  <div>
                    <h3 className="font-semibold text-gray-900">실시간 분석</h3>
                    <p className="text-gray-600 text-sm">미팅 중 실시간으로 분석된 인사이트로 더 효과적인 대화를 이어갈 수 있습니다.</p>
                  </div>
                </div>
                <div className="flex items-start gap-3">
                  <div className="w-6 h-6 bg-purple-100 rounded-full flex items-center justify-center flex-shrink-0 mt-1">
                    <Users className="h-3 w-3 text-purple-600" />
                  </div>
                  <div>
                    <h3 className="font-semibold text-gray-900">팀 효율성</h3>
                    <p className="text-gray-600 text-sm">사전 조사부터 미팅 후 분석까지 원스톱으로 처리하여 팀 전체의 생산성을 향상시킵니다.</p>
                  </div>
                </div>
              </div>
            </div>
            <div className="text-center">
              <div className="bg-gradient-to-br from-blue-500 to-purple-600 rounded-2xl p-8 text-white">
                <h3 className="text-2xl font-bold mb-4">지금 시작해보세요</h3>
                <p className="mb-6 opacity-90">
                  AI 영업 엔지니어링 플랫폼으로 당신의 영업 성과를 한 단계 업그레이드하세요.
                </p>
                <Button size="lg" variant="secondary" asChild className="bg-white text-gray-900 hover:bg-gray-100">
                  <Link to="/prospect-research" className="flex items-center gap-2">
                    시작하기
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </Button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}