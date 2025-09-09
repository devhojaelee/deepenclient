import { NextRequest, NextResponse } from 'next/server';

// Mock research data
const mockResearch: any = {};

export async function GET(
  request: NextRequest,
  { params }: { params: { id: string } }
) {
  try {
    const authHeader = request.headers.get('authorization');
    if (!authHeader || !authHeader.startsWith('Bearer ')) {
      return NextResponse.json({ error: 'Authentication required' }, { status: 401 });
    }

    const customerId = params.id;
    const research = mockResearch[customerId] || null;

    return NextResponse.json({
      success: true,
      research
    });

  } catch (error) {
    console.error('Get research error:', error);
    return NextResponse.json({ 
      error: 'Failed to fetch research' 
    }, { status: 500 });
  }
}