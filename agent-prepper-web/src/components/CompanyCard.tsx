import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Building, Calendar, ArrowRight } from 'lucide-react'
import Link from 'next/link'

interface CompanyCardProps {
  company: {
    id: number
    company_name: string
    industry: string
    updated_at: string
    sales_insight?: string
    narrative_report?: string
  }
}

export function CompanyCard({ company }: CompanyCardProps) {
  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('ko-KR', {
      year: 'numeric',
      month: 'long',
      day: 'numeric'
    })
  }

  const getPreview = () => {
    const insight = company.sales_insight || company.narrative_report || ''
    return insight.length > 150 ? insight.substring(0, 150) + '...' : insight
  }

  return (
    <Card className="hover:shadow-lg transition-shadow duration-200">
      <CardHeader>
        <div className="flex items-start justify-between">
          <div className="flex items-center space-x-2">
            <Building className="w-5 h-5 text-primary" />
            <CardTitle className="text-lg">{company.company_name}</CardTitle>
          </div>
          <Badge variant="secondary" className="text-xs">
            {company.industry}
          </Badge>
        </div>
      </CardHeader>
      <CardContent>
        <div className="space-y-4">
          {/* 분석 미리보기 */}
          {getPreview() && (
            <div>
              <p className="text-sm text-muted-foreground mb-2">분석 요약</p>
              <p className="text-sm leading-relaxed">{getPreview()}</p>
            </div>
          )}
          
          {/* 분석일 */}
          <div className="flex items-center space-x-2 text-sm text-muted-foreground">
            <Calendar className="w-4 h-4" />
            <span>분석일: {formatDate(company.updated_at)}</span>
          </div>
          
          {/* 상세 보기 버튼 */}
          <Button asChild className="w-full">
            <Link href={`/company/${company.id}`} className="flex items-center justify-center space-x-2">
              <span>상세 분석 보기</span>
              <ArrowRight className="w-4 h-4" />
            </Link>
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}