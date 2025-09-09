import { useState } from 'react';
import { Search, TrendingUp, Users, DollarSign, Clock, ArrowRight } from 'lucide-react';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Card, CardContent } from './ui/card';

interface MainPageProps {
  onSearch: (company: string) => void;
  isLoading: boolean;
}

export function MainPage({ onSearch, isLoading }: MainPageProps) {
  const [company, setCompany] = useState('');
  
  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (company.trim()) {
      onSearch(company.trim());
    }
  };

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
              <Button variant="outline" size="sm">로그인</Button>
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
                value={company}
                onChange={(e) => setCompany(e.target.value)}
                className="pl-12 pr-4 py-6 text-lg border-2 border-border focus:border-accent"
                disabled={isLoading}
              />
              <Button 
                type="submit"
                disabled={!company.trim() || isLoading}
                className="absolute right-2 top-2 h-12 px-6 bg-accent hover:bg-accent/90"
              >
                {isLoading ? (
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
                onClick={() => setCompany(name)}
                className="hover:bg-accent hover:text-accent-foreground hover:border-accent"
              >
                {name}
              </Button>
            ))}
          </div>
        </div>
      </main>
    </div>
  );
}