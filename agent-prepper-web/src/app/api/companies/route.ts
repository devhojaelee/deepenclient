import { NextRequest, NextResponse } from 'next/server';
import { getDatabase } from '@/lib/database';
import { validateUserAccess } from '@/lib/auth';

interface Company {
  id: number;
  company_name: string;
  industry: string;
  updated_at: string;
  sales_insight?: string;
  narrative_report?: string;
  industry_summary?: string;
  financial_summary?: string;
  industry_report?: any;
  financial_report?: any;
  hr_report?: any;
}

export async function GET(request: NextRequest) {
  try {
    // Validate user authentication
    const authResult = await validateUserAccess(request);
    if (!authResult.success) {
      return NextResponse.json({ error: authResult.error }, { status: 401 });
    }

    const userId = authResult.userId!;
    const db = getDatabase();

    // Get companies for this specific user only
    const companies = db.getCompaniesByUser(userId);

    const formattedCompanies = companies.map(company => ({
      id: company.id,
      company_name: company.company_name,
      industry: company.industry,
      updated_at: company.updated_at,
      sales_insight: company.sales_insight,
      narrative_report: company.narrative_report,
      industry_summary: company.industry_summary,
      financial_summary: company.financial_summary,
      industry_report: company.industry_report,
      financial_report: company.financial_report,
      hr_report: company.hr_report
    }));

    return NextResponse.json({
      success: true,
      companies: formattedCompanies
    });

  } catch (error) {
    console.error('Companies API Error:', error);
    return NextResponse.json({ 
      error: 'Internal server error', 
      details: error instanceof Error ? error.message : 'Unknown error' 
    }, { status: 500 });
  }
}