import { useState } from 'react';
import { MainPage } from './components/MainPage';
import { Dashboard } from './components/Dashboard';

type AppState = 'main' | 'loading' | 'dashboard';

export default function App() {
  const [state, setState] = useState<AppState>('main');
  const [currentCompany, setCurrentCompany] = useState('');

  const handleSearch = (company: string) => {
    setCurrentCompany(company);
    setState('loading');
    
    // 실제 서비스에서는 API 호출이 들어갈 부분
    // 여기서는 로딩 시뮬레이션
    setTimeout(() => {
      setState('dashboard');
    }, 2000);
  };

  const handleBack = () => {
    setState('main');
    setCurrentCompany('');
  };

  if (state === 'loading') {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50 flex items-center justify-center">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-accent border-t-transparent rounded-full animate-spin mx-auto mb-6"></div>
          <h2 className="text-2xl font-semibold text-primary mb-2">
            {currentCompany} 분석 중...
          </h2>
          <p className="text-muted-foreground mb-6">
            AI가 다양한 데이터를 수집하고 분석하고 있습니다
          </p>
          <div className="max-w-md mx-auto">
            <div className="space-y-2 text-sm text-muted-foreground">
              <div className="flex items-center justify-between">
                <span>재무 데이터 수집</span>
                <span className="text-green-600">완료</span>
              </div>
              <div className="flex items-center justify-between">
                <span>산업 동향 분석</span>
                <span className="text-green-600">완료</span>
              </div>
              <div className="flex items-center justify-between">
                <span>조직 정보 분석</span>
                <span className="text-accent">진행 중...</span>
              </div>
              <div className="flex items-center justify-between">
                <span>리포트 생성</span>
                <span className="text-muted-foreground">대기 중</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (state === 'dashboard') {
    return <Dashboard company={currentCompany} onBack={handleBack} />;
  }

  return (
    <MainPage 
      onSearch={handleSearch} 
      isLoading={state === 'loading'} 
    />
  );
}