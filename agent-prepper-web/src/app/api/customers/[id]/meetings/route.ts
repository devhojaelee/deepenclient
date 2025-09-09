import { NextRequest, NextResponse } from 'next/server';

// Mock meetings data
const mockMeetings: any = {};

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
    const meetings = mockMeetings[customerId] || [];

    return NextResponse.json({
      success: true,
      meetings
    });

  } catch (error) {
    console.error('Get meetings error:', error);
    return NextResponse.json({ 
      error: 'Failed to fetch meetings' 
    }, { status: 500 });
  }
}