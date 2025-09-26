import { Building, ArrowRight, LogIn, UserPlus, Search, MessageSquare, Zap, Users, Check } from 'lucide-react';
import { Link } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import AuthService from '@/lib/auth';

export default function LandingPage() {
  const isAuthenticated = AuthService.isAuthenticated();

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-white to-blue-50">
      {/* Navigation */}
      <nav className="container mx-auto px-6 py-6">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-gradient-to-br from-blue-600 to-blue-700 rounded-xl flex items-center justify-center shadow-lg">
              <Building className="h-6 w-6 text-white" />
            </div>
            <span className="text-2xl font-bold bg-gradient-to-r from-gray-900 to-gray-700 bg-clip-text text-transparent">
              DeepenClient
            </span>
          </div>
          <div className="flex items-center gap-3">
            {isAuthenticated ? (
              <>
                <Button variant="ghost" asChild className="text-gray-600 hover:text-gray-900">
                  <Link to="/dashboard">Dashboard</Link>
                </Button>
                <Button onClick={async () => await AuthService.logout()} className="bg-gray-900 hover:bg-gray-800">
                  Logout
                </Button>
              </>
            ) : (
              <>
                <Button variant="ghost" asChild className="text-gray-600 hover:text-gray-900">
                  <Link to="/login">
                    <LogIn className="h-4 w-4 mr-2" />
                    Login
                  </Link>
                </Button>
                <Button asChild className="bg-gradient-to-r from-blue-600 to-blue-700 hover:from-blue-700 hover:to-blue-800 shadow-lg">
                  <Link to="/register">
                    <UserPlus className="h-4 w-4 mr-2" />
                    Sign Up
                  </Link>
                </Button>
              </>
            )}
          </div>
        </div>
      </nav>

      {/* Hero Section */}
      <div className="container mx-auto px-6 py-16 lg:py-24">
        <div className="text-center max-w-5xl mx-auto">
          <Badge variant="outline" className="mb-6 px-4 py-2 text-sm font-medium border-blue-200 text-blue-700">
            🚀 AI-Powered Sales Intelligence
          </Badge>

          <h1 className="text-6xl lg:text-8xl font-bold mb-8 leading-tight">
            <span className="bg-gradient-to-r from-blue-600 via-purple-600 to-blue-800 bg-clip-text text-transparent">
              DeepenClient
            </span>
          </h1>

          <p className="text-2xl lg:text-3xl text-gray-800 mb-12 leading-relaxed max-w-3xl mx-auto font-bold">
            <span className="bg-gradient-to-r from-orange-500 to-red-500 bg-clip-text text-transparent">
              Fill your tech gap fast with AI
            </span>
          </p>

          {/* CTA Buttons */}
          <div className="flex flex-col sm:flex-row gap-4 justify-center mb-20">
            {isAuthenticated ? (
              <>
                <Button size="lg" asChild className="bg-gradient-to-r from-blue-600 to-blue-700 hover:from-blue-700 hover:to-blue-800 shadow-xl px-8 py-4 text-lg font-medium">
                  <Link to="/dashboard">
                    <Building className="h-5 w-5 mr-2" />
                    Dashboard 이동
                    <ArrowRight className="h-5 w-5 ml-2" />
                  </Link>
                </Button>
                <Button size="lg" variant="outline" asChild className="border-2 border-gray-300 hover:border-gray-400 px-8 py-4 text-lg">
                  <Link to="/clients">
                    <Users className="h-5 w-5 mr-2" />
                    클라이언트 관리
                  </Link>
                </Button>
              </>
            ) : (
              <>
                <Button size="lg" asChild className="bg-gradient-to-r from-blue-600 to-blue-700 hover:from-blue-700 hover:to-blue-800 shadow-xl px-10 py-4 text-lg font-medium">
                  <Link to="/register">
                    <UserPlus className="h-5 w-5 mr-2" />
                    무료로 시작하기
                    <ArrowRight className="h-5 w-5 ml-2" />
                  </Link>
                </Button>
                <Button size="lg" variant="outline" asChild className="border-2 border-gray-300 hover:border-gray-400 px-8 py-4 text-lg">
                  <Link to="/login">
                    <LogIn className="h-5 w-5 mr-2" />
                    로그인
                  </Link>
                </Button>
              </>
            )}
          </div>
        </div>

        {/* Features Grid */}
        <div className="grid lg:grid-cols-3 gap-8 max-w-6xl mx-auto">
          <Card className="border-0 shadow-xl hover:shadow-2xl transition-all duration-300 bg-white/80 backdrop-blur-sm group hover:scale-105">
            <CardContent className="p-8 text-center">
              <div className="w-16 h-16 bg-gradient-to-br from-blue-500 to-blue-600 rounded-2xl flex items-center justify-center mx-auto mb-6 group-hover:from-blue-600 group-hover:to-blue-700 transition-all duration-300">
                <Search className="h-8 w-8 text-white" />
              </div>
              <h3 className="text-xl font-bold text-gray-900 mb-3">스마트 기업 조사</h3>
              <p className="text-gray-600 leading-relaxed mb-4">
                AI 멀티 에이전트가 기업의 산업, 비즈니스 모델, 경쟁사를 자동 분석
              </p>
              <div className="space-y-2">
                <div className="flex items-center justify-center text-sm text-gray-500">
                  <Check className="h-4 w-4 text-green-500 mr-2" />
                  실시간 웹 데이터 수집
                </div>
                <div className="flex items-center justify-center text-sm text-gray-500">
                  <Check className="h-4 w-4 text-green-500 mr-2" />
                  종합적 기업 분석
                </div>
              </div>
            </CardContent>
          </Card>

          <Card className="border-0 shadow-xl hover:shadow-2xl transition-all duration-300 bg-white/80 backdrop-blur-sm group hover:scale-105">
            <CardContent className="p-8 text-center">
              <div className="w-16 h-16 bg-gradient-to-br from-green-500 to-green-600 rounded-2xl flex items-center justify-center mx-auto mb-6 group-hover:from-green-600 group-hover:to-green-700 transition-all duration-300">
                <MessageSquare className="h-8 w-8 text-white" />
              </div>
              <h3 className="text-xl font-bold text-gray-900 mb-3">실시간 미팅 분석</h3>
              <p className="text-gray-600 leading-relaxed mb-4">
                미팅 중 대화 내용을 분석하여 핵심 인사이트와 전략적 질문 생성
              </p>
              <div className="space-y-2">
                <div className="flex items-center justify-center text-sm text-gray-500">
                  <Check className="h-4 w-4 text-green-500 mr-2" />
                  실시간 대화 분석
                </div>
                <div className="flex items-center justify-center text-sm text-gray-500">
                  <Check className="h-4 w-4 text-green-500 mr-2" />
                  맞춤형 질문 생성
                </div>
              </div>
            </CardContent>
          </Card>

          <Card className="border-0 shadow-xl hover:shadow-2xl transition-all duration-300 bg-white/80 backdrop-blur-sm group hover:scale-105">
            <CardContent className="p-8 text-center">
              <div className="w-16 h-16 bg-gradient-to-br from-purple-500 to-purple-600 rounded-2xl flex items-center justify-center mx-auto mb-6 group-hover:from-purple-600 group-hover:to-purple-700 transition-all duration-300">
                <Zap className="h-8 w-8 text-white" />
              </div>
              <h3 className="text-xl font-bold text-gray-900 mb-3">AI 전략 제안</h3>
              <p className="text-gray-600 leading-relaxed mb-4">
                수집된 데이터를 기반으로 고객 맞춤형 솔루션과 전략을 제안
              </p>
              <div className="space-y-2">
                <div className="flex items-center justify-center text-sm text-gray-500">
                  <Check className="h-4 w-4 text-green-500 mr-2" />
                  GPT-5 기반 분석
                </div>
                <div className="flex items-center justify-center text-sm text-gray-500">
                  <Check className="h-4 w-4 text-green-500 mr-2" />
                  실행 가능한 인사이트
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Bottom CTA */}
        <div className="mt-20 text-center">
          <div className="inline-block bg-white/60 backdrop-blur-sm rounded-3xl p-8 shadow-xl">
            <h3 className="text-2xl font-bold text-gray-900 mb-4">
              영업팀의 기술적 역량을 AI로 보강하세요
            </h3>
            <p className="text-gray-600 mb-6 max-w-2xl">
              복잡한 기술 영업도 DeepenClient와 함께라면 전문가 수준으로
            </p>
            {!isAuthenticated && (
              <Button size="lg" asChild className="bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 shadow-lg px-8 py-3">
                <Link to="/register">
                  지금 무료로 시작
                  <ArrowRight className="h-5 w-5 ml-2" />
                </Link>
              </Button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}