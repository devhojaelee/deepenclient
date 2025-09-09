import { useState } from 'react';
import { ArrowLeft, MessageCircle, Send, TrendingUp, Users, DollarSign, Building, Calendar, Globe, Download, RefreshCw } from 'lucide-react';
import { Button } from './ui/button';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Badge } from './ui/badge';
import { Input } from './ui/input';
import { Separator } from './ui/separator';
import { ScrollArea } from './ui/scroll-area';
import { LineChart, Line, BarChart, Bar, PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';

interface DashboardProps {
  company: string;
  onBack: () => void;
}

export function Dashboard({ company, onBack }: DashboardProps) {
  const [chatMessage, setChatMessage] = useState('');
  const [chatHistory, setChatHistory] = useState([
    {
      type: 'ai',
      message: `안녕하세요! ${company}에 대한 분석이 완료되었습니다. 궁금한 점이 있으시면 언제든 질문해주세요.`
    }
  ]);

  const handleChatSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!chatMessage.trim()) return;
    
    setChatHistory(prev => [
      ...prev,
      { type: 'user', message: chatMessage },
      { type: 'ai', message: '죄송합니다. 현재 데모 모드에서는 실시간 답변 기능이 제한됩니다. 실제 서비스에서는 즉시 답변을 받으실 수 있습니다.' }
    ]);
    setChatMessage('');
  };

  // Mock data
  const revenueData = [
    { year: '2021', revenue: 236, profit: 26 },
    { year: '2022', revenue: 279, profit: 16 },
    { year: '2023', revenue: 258, profit: 15 },
    { year: '2024', revenue: 285, profit: 32 }
  ];

  const industryComparison = [
    { name: company, value: 85 },
    { name: '경쟁사 A', value: 72 },
    { name: '경쟁사 B', value: 68 },
    { name: '업계 평균', value: 65 }
  ];

  const employeeData = [
    { department: 'R&D', employees: 12500, color: '#16213e' },
    { department: '제조', employees: 8300, color: '#ff6b35' },
    { department: '영업', employees: 3200, color: '#0ea5e9' },
    { department: '마케팅', employees: 1800, color: '#22c55e' },
    { department: '기타', employees: 2200, color: '#f59e0b' }
  ];

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Header */}
      <header className="bg-white border-b border-border sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-4">
              <Button variant="ghost" size="sm" onClick={onBack}>
                <ArrowLeft className="w-4 h-4 mr-2" />
                뒤로가기
              </Button>
              <div className="flex items-center space-x-2">
                <div className="w-8 h-8 bg-primary rounded-lg flex items-center justify-center">
                  <TrendingUp className="w-5 h-5 text-primary-foreground" />
                </div>
                <div>
                  <h1 className="text-lg font-semibold text-primary">{company} 분석 리포트</h1>
                  <p className="text-sm text-muted-foreground">생성 시간: {new Date().toLocaleString('ko-KR')}</p>
                </div>
              </div>
            </div>
            <div className="flex items-center space-x-2">
              <Button variant="outline" size="sm">
                <RefreshCw className="w-4 h-4 mr-2" />
                새로고침
              </Button>
              <Button variant="outline" size="sm">
                <Download className="w-4 h-4 mr-2" />
                내보내기
              </Button>
            </div>
          </div>
        </div>
      </header>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
          {/* Main Content */}
          <div className="lg:col-span-3 space-y-6">
            {/* Summary Cards */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <Card className="bg-gradient-to-r from-blue-500 to-blue-600 text-white border-0">
                <CardContent className="p-4">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-blue-100 text-sm">종합 점수</p>
                      <p className="text-2xl font-semibold">85/100</p>
                    </div>
                    <TrendingUp className="w-8 h-8 text-blue-200" />
                  </div>
                </CardContent>
              </Card>
              
              <Card className="bg-gradient-to-r from-orange-500 to-orange-600 text-white border-0">
                <CardContent className="p-4">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-orange-100 text-sm">매출 (조원)</p>
                      <p className="text-2xl font-semibold">285</p>
                    </div>
                    <DollarSign className="w-8 h-8 text-orange-200" />
                  </div>
                </CardContent>
              </Card>
              
              <Card className="bg-gradient-to-r from-green-500 to-green-600 text-white border-0">
                <CardContent className="p-4">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-green-100 text-sm">직원 수</p>
                      <p className="text-2xl font-semibold">28,000</p>
                    </div>
                    <Users className="w-8 h-8 text-green-200" />
                  </div>
                </CardContent>
              </Card>
              
              <Card className="bg-gradient-to-r from-purple-500 to-purple-600 text-white border-0">
                <CardContent className="p-4">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-purple-100 text-sm">업계 순위</p>
                      <p className="text-2xl font-semibold">#1</p>
                    </div>
                    <Building className="w-8 h-8 text-purple-200" />
                  </div>
                </CardContent>
              </Card>
            </div>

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
                      <BarChart data={industryComparison}>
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
                      <div className="flex items-start space-x-3">
                        <Badge variant="outline" className="mt-1">강점</Badge>
                        <p className="text-sm">반도체 시장에서 독보적인 기술력과 시장점유율 확보</p>
                      </div>
                      <div className="flex items-start space-x-3">
                        <Badge variant="outline" className="mt-1 border-orange-200 text-orange-600">기회</Badge>
                        <p className="text-sm">AI 반도체 수요 증가로 향후 성장 가능성 높음</p>
                      </div>
                      <div className="flex items-start space-x-3">
                        <Badge variant="outline" className="mt-1 border-red-200 text-red-600">위험</Badge>
                        <p className="text-sm">중국 시장 의존도가 높아 지정학적 리스크 존재</p>
                      </div>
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
                      <LineChart data={revenueData}>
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
                        <Badge variant="outline" className="border-green-200 text-green-600">양호 (15.2%)</Badge>
                      </div>
                      <div className="flex justify-between items-center">
                        <span className="text-sm">유동비율</span>
                        <Badge variant="outline" className="border-green-200 text-green-600">우수 (185%)</Badge>
                      </div>
                      <div className="flex justify-between items-center">
                        <span className="text-sm">ROE</span>
                        <Badge variant="outline" className="border-blue-200 text-blue-600">11.2%</Badge>
                      </div>
                      <div className="flex justify-between items-center">
                        <span className="text-sm">신용등급</span>
                        <Badge variant="outline" className="border-green-200 text-green-600">AA</Badge>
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
                          data={employeeData}
                          cx="50%"
                          cy="50%"
                          labelLine={false}
                          label={({name, value}) => `${name}: ${value.toLocaleString()}`}
                          outerRadius={80}
                          fill="#8884d8"
                          dataKey="employees"
                        >
                          {employeeData.map((entry, index) => (
                            <Cell key={`cell-${index}`} fill={entry.color} />
                          ))}
                        </Pie>
                        <Tooltip formatter={(value) => value.toLocaleString()} />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                  <div>
                    <h4 className="mb-4">조직 특성</h4>
                    <div className="space-y-3">
                      <div>
                        <span className="text-sm font-medium">평균 근속연수</span>
                        <p className="text-lg">12.3년</p>
                      </div>
                      <div>
                        <span className="text-sm font-medium">R&D 투자 비중</span>
                        <p className="text-lg">8.2% (업계 평균 대비 +2.1%p)</p>
                      </div>
                      <div>
                        <span className="text-sm font-medium">핵심 인재</span>
                        <p className="text-sm text-muted-foreground">박사급 연구인력 3,200명 보유</p>
                      </div>
                      <div>
                        <span className="text-sm font-medium">조직문화</span>
                        <p className="text-sm text-muted-foreground">수평적 소통과 혁신 중심의 기업문화</p>
                      </div>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* AI Chat Sidebar */}
          <div className="lg:col-span-1">
            <Card className="h-[600px] flex flex-col">
              <CardHeader className="pb-4">
                <CardTitle className="flex items-center space-x-2">
                  <MessageCircle className="w-5 h-5 text-accent" />
                  <span>AI 어시스턴트</span>
                </CardTitle>
                <p className="text-sm text-muted-foreground">분석 결과에 대해 질문해보세요</p>
              </CardHeader>
              <Separator />
              <CardContent className="flex-1 flex flex-col p-0">
                <ScrollArea className="flex-1 p-4">
                  <div className="space-y-4">
                    {chatHistory.map((chat, index) => (
                      <div key={index} className={`flex ${chat.type === 'user' ? 'justify-end' : 'justify-start'}`}>
                        <div className={`max-w-[80%] p-3 rounded-lg text-sm ${
                          chat.type === 'user' 
                            ? 'bg-accent text-accent-foreground ml-4' 
                            : 'bg-muted text-muted-foreground mr-4'
                        }`}>
                          {chat.message}
                        </div>
                      </div>
                    ))}
                  </div>
                </ScrollArea>
                <div className="p-4 border-t">
                  <form onSubmit={handleChatSubmit} className="flex space-x-2">
                    <Input
                      placeholder="질문을 입력하세요..."
                      value={chatMessage}
                      onChange={(e) => setChatMessage(e.target.value)}
                      className="text-sm"
                    />
                    <Button type="submit" size="sm" disabled={!chatMessage.trim()}>
                      <Send className="w-4 h-4" />
                    </Button>
                  </form>
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </div>
  );
}