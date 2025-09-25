import { useState, useEffect, useRef } from 'react';
import { Send, MessageSquare, FileText, Zap, Wifi, WifiOff, RefreshCw, Settings, Clock, Search, Building, Home, Users, Calendar, BarChart3, TrendingUp } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useAuth } from '../components/ProtectedRoute';
import Navigation from '../components/Navigation';
import Breadcrumb from '../components/Breadcrumb';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Separator } from '@/components/ui/separator';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Badge } from '@/components/ui/badge';
import { ClientAPI, MeetingAPI, type Client, type Meeting } from '@/lib/api';
import { useAPI, useMeetingLogs, useMeetingSummary, useQuestions, useAnalysis, useCapturedContext, processSummary, loadSessionData } from '@/lib/api';
import toast from 'react-hot-toast';

export default function Dashboard() {
  const { user } = useAuth();
  const [clients, setClients] = useState<Client[]>([]);
  const [recentMeetings, setRecentMeetings] = useState<Meeting[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [currentInput, setCurrentInput] = useState('');
  const [analysisInterval, setAnalysisInterval] = useState(300); // 5 minutes = 300 seconds
  const [nextAnalysisCountdown, setNextAnalysisCountdown] = useState(300);
  const [customInterval, setCustomInterval] = useState('');
  const [showCustomInput, setShowCustomInput] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isComposing, setIsComposing] = useState(false);
  const [isContextAnalyzing, setIsContextAnalyzing] = useState(false);
  const [isManualSummaryLoading, setIsManualSummaryLoading] = useState(false);
  const scrollAreaRef = useRef<HTMLDivElement>(null);
  const countdownIntervalRef = useRef<NodeJS.Timeout | null>(null);
  const analysisIntervalRef = useRef<NodeJS.Timeout | null>(null);
  const previousSummaryRef = useRef<string>('');

  // API hooks
  const { isConnected, sessionId } = useAPI();
  const { logs: meetingLogs, isLoading: logsLoading, addLog, lastLogsCount, refreshLogs } = useMeetingLogs();
  const { summary, isLoading: summaryLoading, refreshSummary } = useMeetingSummary();
  const { questions: analysisQuestions, analysis: questionsAnalysis, isLoading: questionsLoading, generateQuestions } = useQuestions();
  const { analysis, refreshAnalysis } = useAnalysis();
  const { capturedContext, isLoading: contextLoading, refreshCapturedContext } = useCapturedContext();

  // Load dashboard data
  useEffect(() => {
    const loadDashboardData = async () => {
      try {
        setIsLoading(true);
        const [clientsData, meetingsData] = await Promise.all([
          ClientAPI.getAll(),
          MeetingAPI.getRecent(5) // Get 5 most recent meetings
        ]);
        setClients(clientsData);
        setRecentMeetings(meetingsData);
      } catch (error) {
        console.error('Failed to load dashboard data:', error);
        toast.error('Failed to load dashboard data');
      } finally {
        setIsLoading(false);
      }
    };

    if (user) {
      loadDashboardData();
    }
  }, [user]);

  // Auto-scroll to bottom when new messages are added
  useEffect(() => {
    if (scrollAreaRef.current) {
      scrollAreaRef.current.scrollTop = scrollAreaRef.current.scrollHeight;
    }
  }, [meetingLogs]);

  // Don't auto-initialize data on API connection - wait for first meeting log
  // This prevents unnecessary API calls on page load

  // Load persisted session data when sessionId becomes available
  useEffect(() => {
    const loadPersistedData = async () => {
      if (!sessionId || !isConnected) return;

      try {
        console.log('📂 Loading persisted session data for:', sessionId);
        const data = await loadSessionData(sessionId);

        if (data.error) {
          console.log('ℹ️ No persisted data found, starting fresh session');
          return;
        }

        if (data.restored && (data.meeting_logs?.length > 0 || data.meeting_summary || data.captured_context || data.strategic_questions?.length > 0)) {
          console.log('✅ Session data restored:', {
            logs: data.meeting_logs?.length || 0,
            hasSummary: !!data.meeting_summary,
            hasContext: !!data.captured_context,
            hasQuestions: !!data.strategic_questions?.length
          });

          toast.success('이전 미팅 데이터가 복원되었습니다');

          // Refresh all data hooks to load the restored data
          refreshLogs();
          refreshSummary();
          refreshCapturedContext();
        }
      } catch (error) {
        console.error('❌ Failed to load persisted data:', error);
        toast.error('이전 데이터 불러오기 실패');
      }
    };

    loadPersistedData();
  }, [sessionId, isConnected]); // Trigger when sessionId becomes available

  // Initialize data only when first meeting log is added
  useEffect(() => {
    if (meetingLogs.length > 0 && isConnected && sessionId) {
      console.log('🎯 First meeting log detected, initializing data:', {
        logsLength: meetingLogs.length,
        hasAnalysis: !!analysis
      });

      // Load existing summary when we have actual logs
      refreshSummary();
    }
  }, [meetingLogs.length, isConnected, sessionId]); // Only trigger when logs count changes

  // Countdown timer effect for meeting summary (configurable interval)
  useEffect(() => {
    if (meetingLogs.length === 0) {
      setNextAnalysisCountdown(analysisInterval);
      return;
    }

    // Start countdown timer
    if (countdownIntervalRef.current) {
      clearInterval(countdownIntervalRef.current);
    }

    countdownIntervalRef.current = setInterval(() => {
      setNextAnalysisCountdown((prev) => {
        if (prev <= 1) {
          return analysisInterval; // Reset to configured interval when it reaches 0
        }
        return prev - 1;
      });
    }, 1000);

    return () => {
      if (countdownIntervalRef.current) {
        clearInterval(countdownIntervalRef.current);
      }
    };
  }, [meetingLogs.length, analysisInterval]);


  // Auto-update meeting summary based on configured interval
  useEffect(() => {
    if (meetingLogs.length === 0) return;

    // Don't immediately process single logs - wait for timer or more content

    // Set up configurable interval if we have any content
    if (meetingLogs.length >= 1) {
      if (analysisIntervalRef.current) {
        clearInterval(analysisIntervalRef.current);
      }

      analysisIntervalRef.current = setInterval(() => {
        console.log(`🕐 ${analysisInterval / 60}분 타이머: 미팅 요약 자동 업데이트 시작`);

        // Show loading state during auto-processing
        const processAutoSummary = async () => {
          try {
            console.log('⏰ 자동 타이머: 즉시 로딩 상태 표시');

            // Show immediate loading feedback for timer-triggered processing
            setIsManualSummaryLoading(true);

            // Trigger background processing first
            await processSummary();
            console.log('✅ 자동 타이머: 백그라운드 처리 완료');

            // Then refresh summary to get updated content
            await refreshSummary(meetingLogs.length);
          } catch (error) {
            console.error('❌ 자동 타이머 처리 실패:', error);
          } finally {
            setIsManualSummaryLoading(false);
          }
        };

        processAutoSummary();

        // Reset countdown
        setNextAnalysisCountdown(analysisInterval);
      }, analysisInterval * 1000); // Convert seconds to milliseconds
    }

    // Reset countdown when we start processing
    if (meetingLogs.length === 1) {
      setNextAnalysisCountdown(analysisInterval - 1); // Start countdown from interval - 1
    }

    return () => {
      if (analysisIntervalRef.current) {
        clearInterval(analysisIntervalRef.current);
      }
    };
  }, [meetingLogs.length, analysisInterval]); // Depend on both logs length and interval

  // Trigger captured context when summary is actually created/updated
  useEffect(() => {
    const currentSummary = summary?.organized_notes || '';
    const previousSummary = previousSummaryRef.current;

    // Trigger when we have a meaningful summary (regardless of previous state)
    if (currentSummary &&
        currentSummary.trim().length > 50 && // Minimum content length
        currentSummary !== '처리 중...' && // Not processing message
        currentSummary !== '아직 미팅 로그가 없습니다.' && // Not empty message
        previousSummary !== currentSummary) { // Summary actually changed

      console.log('📄 Meeting summary 생성/업데이트됨, captured context 트리거...');
      console.log('📊 Previous summary length:', previousSummary.length);
      console.log('📊 Current summary length:', currentSummary.length);
      console.log('📝 Meeting logs count:', meetingLogs.length);

      // Show immediate feedback that context analysis is starting
      setIsContextAnalyzing(true);

      // Trigger captured context when summary is ready
      refreshCapturedContext(meetingLogs.length).finally(() => {
        setIsContextAnalyzing(false);
      });

      // Also trigger strategic questions generation automatically
      console.log('📄 Meeting summary 업데이트됨, strategic questions도 자동 생성...');
      generateQuestions(meetingLogs.length).catch(error => {
        console.error('❌ Auto questions generation failed:', error);
      });
    }

    // Update the ref to track the current summary
    previousSummaryRef.current = currentSummary;
  }, [summary?.organized_notes, meetingLogs.length, refreshCapturedContext]);

  const addMeetingLog = async () => {
    if (!currentInput.trim() || isSubmitting) return;

    setIsSubmitting(true);
    const logContent = currentInput;
    setCurrentInput(''); // Clear immediately for better UX

    try {
      await addLog(logContent);
      toast.success('미팅 로그가 추가되었습니다');
    } catch (error) {
      toast.error('미팅 로그 추가에 실패했습니다');
      setCurrentInput(logContent); // Restore input on error
    } finally {
      setIsSubmitting(false);
    }
  };


  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey && !isSubmitting && !isComposing) {
      e.preventDefault();
      e.stopPropagation();
      addMeetingLog();
    }
  };

  const handleCompositionStart = () => {
    setIsComposing(true);
  };

  const handleCompositionEnd = () => {
    setIsComposing(false);
  };

  const handleManualSummarize = async () => {
    if (meetingLogs.length === 0) {
      toast.error('먼저 미팅 로그를 추가해주세요');
      return;
    }

    try {
      console.log('🔄 수동 요약 요청: 즉시 로딩 상태 표시');

      // Show immediate loading feedback
      setIsManualSummaryLoading(true);

      // Trigger background processing manually
      await processSummary();

      // Force refresh to get the updated content after processing
      await refreshSummary(undefined, true);

      // Reset countdown timer
      setNextAnalysisCountdown(analysisInterval);

      toast.success('미팅 요약이 업데이트되었습니다');
    } catch (error) {
      toast.error('미팅 요약 업데이트에 실패했습니다');
    } finally {
      setIsManualSummaryLoading(false);
    }
  };

  // Removed handleManualContextRefresh - context updates automatically when summary changes

  const handleIntervalChange = (value: string) => {
    if (value === 'custom') {
      setShowCustomInput(true);
    } else {
      setShowCustomInput(false);
      const intervalSeconds = parseInt(value) * 60; // Convert minutes to seconds
      setAnalysisInterval(intervalSeconds);
      setNextAnalysisCountdown(intervalSeconds);
      toast.success(`분석 간격이 ${parseInt(value)}분으로 설정되었습니다`);
    }
  };

  const handleCustomIntervalSubmit = () => {
    const minutes = parseInt(customInterval);
    if (isNaN(minutes) || minutes < 1 || minutes > 60) {
      toast.error('1분에서 60분 사이의 값을 입력해주세요');
      return;
    }

    const intervalSeconds = minutes * 60;
    setAnalysisInterval(intervalSeconds);
    setNextAnalysisCountdown(intervalSeconds);
    setShowCustomInput(false);
    setCustomInterval('');
    toast.success(`분석 간격이 ${minutes}분으로 설정되었습니다`);
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <Navigation />
      <div className="max-w-7xl mx-auto py-8 px-4 sm:px-6 lg:px-8">
        <Breadcrumb items={[{ label: 'Dashboard', current: true }]} />

        {/* Header */}
        <div className="mb-6">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div>
              <h1 className="text-2xl sm:text-3xl font-bold text-foreground">Dashboard</h1>
              <p className="text-muted-foreground mt-2 text-sm sm:text-base">
                Welcome back, {user?.name}. Here's your meeting overview.
              </p>
            </div>
          <div className="flex items-center gap-2 flex-wrap">
            <Button variant="outline" size="sm" asChild>
              <Link to="/clients" className="flex items-center gap-2">
                <Building className="h-4 w-4" />
                Clients
              </Link>
            </Button>
            <Button variant="outline" size="sm" asChild>
              <Link to="/prospect-research" className="flex items-center gap-2">
                <Search className="h-4 w-4" />
                Prospect Research
              </Link>
            </Button>
            <Button variant="default" size="sm" asChild>
              <Link to="/meeting-intelligence" className="flex items-center gap-2">
                <MessageSquare className="h-4 w-4" />
                Meeting Intelligence
              </Link>
            </Button>
          </div>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <Card>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">Total Clients</p>
                <p className="text-2xl font-bold">{clients.length}</p>
              </div>
              <Building className="h-8 w-8 text-blue-600" />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">Recent Meetings</p>
                <p className="text-2xl font-bold">{recentMeetings.length}</p>
              </div>
              <Calendar className="h-8 w-8 text-green-600" />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">Active Sessions</p>
                <p className="text-2xl font-bold">{isConnected ? '1' : '0'}</p>
              </div>
              <div className={`h-8 w-8 ${isConnected ? 'text-green-600' : 'text-red-600'}`}>
                {isConnected ? <Wifi className="h-8 w-8" /> : <WifiOff className="h-8 w-8" />}
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">Meeting Logs</p>
                <p className="text-2xl font-bold">{meetingLogs.length}</p>
              </div>
              <TrendingUp className="h-8 w-8 text-purple-600" />
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Quick Actions */}
      <div className="mb-6">
        <h2 className="text-lg font-semibold mb-4">Quick Actions</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <Card className="cursor-pointer hover:shadow-md transition-shadow" asChild>
            <Link to="/clients">
              <CardContent className="p-4">
                <div className="flex items-center gap-3">
                  <Building className="h-6 w-6 text-blue-600" />
                  <div>
                    <h3 className="font-medium">Manage Clients</h3>
                    <p className="text-sm text-muted-foreground">Add or edit client information</p>
                  </div>
                </div>
              </CardContent>
            </Link>
          </Card>

          <Card className="cursor-pointer hover:shadow-md transition-shadow" asChild>
            <Link to="/prospect-research">
              <CardContent className="p-4">
                <div className="flex items-center gap-3">
                  <Search className="h-6 w-6 text-green-600" />
                  <div>
                    <h3 className="font-medium">Research Prospects</h3>
                    <p className="text-sm text-muted-foreground">AI-powered company research</p>
                  </div>
                </div>
              </CardContent>
            </Link>
          </Card>

          <Card className="cursor-pointer hover:shadow-md transition-shadow" asChild>
            <Link to="/meeting-intelligence">
              <CardContent className="p-4">
                <div className="flex items-center gap-3">
                  <MessageSquare className="h-6 w-6 text-purple-600" />
                  <div>
                    <h3 className="font-medium">Meeting Intelligence</h3>
                    <p className="text-sm text-muted-foreground">Real-time meeting analysis</p>
                  </div>
                </div>
              </CardContent>
            </Link>
          </Card>
        </div>
      </div>

      {/* Recent Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Clients */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Building className="h-5 w-5" />
              Recent Clients
            </CardTitle>
          </CardHeader>
          <CardContent>
            {isLoading ? (
              <div className="space-y-3">
                {[...Array(3)].map((_, i) => (
                  <div key={i} className="flex items-center justify-between p-3 rounded-lg bg-muted animate-pulse">
                    <div className="flex items-center gap-3">
                      <div className="h-8 w-8 bg-gray-300 rounded"></div>
                      <div>
                        <div className="h-4 w-24 bg-gray-300 rounded mb-1"></div>
                        <div className="h-3 w-16 bg-gray-300 rounded"></div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : clients.length === 0 ? (
              <div className="text-center py-8">
                <Building className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                <p className="text-muted-foreground mb-4">No clients yet</p>
                <Button variant="outline" asChild>
                  <Link to="/clients">Add Your First Client</Link>
                </Button>
              </div>
            ) : (
              <div className="space-y-3">
                {clients.slice(0, 5).map((client) => (
                  <div key={client.id} className="flex items-center justify-between p-3 rounded-lg hover:bg-muted/50 transition-colors">
                    <div className="flex items-center gap-3">
                      <Building className="h-6 w-6 text-blue-600" />
                      <div>
                        <p className="font-medium">{client.name}</p>
                        {client.industry && (
                          <p className="text-sm text-muted-foreground">{client.industry}</p>
                        )}
                      </div>
                    </div>
                    <Badge variant="outline">{client.meeting_count || 0} meetings</Badge>
                  </div>
                ))}
                {clients.length > 5 && (
                  <Button variant="outline" asChild className="w-full mt-3">
                    <Link to="/clients">View All Clients</Link>
                  </Button>
                )}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Recent Meetings */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Calendar className="h-5 w-5" />
              Recent Meetings
            </CardTitle>
          </CardHeader>
          <CardContent>
            {isLoading ? (
              <div className="space-y-3">
                {[...Array(3)].map((_, i) => (
                  <div key={i} className="flex items-center justify-between p-3 rounded-lg bg-muted animate-pulse">
                    <div className="flex items-center gap-3">
                      <div className="h-8 w-8 bg-gray-300 rounded"></div>
                      <div>
                        <div className="h-4 w-32 bg-gray-300 rounded mb-1"></div>
                        <div className="h-3 w-20 bg-gray-300 rounded"></div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : recentMeetings.length === 0 ? (
              <div className="text-center py-8">
                <Calendar className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                <p className="text-muted-foreground mb-4">No meetings yet</p>
                <Button variant="outline" asChild>
                  <Link to="/clients">Schedule Your First Meeting</Link>
                </Button>
              </div>
            ) : (
              <div className="space-y-3">
                {recentMeetings.map((meeting) => (
                  <div key={meeting.id} className="flex items-center justify-between p-3 rounded-lg hover:bg-muted/50 transition-colors">
                    <div className="flex items-center gap-3">
                      <MessageSquare className="h-6 w-6 text-green-600" />
                      <div>
                        <p className="font-medium">{meeting.title}</p>
                        <p className="text-sm text-muted-foreground">
                          {meeting.meeting_date
                            ? new Date(meeting.meeting_date).toLocaleDateString()
                            : new Date(meeting.created_at).toLocaleDateString()
                          }
                        </p>
                      </div>
                    </div>
                    <Badge variant="outline">{meeting.meeting_data_count || 0} entries</Badge>
                  </div>
                ))}
                <Button variant="outline" asChild className="w-full mt-3">
                  <Link to="/clients">View All Meetings</Link>
                </Button>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
      
      <div className="flex-1 grid grid-cols-1 md:grid-cols-2 gap-4 sm:gap-6 max-h-[calc(100vh-200px)]">
        {/* Left Panel - Meeting Logs Input */}
        <div className="md:order-1">
          <Card className="h-full flex flex-col max-h-full">
            <CardHeader className="pb-4 flex-shrink-0">
              <CardTitle className="flex items-center gap-2">
                <MessageSquare className="h-5 w-5" />
                Meeting Logs
              </CardTitle>
            </CardHeader>
            <CardContent className="flex-1 flex flex-col gap-4 pb-4 min-h-0">
              <ScrollArea className="flex-1 max-h-[300px] border rounded-lg p-3" ref={scrollAreaRef}>
                {meetingLogs.length === 0 ? (
                  <p className="text-muted-foreground text-center py-4">
                    미팅 내용을 아래에 입력해주세요
                  </p>
                ) : (
                  <div className="space-y-3">
                    {meetingLogs.map((log) => (
                      <div key={log.id} className="bg-muted rounded-lg p-3">
                        <p className="text-sm">{log.content}</p>
                        <span className="text-xs text-muted-foreground">
                          {new Date(log.timestamp).toLocaleTimeString()}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </ScrollArea>
              <div className="flex gap-2">
                <Input
                  placeholder="미팅 로그를 한 줄씩 입력하세요"
                  value={currentInput}
                  onChange={(e) => setCurrentInput(e.target.value)}
                  onKeyDown={handleKeyDown}
                  onCompositionStart={handleCompositionStart}
                  onCompositionEnd={handleCompositionEnd}
                  className="flex-1"
                />
                <Button
                  onClick={addMeetingLog}
                  size="icon"
                  disabled={!currentInput.trim() || isSubmitting}
                >
                  <Send className="h-4 w-4" />
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Right Panel - Captured Context */}
        <div className="md:order-2">
          <Card className="h-full flex flex-col max-h-full">
            <CardHeader className="pb-4 flex-shrink-0">
              <CardTitle className="flex flex-col gap-3">
                <div className="flex items-center gap-2">
                  <FileText className="h-5 w-5" />
                  Captured Context
                  {(contextLoading || isContextAnalyzing) && <div className="h-2 w-2 bg-primary rounded-full animate-pulse" />}
                </div>
              </CardTitle>
            </CardHeader>
            <CardContent className="flex-1 pb-4 min-h-0">
              <ScrollArea className="h-full min-h-[200px] max-h-[400px] border rounded-lg p-3">
                {capturedContext && Object.keys(capturedContext).length > 0 ? (
                  <div className="space-y-4 pr-4">
                    {/* Debug captured context structure */}
                    {console.log('🔍 Captured Context object:', capturedContext)}
                    {console.log('🔍 Captured Context type:', typeof capturedContext)}
                    {console.log('🔍 Captured Context keys:', Object.keys(capturedContext || {}))}

                    {/* Technical Keywords */}
                    {capturedContext.technical_keywords && capturedContext.technical_keywords.length > 0 && (
                      <div>
                        <h4 className="text-sm font-semibold text-foreground mb-2">🔤 기술 키워드</h4>
                        <div className="space-y-2">
                          {capturedContext.technical_keywords.slice(0, 3).map((item, index) => (
                            <div key={index} className="border-l-2 border-blue-200 pl-3">
                              <div className="text-xs font-medium text-foreground">{item.term}</div>
                              <div className="text-xs text-muted-foreground mb-1">{item.definition}</div>
                              {item.customer_context && (
                                <div className="text-xs text-blue-600 mb-1">🔍 고객 맥락: {item.customer_context}</div>
                              )}
                              {item.understanding_tip && (
                                <div className="text-xs text-green-600">💡 {item.understanding_tip}</div>
                              )}
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Current Technical Environment */}
                    {capturedContext.technical_environment && (
                      <div>
                        <h4 className="text-sm font-semibold text-foreground mb-2">🏗️ 기술 환경</h4>
                        <div className="space-y-2">
                          {capturedContext.technical_environment.current_systems && (
                            <div className="border-l-2 border-green-200 pl-3">
                              <div className="text-xs font-medium text-foreground">현재 시스템</div>
                              <div className="text-xs text-muted-foreground">{capturedContext.technical_environment.current_systems}</div>
                            </div>
                          )}
                          {capturedContext.technical_environment.technical_challenges && (
                            <div className="border-l-2 border-orange-200 pl-3">
                              <div className="text-xs font-medium text-foreground">기술적 문제점</div>
                              <div className="text-xs text-muted-foreground">{capturedContext.technical_environment.technical_challenges}</div>
                            </div>
                          )}
                          {capturedContext.technical_environment.key_insights && capturedContext.technical_environment.key_insights.length > 0 && (
                            <div className="border-l-2 border-purple-200 pl-3">
                              <div className="text-xs font-medium text-foreground">핵심 인사이트</div>
                              <div className="space-y-1">
                                {capturedContext.technical_environment.key_insights.slice(0, 2).map((insight, idx) => (
                                  <div key={idx} className="text-xs text-muted-foreground">• {insight}</div>
                                ))}
                              </div>
                            </div>
                          )}
                        </div>
                      </div>
                    )}

                    {/* Sales Understanding Notes */}
                    {capturedContext.sales_understanding_notes && capturedContext.sales_understanding_notes.length > 0 && (
                      <div>
                        <h4 className="text-sm font-semibold text-foreground mb-2">💼 세일즈 이해 노트</h4>
                        <div className="space-y-1">
                          {capturedContext.sales_understanding_notes.slice(0, 3).map((note, index) => (
                            <div key={index} className="text-xs text-muted-foreground border-l-2 border-yellow-200 pl-3">
                              • {note}
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                ) : (contextLoading || isContextAnalyzing) ? (
                  <div className="text-center py-8">
                    <div className="flex items-center justify-center gap-2 mb-4">
                      <RefreshCw className="h-5 w-5 animate-spin text-primary" />
                      <span className="text-sm font-medium text-primary">컨텍스트 분석 중</span>
                    </div>
                    <div className="text-xs text-muted-foreground">
                      잠시만 기다려주세요. AI가 핵심 키워드와 맥락을 추출하고 있습니다.
                    </div>
                  </div>
                ) : meetingLogs.length === 0 ? (
                  <p className="text-muted-foreground text-center py-4">
                    미팅 로그를 추가하면 핵심 컨텍스트와 그에 대한 설명이 제공됩니다
                  </p>
                ) : !summary?.organized_notes || summary.organized_notes === '처리 중...' || summary.organized_notes === '아직 미팅 로그가 없습니다.' ? (
                  <p className="text-muted-foreground text-center py-4">
                    미팅 요약이 생성되면 컨텍스트가 자동으로 추출됩니다
                  </p>
                ) : (
                  <div className="text-muted-foreground text-center py-4">
                    <p>아직 포착된 중요 키워드나 맥락이 없습니다.</p>
                    <p className="text-xs mt-2">미팅 요약이 생성되면 자동으로 생성됩니다.</p>
                  </div>
                )}
              </ScrollArea>
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Bottom Panel - Questions and Summary */}
      <div className="mt-4 sm:mt-6 grid grid-cols-1 lg:grid-cols-2 gap-4 sm:gap-6">
        {/* Strategic Questions */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Zap className="h-5 w-5" />
              Strategic Questions
              {questionsLoading && <div className="h-2 w-2 bg-primary rounded-full animate-pulse" />}
            </CardTitle>
          </CardHeader>
          <CardContent>
            {questionsLoading ? (
              <div className="text-center py-8">
                <div className="flex items-center justify-center gap-2 mb-4">
                  <RefreshCw className="h-5 w-5 animate-spin text-primary" />
                  <span className="text-sm font-medium text-primary">전략적 질문 생성 중</span>
                </div>
                <div className="text-xs text-muted-foreground">
                  잠시만 기다려주세요. AI가 전략적 질문을 생성하고 있습니다.
                </div>
              </div>
            ) : (!questionsAnalysis || !questionsAnalysis.level_1_surface_questions) && analysisQuestions.length === 0 ? (
              <p className="text-muted-foreground text-center py-4">
                미팅 요약이 생성되면 전략적 질문이 자동으로 생성됩니다
              </p>
            ) : (
              <div className="space-y-4">
                {/* Show LLM-generated strategic questions by level if available */}
                {questionsAnalysis && (questionsAnalysis.level_1_surface_questions || questionsAnalysis.level_2_technical_questions || questionsAnalysis.level_3_strategic_questions) ? (
                  <>
                    {/* Level 1 - Surface Questions */}
                    {questionsAnalysis.level_1_surface_questions && questionsAnalysis.level_1_surface_questions.length > 0 && (
                      <div>
                        <h4 className="text-sm font-semibold text-blue-600 mb-2 flex items-center gap-1">
                          🔍 Level 1 - 기본 정보 확인
                        </h4>
                        <div className="space-y-2 ml-2">
                          {questionsAnalysis.level_1_surface_questions.map((question: string, index: number) => (
                            <div key={`l1-${index}`} className="flex items-start gap-2 border-l-2 border-blue-200 pl-3">
                              <span className="text-blue-600 font-medium text-xs">{index + 1}.</span>
                              <p className="text-sm text-foreground">{question}</p>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Level 2 - Technical Questions */}
                    {questionsAnalysis.level_2_technical_questions && questionsAnalysis.level_2_technical_questions.length > 0 && (
                      <div>
                        <h4 className="text-sm font-semibold text-orange-600 mb-2 flex items-center gap-1">
                          🔬 Level 2 - 기술적 심화
                        </h4>
                        <div className="space-y-2 ml-2">
                          {questionsAnalysis.level_2_technical_questions.map((question: string, index: number) => (
                            <div key={`l2-${index}`} className="flex items-start gap-2 border-l-2 border-orange-200 pl-3">
                              <span className="text-orange-600 font-medium text-xs">{index + 1}.</span>
                              <p className="text-sm text-foreground">{question}</p>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Level 3 - Strategic Questions */}
                    {questionsAnalysis.level_3_strategic_questions && questionsAnalysis.level_3_strategic_questions.length > 0 && (
                      <div>
                        <h4 className="text-sm font-semibold text-purple-600 mb-2 flex items-center gap-1">
                          🎯 Level 3 - 전략적 심화
                        </h4>
                        <div className="space-y-2 ml-2">
                          {questionsAnalysis.level_3_strategic_questions.map((question: string, index: number) => (
                            <div key={`l3-${index}`} className="flex items-start gap-2 border-l-2 border-purple-200 pl-3">
                              <span className="text-purple-600 font-medium text-xs">{index + 1}.</span>
                              <p className="text-sm text-foreground">{question}</p>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </>
                ) : (
                  /* Fallback to basic questions if LLM analysis not available */
                  <div className="space-y-2">
                    <h4 className="text-sm font-semibold text-muted-foreground mb-2">📝 기본 질문</h4>
                    {analysisQuestions.map((question, index) => (
                      <div key={index} className="flex items-start gap-2">
                        <span className="text-primary font-medium">{index + 1}.</span>
                        <p className="text-sm">{question}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Meeting Summary */}
        <Card>
          <CardHeader className="pb-4 flex-shrink-0">
            <CardTitle className="flex flex-col gap-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <FileText className="h-5 w-5" />
                  Meeting Summary
                  {(summaryLoading || isManualSummaryLoading) && (
                    <div className="flex items-center gap-1 text-primary">
                      <RefreshCw className="h-3 w-3 animate-spin" />
                      <span className="text-xs">처리 중</span>
                    </div>
                  )}
                </div>
                <Button
                  onClick={handleManualSummarize}
                  disabled={meetingLogs.length === 0 || summaryLoading || isManualSummaryLoading}
                  variant="outline"
                  size="sm"
                >
                  <RefreshCw className={`h-4 w-4 ${(summaryLoading || isManualSummaryLoading) ? 'animate-spin' : ''}`} />
                </Button>
              </div>
              {meetingLogs.length > 0 && (
                <div className="flex flex-col gap-2">
                  <div className="text-xs text-muted-foreground flex items-center gap-1">
                    <span className="hidden sm:inline">다음 자동 분석:</span>
                    <span className="sm:hidden">다음:</span>
                    <span className={`font-mono px-2 py-1 rounded-md ${
                      nextAnalysisCountdown <= 30
                        ? 'bg-red-100 text-red-600'
                        : nextAnalysisCountdown <= 60
                          ? 'bg-yellow-100 text-yellow-600'
                          : 'bg-green-100 text-green-600'
                    }`}>
                      {Math.floor(nextAnalysisCountdown / 60)}m {nextAnalysisCountdown % 60}s
                    </span>
                  </div>

                  {/* Analysis Interval Settings */}
                  <div className="flex items-center gap-2 text-xs">
                    <Clock className="h-3 w-3 text-muted-foreground" />
                    <span className="text-muted-foreground">분석 간격:</span>
                    <Select value={analysisInterval === 300 ? '5' : analysisInterval === 600 ? '10' : analysisInterval === 900 ? '15' : analysisInterval === 1200 ? '20' : 'custom'} onValueChange={handleIntervalChange}>
                      <SelectTrigger className="w-20 h-6 text-xs">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="5">5분</SelectItem>
                        <SelectItem value="10">10분</SelectItem>
                        <SelectItem value="15">15분</SelectItem>
                        <SelectItem value="20">20분</SelectItem>
                        <SelectItem value="custom">직접입력</SelectItem>
                      </SelectContent>
                    </Select>

                    {showCustomInput && (
                      <div className="flex items-center gap-1">
                        <Input
                          type="number"
                          placeholder="분"
                          value={customInterval}
                          onChange={(e) => setCustomInterval(e.target.value)}
                          className="w-16 h-6 text-xs"
                          min="1"
                          max="60"
                        />
                        <Button
                          onClick={handleCustomIntervalSubmit}
                          size="sm"
                          className="h-6 px-2 text-xs"
                        >
                          설정
                        </Button>
                      </div>
                    )}
                  </div>
                </div>
              )}
            </CardTitle>
          </CardHeader>
          <CardContent className="flex-1 pb-4 min-h-0">
            <div className="h-full min-h-[200px] max-h-[400px] border rounded-lg overflow-y-auto">
              <div className="p-3">
                {(summaryLoading || isManualSummaryLoading) ? (
                  <div className="text-center py-8">
                    <div className="flex items-center justify-center gap-2 mb-4">
                      <RefreshCw className="h-5 w-5 animate-spin text-primary" />
                      <span className="text-sm font-medium text-primary">미팅 요약 생성 중</span>
                    </div>
                    <div className="text-xs text-muted-foreground">
                      잠시만 기다려주세요. AI가 미팅 내용을 분석하고 있습니다.
                    </div>
                  </div>
                ) : summary?.organized_notes ? (
                  <div className="space-y-2">
                    {/* Show custom message for initial logs waiting period */}
                    {summary.organized_notes.includes('충분한 미팅 로그를 쌓기 위해') ? (
                      <div className="text-center py-8">
                        <div className="text-sm text-muted-foreground mb-4">
                          {summary.organized_notes}
                        </div>
                        <div className="text-lg font-mono text-primary">
                          ⏱️ {Math.floor(nextAnalysisCountdown / 60)}분 {nextAnalysisCountdown % 60}초 남음
                        </div>
                        <div className="text-xs text-muted-foreground mt-2">
                          또는 수동 새로고침 버튼을 누르세요
                        </div>
                      </div>
                    ) : (
                      <>
                        <div className="text-sm whitespace-pre-wrap leading-relaxed break-words overflow-wrap-break-word">
                          {summary.organized_notes}
                        </div>
                        <div className="text-xs text-muted-foreground pt-2 border-t sticky bottom-0 bg-background">
                          마지막 업데이트: {new Date(summary.last_updated).toLocaleTimeString()} |
                          로그 개수: {summary.logs_count}개 | 5분마다 자동 업데이트
                        </div>
                      </>
                    )}
                  </div>
                ) : (
                  <p className="text-muted-foreground text-center py-4">
                    미팅 로그를 추가하면 요약이 자동으로 생성됩니다
                  </p>
                )}
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
      </div>
    </div>
  );
}