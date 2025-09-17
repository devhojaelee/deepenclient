import { useState, useEffect, useRef } from 'react';
import { Send, MessageSquare, FileText, Zap, Wifi, WifiOff, RefreshCw } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Separator } from '@/components/ui/separator';
import { useAPI, useMeetingLogs, useMeetingSummary, useQuestions, useAnalysis, useCapturedContext } from '@/lib/api';
import toast from 'react-hot-toast';

export default function Dashboard() {
  const [currentInput, setCurrentInput] = useState('');
  const [nextAnalysisCountdown, setNextAnalysisCountdown] = useState(300); // 5 minutes = 300 seconds
  const [nextContextCountdown, setNextContextCountdown] = useState(30); // 30 seconds = 30 seconds
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isComposing, setIsComposing] = useState(false);
  const scrollAreaRef = useRef<HTMLDivElement>(null);
  const countdownIntervalRef = useRef<NodeJS.Timeout | null>(null);
  const contextCountdownIntervalRef = useRef<NodeJS.Timeout | null>(null);
  const analysisIntervalRef = useRef<NodeJS.Timeout | null>(null);
  const contextAnalysisIntervalRef = useRef<NodeJS.Timeout | null>(null);

  // API hooks
  const { isConnected, sessionId } = useAPI();
  const { logs: meetingLogs, isLoading: logsLoading, addLog, lastLogsCount } = useMeetingLogs();
  const { summary, isLoading: summaryLoading, refreshSummary } = useMeetingSummary();
  const { questions: analysisQuestions, isLoading: questionsLoading, generateQuestions } = useQuestions();
  const { analysis, isLoading: analysisLoading, refreshAnalysis } = useAnalysis();
  const { capturedContext, isLoading: contextLoading, refreshCapturedContext } = useCapturedContext();

  // Auto-scroll to bottom when new messages are added
  useEffect(() => {
    if (scrollAreaRef.current) {
      scrollAreaRef.current.scrollTop = scrollAreaRef.current.scrollHeight;
    }
  }, [meetingLogs]);

  // Initialize all data when API connection is established
  useEffect(() => {
    if (isConnected && sessionId) {
      console.log('🔄 API connected, refreshing all data...', { sessionId });
      // Refresh all data when connection is established (e.g., after browser refresh)
      refreshSummary();
      refreshCapturedContext();
    }
  }, [isConnected, sessionId]);

  // Initialize data on component mount if we have existing meeting logs
  useEffect(() => {
    console.log('🔄 Initial data loading effect triggered', {
      logsLength: meetingLogs.length,
      hasAnalysis: !!analysis
    });

    // Only run initial load once when component mounts and we have existing logs
    if (meetingLogs.length >= 2 && capturedContext === null) {
      console.log('🚀 Loading initial captured context data...');
      // Force refresh by not passing logs count to bypass optimization on initial load
      refreshCapturedContext();
    }
  }, [meetingLogs.length, capturedContext]); // Dependency on capturedContext to prevent re-runs

  // Countdown timer effect for meeting summary (5 minutes)
  useEffect(() => {
    if (meetingLogs.length === 0) {
      setNextAnalysisCountdown(300);
      return;
    }

    // Start countdown timer
    if (countdownIntervalRef.current) {
      clearInterval(countdownIntervalRef.current);
    }

    countdownIntervalRef.current = setInterval(() => {
      setNextAnalysisCountdown((prev) => {
        if (prev <= 1) {
          return 300; // Reset to 300 (5 minutes) when it reaches 0
        }
        return prev - 1;
      });
    }, 1000);

    return () => {
      if (countdownIntervalRef.current) {
        clearInterval(countdownIntervalRef.current);
      }
    };
  }, [meetingLogs.length]);

  // Countdown timer effect for captured context (30 seconds)
  useEffect(() => {
    if (meetingLogs.length < 2) {
      setNextContextCountdown(30);
      return;
    }

    // Start context countdown timer
    if (contextCountdownIntervalRef.current) {
      clearInterval(contextCountdownIntervalRef.current);
    }

    contextCountdownIntervalRef.current = setInterval(() => {
      setNextContextCountdown((prev) => {
        if (prev <= 1) {
          return 30; // Reset to 30 seconds when it reaches 0
        }
        return prev - 1;
      });
    }, 1000);

    return () => {
      if (contextCountdownIntervalRef.current) {
        clearInterval(contextCountdownIntervalRef.current);
      }
    };
  }, [meetingLogs.length]);

  // Auto-update meeting summary every 5 minutes
  useEffect(() => {
    if (meetingLogs.length === 0) return;

    // Only start processing if we have enough content (2+ logs)
    if (meetingLogs.length >= 2) {
      // Initial summary update (non-blocking) - pass current logs count
      refreshSummary(meetingLogs.length);

      // Trigger background processing for meaningful analysis
      setTimeout(() => {
        fetch('http://localhost:8000/api/process-summary', { method: 'POST' })
          .catch(console.error);
      }, 1000); // Wait 1 second for better performance
    }

    // Set up 5-minute interval only if we have enough content
    if (meetingLogs.length >= 2) {
      if (analysisIntervalRef.current) {
        clearInterval(analysisIntervalRef.current);
      }

      analysisIntervalRef.current = setInterval(() => {
        // Regular summary refresh (non-blocking) - pass current logs count
        refreshSummary(meetingLogs.length);

        // Trigger background processing if needed
        fetch('http://localhost:8000/api/process-summary', { method: 'POST' })
          .catch(console.error);

        // Reset countdown
        setNextAnalysisCountdown(300);
      }, 300000); // 300000ms = 5 minutes
    }

    // Reset countdown when we reach the threshold
    if (meetingLogs.length === 2) {
      setNextAnalysisCountdown(299); // 299 seconds since we wait 1 second
      setNextContextCountdown(29); // 29 seconds since we wait 1 second
    }

    return () => {
      if (analysisIntervalRef.current) {
        clearInterval(analysisIntervalRef.current);
      }
    };
  }, [meetingLogs.length]); // Only depend on logs length, not the function

  // Auto-refresh captured context analysis every 30 seconds
  useEffect(() => {
    console.log('🔄 Context analysis effect triggered, logs count:', meetingLogs.length);

    if (meetingLogs.length < 2) {
      console.log('⏭️ Not enough logs for context analysis');
      return;
    }

    // Clear existing interval
    if (contextAnalysisIntervalRef.current) {
      clearInterval(contextAnalysisIntervalRef.current);
    }

    console.log('⏰ Setting up 30-second context analysis interval');

    // Set up 30-second interval for captured context
    contextAnalysisIntervalRef.current = setInterval(() => {
      console.log('🔄 30-second interval triggered, refreshing captured context...');
      refreshCapturedContext(meetingLogs.length);
      // Reset context countdown when captured context runs
      setNextContextCountdown(30);
    }, 30000); // 30000ms = 30 seconds

    return () => {
      if (contextAnalysisIntervalRef.current) {
        clearInterval(contextAnalysisIntervalRef.current);
      }
    };
  }, [meetingLogs.length]); // Only depend on logs length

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

  const handleGenerateQuestions = async () => {
    if (meetingLogs.length === 0) {
      toast.error('먼저 미팅 로그를 추가해주세요');
      return;
    }

    try {
      await generateQuestions(meetingLogs.length);
      toast.success('전략적 질문이 생성되었습니다');
    } catch (error) {
      toast.error('질문 생성에 실패했습니다');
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
      // Trigger background processing manually
      await fetch('http://localhost:8000/api/process-summary', { method: 'POST' });

      // Refresh summary after processing - force refresh by not passing logs count
      await refreshSummary();

      // Reset countdown timer
      setNextAnalysisCountdown(300);

      toast.success('미팅 요약이 업데이트되었습니다');
    } catch (error) {
      toast.error('미팅 요약 업데이트에 실패했습니다');
    }
  };

  const handleManualContextRefresh = async () => {
    if (meetingLogs.length === 0) {
      toast.error('먼저 미팅 로그를 추가해주세요');
      return;
    }

    console.log('🔄 Manual context refresh triggered');

    try {
      // Force refresh by not passing logs count - this bypasses the optimization
      await refreshAnalysis();

      // Reset context countdown timer
      setNextContextCountdown(30);

      toast.success('컨텍스트 분석이 업데이트되었습니다');
    } catch (error) {
      console.error('❌ Manual context refresh failed:', error);
      toast.error('컨텍스트 분석 업데이트에 실패했습니다');
    }
  };

  return (
    <div className="container mx-auto p-4 sm:p-6 min-h-screen flex flex-col">
      <div className="mb-4 sm:mb-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl sm:text-3xl font-bold text-foreground">DeepenClient</h1>
            <p className="text-muted-foreground mt-2 text-sm sm:text-base">Fill your tech gap fast with AI</p>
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
            {sessionId && (
              <span className="text-xs text-muted-foreground">
                Session: {sessionId.slice(0, 8)}...
              </span>
            )}
          </div>
        </div>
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
                    미팅 내용을 아래에 입력해주세요...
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
                  placeholder="미팅 로그를 한 줄씩 입력하세요..."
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
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <FileText className="h-5 w-5" />
                    Captured Context
                    {analysisLoading && <div className="h-2 w-2 bg-primary rounded-full animate-pulse" />}
                  </div>
                  <Button
                    onClick={handleManualContextRefresh}
                    disabled={meetingLogs.length === 0 || analysisLoading}
                    variant="outline"
                    size="sm"
                  >
                    <RefreshCw className={`h-4 w-4 ${analysisLoading ? 'animate-spin' : ''}`} />
                  </Button>
                </div>
                {meetingLogs.length >= 2 && (
                  <div className="text-xs text-muted-foreground flex items-center gap-1">
                    <span className="hidden sm:inline">다음 자동 분석:</span>
                    <span className="sm:hidden">다음:</span>
                    <span className={`font-mono px-2 py-1 rounded-md ${
                      nextContextCountdown <= 5
                        ? 'bg-red-100 text-red-600'
                        : nextContextCountdown <= 10
                          ? 'bg-yellow-100 text-yellow-600'
                          : 'bg-green-100 text-green-600'
                    }`}>
                      {nextContextCountdown}s
                    </span>
                  </div>
                )}
              </CardTitle>
            </CardHeader>
            <CardContent className="flex-1 pb-4 min-h-0">
              <ScrollArea className="h-full min-h-[200px] max-h-[400px] border rounded-lg p-3">
                {analysis ? (
                  <div className="space-y-4 pr-4">
                    {/* Debug analysis structure */}
                    {console.log('🔍 Analysis object:', analysis)}

                    {/* Current System Hypothesis */}
                    {analysis.technical_analysis?.current_system_hypothesis && (
                      <div>
                        <h4 className="text-sm font-semibold text-foreground mb-2">🏗️ 현재 시스템 추정</h4>
                        <p className="text-xs text-muted-foreground mb-3">
                          {analysis.technical_analysis.current_system_hypothesis}
                        </p>
                      </div>
                    )}

                    {/* Keyword Glossary */}
                    {analysis.keyword_glossary && analysis.keyword_glossary.length > 0 && (
                      <div>
                        <h4 className="text-sm font-semibold text-foreground mb-2">📖 키워드 사전</h4>
                        <div className="space-y-2">
                          {analysis.keyword_glossary.slice(0, 3).map((item, index) => (
                            <div key={index} className="border-l-2 border-blue-200 pl-3">
                              <div className="text-xs font-medium text-foreground">{item.term}</div>
                              <div className="text-xs text-muted-foreground">{item.definition}</div>
                              {item.understanding_tip && (
                                <div className="text-xs text-blue-600 mt-1">💡 {item.understanding_tip}</div>
                              )}
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Technical Explanations for Sales */}
                    {analysis.technical_analysis?.technical_explanations_for_sales &&
                     analysis.technical_analysis.technical_explanations_for_sales.length > 0 && (
                      <div>
                        <h4 className="text-sm font-semibold text-foreground mb-2">🔧 세일즈 가이드</h4>
                        <div className="space-y-2">
                          {analysis.technical_analysis.technical_explanations_for_sales.slice(0, 2).map((item, index) => (
                            <div key={index} className="border-l-2 border-green-200 pl-3">
                              <div className="text-xs font-medium text-foreground">[{item.technical_concept}]</div>
                              <div className="text-xs text-muted-foreground mb-1">{item.simple_explanation}</div>
                              <div className="text-xs text-green-600">🔍 {item.business_context}</div>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Information Depth Assessment */}
                    {analysis.adaptive_questions?.information_depth_assessment && (
                      <div>
                        <h4 className="text-sm font-semibold text-foreground mb-2">📊 정보 수집 현황</h4>
                        <div className="text-xs text-muted-foreground">
                          {analysis.adaptive_questions.information_depth_assessment.includes('초기') && '🌱 초기 단계'}
                          {analysis.adaptive_questions.information_depth_assessment.includes('중간') && '🌿 중간 단계'}
                          {analysis.adaptive_questions.information_depth_assessment.includes('심화') && '🌳 심화 단계'}
                        </div>
                      </div>
                    )}
                  </div>
                ) : meetingLogs.length === 0 ? (
                  <p className="text-muted-foreground text-center py-4">
                    미팅 로그를 추가하면 핵심 컨텍스트가 자동으로 추출됩니다...
                  </p>
                ) : (
                  <p className="text-muted-foreground text-center py-4">
                    아직 포착된 중요 키워드나 맥락이 없습니다.
                  </p>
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
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
              <CardTitle className="flex items-center gap-2">
                <Zap className="h-5 w-5" />
                Strategic Questions
              </CardTitle>
              <Button
                onClick={handleGenerateQuestions}
                disabled={meetingLogs.length === 0 || questionsLoading}
                variant="default"
                className="w-full sm:w-auto"
              >
                {questionsLoading ? '질문 생성 중...' : "질문 생성"}
              </Button>
            </div>
          </CardHeader>
          <CardContent>
            {analysisQuestions.length === 0 ? (
              <p className="text-muted-foreground text-center py-4">
                "질문 생성" 버튼을 클릭하면 전략적 질문이 생성됩니다
              </p>
            ) : (
              <div className="space-y-2">
                {analysisQuestions.map((question, index) => (
                  <div key={index} className="flex items-start gap-2">
                    <span className="text-primary font-medium">{index + 1}.</span>
                    <p className="text-sm">{question}</p>
                  </div>
                ))}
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
                  {summaryLoading && <div className="h-2 w-2 bg-primary rounded-full animate-pulse" />}
                </div>
                <Button
                  onClick={handleManualSummarize}
                  disabled={meetingLogs.length === 0 || summaryLoading}
                  variant="outline"
                  size="sm"
                >
                  <RefreshCw className={`h-4 w-4 ${summaryLoading ? 'animate-spin' : ''}`} />
                </Button>
              </div>
              {meetingLogs.length > 0 && (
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
              )}
            </CardTitle>
          </CardHeader>
          <CardContent className="flex-1 pb-4 min-h-0">
            <ScrollArea className="h-full min-h-[200px] max-h-[400px] border rounded-lg p-3">
              {summary?.organized_notes ? (
                <div className="space-y-2 pr-4">
                  <p className="text-sm whitespace-pre-wrap leading-relaxed">{summary.organized_notes}</p>
                  <p className="text-xs text-muted-foreground pt-2 border-t">
                    마지막 업데이트: {new Date(summary.last_updated).toLocaleTimeString()} |
                    로그 개수: {summary.logs_count}개 | 5분마다 자동 업데이트
                  </p>
                </div>
              ) : (
                <p className="text-muted-foreground text-center py-4">
                  미팅 로그를 추가하면 요약이 자동으로 생성됩니다...
                </p>
              )}
            </ScrollArea>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}