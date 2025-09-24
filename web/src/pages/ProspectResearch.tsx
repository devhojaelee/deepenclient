import { useState, useEffect } from 'react';
import { Building, Search, MessageSquare, FileText, Zap, Wifi, WifiOff, RefreshCw, Globe, MapPin, Hash, User, Info, Briefcase, TrendingUp, Users, AlertCircle, CheckCircle, Clock, Home } from 'lucide-react';
import { Link } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import toast from 'react-hot-toast';
import { submitProspectResearch, fetchResearchProgress } from '@/lib/api';

interface CompanyInfo {
  company_name: string;
  website?: string;
  industry?: string;
  location?: string;
  stock_code?: string;
  company_type?: string;
  ceo?: string;
  additional_info?: string;
}

interface ProspectResearchResult {
  company_name: string;
  customer_info?: any;
  industry_analysis?: any;
  business_analysis?: any;
  evaluation_result?: any;
  final_report?: any;
  error_messages?: string[];
}

interface ProgressUpdate {
  timestamp: string;
  status: string;
  details: string;
  keywords: string[];
  company_name: string;
}

interface ProgressData {
  current_status: string;
  recent_updates: ProgressUpdate[];
  total_updates: number;
  timestamp: string;
}

export default function ProspectResearch() {
  const [companyInfo, setCompanyInfo] = useState<CompanyInfo>({
    company_name: '',
    website: '',
    industry: '',
    location: '',
    stock_code: '',
    company_type: '',
    ceo: '',
    additional_info: ''
  });
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [researchResult, setResearchResult] = useState<ProspectResearchResult | null>(null);
  const [researchStep, setResearchStep] = useState<string>('');
  const [isConnected, setIsConnected] = useState(true);
  const [progressData, setProgressData] = useState<ProgressData | null>(null);
  const [progressInterval, setProgressInterval] = useState<NodeJS.Timeout | null>(null);

  // Check API connection (commented out to reduce API calls)
  // useEffect(() => {
  //   const checkConnection = async () => {
  //     try {
  //       const response = await fetch('http://localhost:8000/');
  //       setIsConnected(response.ok);
  //     } catch {
  //       setIsConnected(false);
  //     }
  //   };
  //   checkConnection();
  // }, []);

  const handleInputChange = (field: keyof CompanyInfo, value: string) => {
    setCompanyInfo(prev => ({
      ...prev,
      [field]: value
    }));
  };

  // Fetch progress updates
  const fetchProgress = async () => {
    // Only fetch if we're currently submitting research
    if (!isSubmitting) return;

    try {
      const data = await fetchResearchProgress();
      setProgressData(data);

      // Auto-stop polling if research is completed (indicated by specific status)
      if (data.current_status?.includes('완료') || data.current_status?.includes('🎉')) {
        setTimeout(() => {
          stopProgressPolling();
        }, 10000); // Stop polling 10 seconds after completion
      }
    } catch (error) {
      console.error('Failed to fetch progress:', error);
    }
  };

  // Start polling for progress updates
  const startProgressPolling = () => {
    fetchProgress(); // Initial fetch
    const interval = setInterval(fetchProgress, 5000); // Poll every 5 seconds (reduced frequency)
    setProgressInterval(interval);
  };

  // Stop polling for progress updates
  const stopProgressPolling = () => {
    if (progressInterval) {
      clearInterval(progressInterval);
      setProgressInterval(null);
    }
  };

  const handleStartResearch = async () => {
    if (!companyInfo.company_name.trim()) {
      toast.error('회사명은 필수입니다');
      return;
    }

    setIsSubmitting(true);
    setResearchResult(null);
    setProgressData(null);
    setResearchStep('회사 정보 확인 중...');

    // Start polling for progress updates
    startProgressPolling();

    try {
      // Call Phase 1 prospect research API
      const result = await submitProspectResearch(companyInfo);
      setResearchResult(result);
      toast.success('회사 조사가 완료되었습니다');
    } catch (error) {
      console.error('Research failed:', error);
      toast.error('회사 조사에 실패했습니다');
    } finally {
      setIsSubmitting(false);
      setResearchStep('');
      // Stop polling when research is complete
      stopProgressPolling();
    }
  };

  const handleClearForm = () => {
    setCompanyInfo({
      company_name: '',
      website: '',
      industry: '',
      location: '',
      stock_code: '',
      company_type: '',
      ceo: '',
      additional_info: ''
    });
    setResearchResult(null);
    setProgressData(null);
    stopProgressPolling();
  };

  // Cleanup interval on unmount
  useEffect(() => {
    return () => {
      stopProgressPolling();
    };
  }, []);

  const renderCustomerInfo = (customerInfo: any) => {
    if (!customerInfo) return null;

    return (
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <CheckCircle className="h-5 w-5 text-green-600" />
            확정된 회사 정보
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {customerInfo.identification_analysis?.identified_company && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-3">
                  <div>
                    <Label className="text-sm font-medium">공식 회사명</Label>
                    <p className="text-sm text-muted-foreground mt-1">
                      {customerInfo.identification_analysis.identified_company.official_name || customerInfo.confirmed_name}
                    </p>
                  </div>
                  {customerInfo.identification_analysis.identified_company.industry && (
                    <div>
                      <Label className="text-sm font-medium">업종/산업</Label>
                      <p className="text-sm text-muted-foreground mt-1">
                        {customerInfo.identification_analysis.identified_company.industry}
                      </p>
                    </div>
                  )}
                  {customerInfo.identification_analysis.identified_company.headquarters && (
                    <div>
                      <Label className="text-sm font-medium">본사 위치</Label>
                      <p className="text-sm text-muted-foreground mt-1">
                        {customerInfo.identification_analysis.identified_company.headquarters}
                      </p>
                    </div>
                  )}
                  {customerInfo.identification_analysis.identified_company.stock_code && (
                    <div>
                      <Label className="text-sm font-medium">종목코드</Label>
                      <p className="text-sm text-muted-foreground mt-1">
                        {customerInfo.identification_analysis.identified_company.stock_code}
                      </p>
                    </div>
                  )}
                </div>
                <div className="space-y-3">
                  {customerInfo.identification_analysis.identified_company.official_website && (
                    <div>
                      <Label className="text-sm font-medium">공식 웹사이트</Label>
                      <p className="text-sm text-muted-foreground mt-1">
                        {customerInfo.identification_analysis.identified_company.official_website}
                      </p>
                    </div>
                  )}
                  {customerInfo.identification_analysis.identified_company.ceo && (
                    <div>
                      <Label className="text-sm font-medium">대표자</Label>
                      <p className="text-sm text-muted-foreground mt-1">
                        {customerInfo.identification_analysis.identified_company.ceo}
                      </p>
                    </div>
                  )}
                  {customerInfo.identification_analysis.identified_company.company_type && (
                    <div>
                      <Label className="text-sm font-medium">기업 형태</Label>
                      <p className="text-sm text-muted-foreground mt-1">
                        {customerInfo.identification_analysis.identified_company.company_type}
                      </p>
                    </div>
                  )}
                  <div>
                    <Label className="text-sm font-medium">신뢰도</Label>
                    <div className="mt-1">
                      <Badge variant={customerInfo.confidence_score === '높음' ? 'default' : 'secondary'}>
                        {customerInfo.confidence_score || '확인 필요'}
                      </Badge>
                    </div>
                  </div>
                </div>
              </div>
            )}
            {customerInfo.identification_analysis?.identified_company?.additional_info && (
              <div>
                <Label className="text-sm font-medium">추가 정보</Label>
                <p className="text-sm text-muted-foreground mt-1">
                  {customerInfo.identification_analysis.identified_company.additional_info}
                </p>
              </div>
            )}
          </div>
        </CardContent>
      </Card>
    );
  };

  const renderIndustryAnalysis = (industryAnalysis: any) => {
    if (!industryAnalysis || Object.keys(industryAnalysis).length === 0) return null;

    return (
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <TrendingUp className="h-5 w-5 text-blue-600" />
            산업 분석
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {industryAnalysis.industry && (
              <div>
                <Label className="text-sm font-medium">산업 분류</Label>
                <p className="text-sm text-muted-foreground mt-1">{industryAnalysis.industry}</p>
              </div>
            )}
            {industryAnalysis.key_keywords && industryAnalysis.key_keywords.length > 0 && (
              <div>
                <Label className="text-sm font-medium">핵심 키워드</Label>
                <div className="flex flex-wrap gap-2 mt-2">
                  {industryAnalysis.key_keywords.map((keyword: string, index: number) => (
                    <Badge key={index} variant="outline">{keyword}</Badge>
                  ))}
                </div>
              </div>
            )}
            {industryAnalysis.keyword_explanations && Object.keys(industryAnalysis.keyword_explanations).length > 0 && (
              <div>
                <Label className="text-sm font-medium">키워드 설명</Label>
                <div className="space-y-2 mt-2">
                  {Object.entries(industryAnalysis.keyword_explanations).map(([keyword, explanation]: [string, any]) => (
                    <div key={keyword} className="border-l-2 border-blue-200 pl-3">
                      <div className="text-sm font-medium">{keyword}</div>
                      <div className="text-sm text-muted-foreground">{explanation}</div>
                    </div>
                  ))}
                </div>
              </div>
            )}
            {industryAnalysis.industry_overview && (
              <div>
                <Label className="text-sm font-medium">산업 개요</Label>
                <p className="text-sm text-muted-foreground mt-1 whitespace-pre-wrap">
                  {industryAnalysis.industry_overview}
                </p>
              </div>
            )}
          </div>
        </CardContent>
      </Card>
    );
  };

  const renderBusinessAnalysis = (businessAnalysis: any) => {
    if (!businessAnalysis || Object.keys(businessAnalysis).length === 0) return null;

    return (
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Briefcase className="h-5 w-5 text-purple-600" />
            비즈니스 분석
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {businessAnalysis.business_model && (
              <div>
                <Label className="text-sm font-medium">비즈니스 모델</Label>
                <p className="text-sm text-muted-foreground mt-1">{businessAnalysis.business_model}</p>
              </div>
            )}
            {businessAnalysis.revenue_streams && businessAnalysis.revenue_streams.length > 0 && (
              <div>
                <Label className="text-sm font-medium">수익 구조</Label>
                <div className="flex flex-wrap gap-2 mt-2">
                  {businessAnalysis.revenue_streams.map((stream: string, index: number) => (
                    <Badge key={index} variant="secondary">{stream}</Badge>
                  ))}
                </div>
              </div>
            )}
            {businessAnalysis.revenue_explanations && Object.keys(businessAnalysis.revenue_explanations).length > 0 && (
              <div>
                <Label className="text-sm font-medium">수익 설명</Label>
                <div className="space-y-2 mt-2">
                  {Object.entries(businessAnalysis.revenue_explanations).map(([stream, explanation]: [string, any]) => (
                    <div key={stream} className="border-l-2 border-purple-200 pl-3">
                      <div className="text-sm font-medium">{stream}</div>
                      <div className="text-sm text-muted-foreground">{explanation}</div>
                    </div>
                  ))}
                </div>
              </div>
            )}
            {businessAnalysis.competitors && businessAnalysis.competitors.length > 0 && (
              <div>
                <Label className="text-sm font-medium">주요 경쟁사</Label>
                <div className="space-y-2 mt-2">
                  {businessAnalysis.competitors.map((competitor: any, index: number) => (
                    <div key={index} className="border rounded-lg p-3 bg-muted/50">
                      <div className="text-sm font-medium">{competitor.name}</div>
                      {competitor.description && (
                        <div className="text-sm text-muted-foreground mt-1">{competitor.description}</div>
                      )}
                      {competitor.competitive_position && (
                        <div className="text-sm text-blue-600 mt-1">경쟁 위치: {competitor.competitive_position}</div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </CardContent>
      </Card>
    );
  };

  return (
    <div className="container mx-auto p-4 sm:p-6 min-h-screen flex flex-col">
      <div className="mb-4 sm:mb-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl sm:text-3xl font-bold text-foreground">DeepenClient</h1>
            <p className="text-muted-foreground mt-2 text-sm sm:text-base">Fill your tech gap fast with AI</p>
            <div className="flex gap-2 mt-3">
              <Button variant="outline" size="sm" asChild>
                <Link to="/" className="flex items-center gap-2">
                  <Home className="h-4 w-4" />
                  홈
                </Link>
              </Button>
              <Button variant="default" size="sm" asChild>
                <Link to="/prospect-research" className="flex items-center gap-2">
                  <Building className="h-4 w-4" />
                  회사 조사 (Phase 1)
                </Link>
              </Button>
              <Button variant="outline" size="sm" asChild>
                <Link to="/meeting-intelligence" className="flex items-center gap-2">
                  <MessageSquare className="h-4 w-4" />
                  미팅 분석 (Phase 2)
                </Link>
              </Button>
            </div>
          </div>
          <div className="flex items-center gap-2 flex-wrap">
            {isConnected ? (
              <div className="flex items-center gap-2 text-green-600">
                <Wifi className="h-4 w-4" />
                <span className="text-sm">Connected</span>
              </div>
            ) : (
              <div className="flex items-center gap-2 text-red-600">
                <WifiOff className="h-4 w-4" />
                <span className="text-sm">Disconnected</span>
              </div>
            )}
          </div>
        </div>
      </div>

      <div className="flex-1 grid grid-cols-1 lg:grid-cols-2 gap-4 sm:gap-6">
        {/* Left Panel - Company Information Input */}
        <div className="lg:order-1">
          <Card className="h-full flex flex-col">
            <CardHeader className="pb-4 flex-shrink-0">
              <CardTitle className="flex items-center gap-2">
                <Building className="h-5 w-5" />
                회사 정보 입력
              </CardTitle>
              <p className="text-sm text-muted-foreground">
                정확한 조사를 위해 알고 있는 회사 정보를 입력해주세요. 모르는 항목은 건너뛰어도 됩니다.
              </p>
            </CardHeader>
            <CardContent className="flex-1 flex flex-col gap-4 pb-4">
              <ScrollArea className="flex-1 max-h-[500px] pr-4">
                <div className="space-y-4">
                  {/* 필수 정보 */}
                  <div>
                    <Label htmlFor="company_name">회사명 (필수) *</Label>
                    <Input
                      id="company_name"
                      placeholder="예: 삼성전자"
                      value={companyInfo.company_name}
                      onChange={(e) => handleInputChange('company_name', e.target.value)}
                    />
                  </div>

                  <Separator className="my-4" />

                  {/* 선택 정보 */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                      <Label htmlFor="website" className="flex items-center gap-2">
                        <Globe className="h-4 w-4" />
                        홈페이지 주소
                      </Label>
                      <Input
                        id="website"
                        placeholder="예: samsung.com"
                        value={companyInfo.website}
                        onChange={(e) => handleInputChange('website', e.target.value)}
                      />
                    </div>

                    <div>
                      <Label htmlFor="industry" className="flex items-center gap-2">
                        <TrendingUp className="h-4 w-4" />
                        업종/산업
                      </Label>
                      <Input
                        id="industry"
                        placeholder="예: 반도체, IT서비스, 제조업"
                        value={companyInfo.industry}
                        onChange={(e) => handleInputChange('industry', e.target.value)}
                      />
                    </div>

                    <div>
                      <Label htmlFor="location" className="flex items-center gap-2">
                        <MapPin className="h-4 w-4" />
                        본사 위치
                      </Label>
                      <Input
                        id="location"
                        placeholder="예: 서울, 수원, 부산"
                        value={companyInfo.location}
                        onChange={(e) => handleInputChange('location', e.target.value)}
                      />
                    </div>

                    <div>
                      <Label htmlFor="stock_code" className="flex items-center gap-2">
                        <Hash className="h-4 w-4" />
                        주식 종목코드
                      </Label>
                      <Input
                        id="stock_code"
                        placeholder="예: 005930"
                        value={companyInfo.stock_code}
                        onChange={(e) => handleInputChange('stock_code', e.target.value)}
                      />
                    </div>

                    <div>
                      <Label htmlFor="company_type" className="flex items-center gap-2">
                        <Users className="h-4 w-4" />
                        기업 형태
                      </Label>
                      <Input
                        id="company_type"
                        placeholder="예: 대기업, 중소기업, 스타트업"
                        value={companyInfo.company_type}
                        onChange={(e) => handleInputChange('company_type', e.target.value)}
                      />
                    </div>

                    <div>
                      <Label htmlFor="ceo" className="flex items-center gap-2">
                        <User className="h-4 w-4" />
                        대표자명
                      </Label>
                      <Input
                        id="ceo"
                        placeholder="예: 김철수"
                        value={companyInfo.ceo}
                        onChange={(e) => handleInputChange('ceo', e.target.value)}
                      />
                    </div>
                  </div>

                  <div>
                    <Label htmlFor="additional_info" className="flex items-center gap-2">
                      <Info className="h-4 w-4" />
                      추가 정보
                    </Label>
                    <Textarea
                      id="additional_info"
                      placeholder="제품명, 주요 사업분야, 기타 알고 있는 정보를 입력하세요"
                      value={companyInfo.additional_info}
                      onChange={(e) => handleInputChange('additional_info', e.target.value)}
                      rows={3}
                    />
                  </div>
                </div>
              </ScrollArea>

              <div className="flex gap-2 mt-4">
                <Button
                  onClick={handleStartResearch}
                  className="flex-1"
                  disabled={!companyInfo.company_name.trim() || isSubmitting}
                >
                  {isSubmitting ? (
                    <>
                      <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                      조사 중...
                    </>
                  ) : (
                    <>
                      <Search className="h-4 w-4 mr-2" />
                      회사 조사 시작
                    </>
                  )}
                </Button>
                <Button variant="outline" onClick={handleClearForm}>
                  초기화
                </Button>
              </div>

              {isSubmitting && researchStep && (
                <div className="flex items-center gap-2 text-sm text-muted-foreground">
                  <Clock className="h-4 w-4 animate-pulse" />
                  {researchStep}
                </div>
              )}

              {/* Real-time Progress Updates */}
              {(isSubmitting || progressData) && (
                <Card className="mt-4">
                  <CardHeader className="pb-2">
                    <CardTitle className="text-sm flex items-center gap-2">
                      <RefreshCw className={`h-4 w-4 ${isSubmitting ? 'animate-spin' : ''}`} />
                      실시간 진행상황
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="pt-0">
                    <ScrollArea className="h-32 w-full">
                      {progressData?.recent_updates && progressData.recent_updates.length > 0 ? (
                        <div className="space-y-2">
                          {progressData.recent_updates.slice().reverse().map((update, index) => (
                            <div key={index} className="text-xs border-l-2 border-blue-200 pl-2 py-1">
                              <div className="font-medium text-foreground">{update.status}</div>
                              {update.details && (
                                <div className="text-muted-foreground">{update.details}</div>
                              )}
                              {update.keywords && update.keywords.length > 0 && (
                                <div className="flex flex-wrap gap-1 mt-1">
                                  {update.keywords.map((keyword, idx) => (
                                    <Badge key={idx} variant="outline" className="text-xs py-0 px-1">
                                      {keyword}
                                    </Badge>
                                  ))}
                                </div>
                              )}
                              <div className="text-xs text-muted-foreground mt-1">
                                {new Date(update.timestamp).toLocaleTimeString()}
                              </div>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <div className="text-xs text-muted-foreground text-center py-4">
                          {isSubmitting ? '진행상황을 불러오는 중...' : '진행상황이 없습니다'}
                        </div>
                      )}
                    </ScrollArea>
                    {progressData?.current_status && (
                      <div className="mt-2 pt-2 border-t">
                        <div className="text-xs font-medium">현재 상태: {progressData.current_status}</div>
                      </div>
                    )}
                  </CardContent>
                </Card>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Right Panel - Research Results */}
        <div className="lg:order-2">
          <Card className="h-full flex flex-col">
            <CardHeader className="pb-4 flex-shrink-0">
              <CardTitle className="flex items-center gap-2">
                <FileText className="h-5 w-5" />
                조사 결과
                {isSubmitting && <div className="h-2 w-2 bg-primary rounded-full animate-pulse" />}
              </CardTitle>
            </CardHeader>
            <CardContent className="flex-1 pb-4 min-h-0">
              <ScrollArea className="h-full max-h-[600px]">
                {researchResult ? (
                  <div className="space-y-6 pr-4">
                    {/* Company Information */}
                    {renderCustomerInfo(researchResult.customer_info)}

                    {/* Industry Analysis */}
                    {renderIndustryAnalysis(researchResult.industry_analysis)}

                    {/* Business Analysis */}
                    {renderBusinessAnalysis(researchResult.business_analysis)}

                    {/* Evaluation Result */}
                    {researchResult.evaluation_result && Object.keys(researchResult.evaluation_result).length > 0 && (
                      <Card>
                        <CardHeader>
                          <CardTitle className="flex items-center gap-2">
                            <AlertCircle className="h-5 w-5 text-orange-600" />
                            평가 결과
                          </CardTitle>
                        </CardHeader>
                        <CardContent>
                          <div className="space-y-2">
                            {researchResult.evaluation_result.completeness_score !== undefined && (
                              <div>
                                <Label className="text-sm font-medium">완성도 점수</Label>
                                <p className="text-sm text-muted-foreground mt-1">
                                  {(researchResult.evaluation_result.completeness_score * 100).toFixed(1)}%
                                </p>
                              </div>
                            )}
                            {researchResult.evaluation_result.missing_areas && researchResult.evaluation_result.missing_areas.length > 0 && (
                              <div>
                                <Label className="text-sm font-medium">부족한 영역</Label>
                                <div className="flex flex-wrap gap-2 mt-2">
                                  {researchResult.evaluation_result.missing_areas.map((area: string, index: number) => (
                                    <Badge key={index} variant="destructive">{area}</Badge>
                                  ))}
                                </div>
                              </div>
                            )}
                            {researchResult.evaluation_result.recommendations && (
                              <div>
                                <Label className="text-sm font-medium">권장사항</Label>
                                <p className="text-sm text-muted-foreground mt-1">
                                  {researchResult.evaluation_result.recommendations}
                                </p>
                              </div>
                            )}
                          </div>
                        </CardContent>
                      </Card>
                    )}

                    {/* Error Messages */}
                    {researchResult.error_messages && researchResult.error_messages.length > 0 && (
                      <Card>
                        <CardHeader>
                          <CardTitle className="flex items-center gap-2 text-red-600">
                            <AlertCircle className="h-5 w-5" />
                            오류 메시지
                          </CardTitle>
                        </CardHeader>
                        <CardContent>
                          <div className="space-y-2">
                            {researchResult.error_messages.map((error: string, index: number) => (
                              <div key={index} className="text-sm text-red-600 bg-red-50 border border-red-200 rounded p-2">
                                {error}
                              </div>
                            ))}
                          </div>
                        </CardContent>
                      </Card>
                    )}
                  </div>
                ) : (
                  <div className="text-center py-8">
                    <Building className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                    <p className="text-muted-foreground">
                      회사 정보를 입력하고 조사를 시작해주세요
                    </p>
                  </div>
                )}
              </ScrollArea>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}