import { Card, CardContent } from '@/components/ui/card'
import { Progress } from '@/components/ui/progress'
import { Brain, Search, BarChart3, Users, Target } from 'lucide-react'

interface AnalysisLoadingProps {
  isVisible: boolean
  progress?: number
  currentStep?: string
}

export function AnalysisLoading({ isVisible, progress = 0, currentStep }: AnalysisLoadingProps) {
  const steps = [
    { icon: Search, label: '데이터 수집 중...', description: 'Tavily API를 통해 회사 정보 수집' },
    { icon: BarChart3, label: '산업 분석 중...', description: 'GPT-4를 활용한 업계 동향 분석' },
    { icon: Users, label: 'HR 정보 분석 중...', description: '채용 동향 및 조직 구조 분석' },
    { icon: Target, label: '재무 분석 중...', description: '재무 성과 및 투자 정보 분석' },
    { icon: Brain, label: '종합 전략 수립 중...', description: 'AI 전략가가 최종 인사이트 생성' }
  ]

  if (!isVisible) return null

  return (
    <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50">
      <Card className="w-full max-w-md mx-4">
        <CardContent className="p-8">
          <div className="text-center space-y-6">
            {/* 메인 스피너 */}
            <div className="relative">
              <div className="w-16 h-16 border-4 border-primary/20 border-t-primary rounded-full animate-spin mx-auto" />
              <Brain className="w-8 h-8 text-primary absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2" />
            </div>
            
            {/* 메인 제목 */}
            <div>
              <h3 className="text-xl font-semibold text-foreground mb-2">
                AI 에이전트 분석 진행 중
              </h3>
              <p className="text-sm text-muted-foreground">
                다중 전문가 AI가 심층 분석을 수행하고 있습니다
              </p>
            </div>

            {/* 진행률 바 */}
            <div className="space-y-2">
              <Progress value={progress} className="w-full" />
              <p className="text-xs text-muted-foreground">
                {Math.round(progress)}% 완료
              </p>
            </div>

            {/* 현재 단계 */}
            {currentStep && (
              <div className="bg-muted/50 rounded-lg p-4 space-y-3">
                <p className="font-medium text-foreground">{currentStep}</p>
                
                {/* 단계별 아이콘 표시 */}
                <div className="flex justify-center space-x-4">
                  {steps.map((step, index) => {
                    const isActive = step.label === currentStep
                    const isCompleted = progress > (index + 1) * 20
                    const Icon = step.icon
                    
                    return (
                      <div
                        key={step.label}
                        className={`p-2 rounded-full transition-colors ${
                          isActive 
                            ? 'bg-primary text-primary-foreground animate-pulse' 
                            : isCompleted
                            ? 'bg-green-500 text-white'
                            : 'bg-muted text-muted-foreground'
                        }`}
                      >
                        <Icon className="w-4 h-4" />
                      </div>
                    )
                  })}
                </div>
              </div>
            )}

            {/* 예상 시간 */}
            <div className="text-xs text-muted-foreground space-y-1">
              <p>예상 소요 시간: 2-3분</p>
              <p>분석이 완료되면 자동으로 결과 페이지로 이동합니다</p>
            </div>

            {/* 애니메이션 점들 */}
            <div className="flex justify-center space-x-2">
              <div className="w-2 h-2 bg-primary rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
              <div className="w-2 h-2 bg-primary rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
              <div className="w-2 h-2 bg-primary rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}