import { useState, useEffect, useRef } from 'react';
import { Send, MessageSquare, FileText, Zap, Wifi, WifiOff, RefreshCw } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Separator } from '@/components/ui/separator';
import { useAPI, useMeetingLogs, useMeetingSummary, useQuestions } from '@/lib/api';
import toast from 'react-hot-toast';

export default function Dashboard() {
  const [currentInput, setCurrentInput] = useState('');
  const [nextAnalysisCountdown, setNextAnalysisCountdown] = useState(300); // 5 minutes = 300 seconds
  const scrollAreaRef = useRef<HTMLDivElement>(null);
  const countdownIntervalRef = useRef<NodeJS.Timeout | null>(null);
  const analysisIntervalRef = useRef<NodeJS.Timeout | null>(null);

  // API hooks
  const { isConnected, sessionId } = useAPI();
  const { logs: meetingLogs, isLoading: logsLoading, addLog } = useMeetingLogs();
  const { summary, isLoading: summaryLoading, refreshSummary } = useMeetingSummary();
  const { questions: analysisQuestions, isLoading: questionsLoading, generateQuestions } = useQuestions();

  // Auto-scroll to bottom when new messages are added
  useEffect(() => {
    if (scrollAreaRef.current) {
      scrollAreaRef.current.scrollTop = scrollAreaRef.current.scrollHeight;
    }
  }, [meetingLogs]);

  // Countdown timer effect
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

  // Auto-update meeting summary every 5 minutes
  useEffect(() => {
    if (meetingLogs.length === 0) return;

    // Initial summary update (non-blocking)
    refreshSummary();

    // Trigger background processing on first log
    if (meetingLogs.length === 1) {
      setTimeout(() => {
        fetch('http://localhost:8000/api/process-summary', { method: 'POST' })
          .catch(console.error);
      }, 2000); // Wait 2 seconds after first log
      
      // Reset countdown when first log is added
      setNextAnalysisCountdown(298); // 298 seconds since we wait 2 seconds
    }

    if (analysisIntervalRef.current) {
      clearInterval(analysisIntervalRef.current);
    }

    analysisIntervalRef.current = setInterval(() => {
      // Regular summary refresh (non-blocking)
      refreshSummary();
      
      // Trigger background processing if needed
      fetch('http://localhost:8000/api/process-summary', { method: 'POST' })
        .catch(console.error);
      
      // Reset countdown
      setNextAnalysisCountdown(300);
    }, 300000); // 300000ms = 5 minutes

    return () => {
      if (analysisIntervalRef.current) {
        clearInterval(analysisIntervalRef.current);
      }
    };
  }, [meetingLogs.length]); // Only depend on logs length, not the function

  const addMeetingLog = async () => {
    if (!currentInput.trim()) return;

    const logContent = currentInput;
    setCurrentInput(''); // Clear immediately for better UX
    
    try {
      await addLog(logContent);
      toast.success('Meeting log added');
    } catch (error) {
      toast.error('Failed to add meeting log');
      setCurrentInput(logContent); // Restore input on error
    }
  };

  const handleGenerateQuestions = async () => {
    if (meetingLogs.length === 0) {
      toast.error('Add some meeting logs first');
      return;
    }

    try {
      await generateQuestions();
      toast.success('Questions generated successfully');
    } catch (error) {
      toast.error('Failed to generate questions');
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      addMeetingLog();
    }
  };

  const handleManualSummarize = async () => {
    if (meetingLogs.length === 0) {
      toast.error('Add some meeting logs first');
      return;
    }

    try {
      // Trigger background processing manually
      await fetch('http://localhost:8000/api/process-summary', { method: 'POST' });
      
      // Refresh summary after processing
      await refreshSummary();
      
      // Reset countdown timer
      setNextAnalysisCountdown(300);
      
      toast.success('Summary updated successfully');
    } catch (error) {
      toast.error('Failed to update summary');
    }
  };

  return (
    <div className="container mx-auto p-4 sm:p-6 min-h-screen flex flex-col">
      <div className="mb-4 sm:mb-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl sm:text-3xl font-bold text-foreground">DeepenClient Web</h1>
            <p className="text-muted-foreground mt-2 text-sm sm:text-base">Real-time AI Pre-Sales Engineering Agent</p>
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
      
      <div className="flex-1 grid grid-cols-1 md:grid-cols-2 gap-4 sm:gap-6 md:max-h-[calc(100vh-200px)]">
        {/* Left Panel - Meeting Logs Input */}
        <div className="md:order-1">
          <Card className="h-full flex flex-col">
            <CardHeader className="pb-4">
              <CardTitle className="flex items-center gap-2">
                <MessageSquare className="h-5 w-5" />
                Meeting Logs
              </CardTitle>
            </CardHeader>
            <CardContent className="flex-1 flex flex-col gap-4 pb-4">
              <ScrollArea className="flex-1 min-h-[200px] border rounded-lg p-4" ref={scrollAreaRef}>
                {meetingLogs.length === 0 ? (
                  <p className="text-muted-foreground text-center py-8">
                    Start typing meeting logs below...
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
                  placeholder="Enter meeting log line by line..."
                  value={currentInput}
                  onChange={(e) => setCurrentInput(e.target.value)}
                  onKeyDown={handleKeyDown}
                  className="flex-1"
                />
                <Button onClick={addMeetingLog} size="icon" disabled={!currentInput.trim()}>
                  <Send className="h-4 w-4" />
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Right Panel - Meeting Summary */}
        <div className="md:order-2">
          <Card className="h-full flex flex-col">
            <CardHeader className="pb-4">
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
                    <span className="hidden sm:inline">Next auto-analysis in:</span>
                    <span className="sm:hidden">Next:</span>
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
            <CardContent className="flex-1 pb-4">
              <ScrollArea className="h-full min-h-[200px] border rounded-lg p-4">
                {summary?.organized_notes ? (
                  <div className="space-y-2">
                    <p className="text-sm whitespace-pre-wrap">{summary.organized_notes}</p>
                    <p className="text-xs text-muted-foreground">
                      Last updated: {new Date(summary.last_updated).toLocaleTimeString()} | 
                      Logs: {summary.logs_count} | Auto-updates every 5min
                    </p>
                  </div>
                ) : (
                  <p className="text-muted-foreground text-center py-8">
                    Summary will appear after adding meeting logs...
                  </p>
                )}
              </ScrollArea>
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Bottom Panel - Questions */}
      <div className="mt-4 sm:mt-6">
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
                {questionsLoading ? 'Analyzing...' : "Let's Dig"}
              </Button>
            </div>
          </CardHeader>
          <CardContent>
            {analysisQuestions.length === 0 ? (
              <p className="text-muted-foreground text-center py-4">
                Click "Let's Dig" to generate strategic questions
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
      </div>
    </div>
  );
}