import { NextRequest, NextResponse } from 'next/server';
import { getDatabase } from '@/lib/database';
import { validateUserAccess } from '@/lib/auth';

export async function GET(request: NextRequest) {
  try {
    // Validate user authentication
    const authResult = await validateUserAccess(request);
    if (!authResult.success) {
      return NextResponse.json({ error: authResult.error }, { status: 401 });
    }

    const userId = authResult.userId!;
    const db = getDatabase();

    // Get meetings for this specific user only
    const meetings = db.getMeetingLogsByUser(userId);

    return NextResponse.json({
      success: true,
      meetings: meetings
    });

  } catch (error) {
    console.error('Get meetings error:', error);
    return NextResponse.json({ 
      error: 'Failed to fetch meetings' 
    }, { status: 500 });
  }
}

export async function POST(request: NextRequest) {
  try {
    // Validate user authentication
    const authResult = await validateUserAccess(request);
    if (!authResult.success) {
      return NextResponse.json({ error: authResult.error }, { status: 401 });
    }

    const userId = authResult.userId!;
    const meetingData = await request.json();

    // Basic validation
    if (!meetingData.customer_name || !meetingData.company_name || !meetingData.meeting_content) {
      return NextResponse.json({ 
        error: 'Customer name, company name, and meeting content are required' 
      }, { status: 400 });
    }

    // Mock AI analysis - in real implementation, call your meeting analyzer
    const mockAnalysis = {
      sentiment_score: Math.random() * 2 - 1, // -1 to 1
      sentiment_label: 'positive',
      key_topics: ['product demo', 'pricing discussion', 'timeline'],
      action_items: ['send proposal', 'schedule follow-up', 'technical demo']
    };

    // Create new meeting in database
    const db = getDatabase();
    const meetingId = db.createMeetingLog(userId, {
      customer_name: meetingData.customer_name,
      company_name: meetingData.company_name,
      meeting_date: meetingData.meeting_date || new Date().toISOString().split('T')[0],
      meeting_type: meetingData.meeting_type || 'general',
      meeting_content: meetingData.meeting_content,
      sentiment_score: mockAnalysis.sentiment_score
    });

    const newMeeting = {
      id: meetingId,
      user_id: userId,
      customer_name: meetingData.customer_name,
      company_name: meetingData.company_name,
      meeting_date: meetingData.meeting_date || new Date().toISOString().split('T')[0],
      meeting_type: meetingData.meeting_type || 'general',
      meeting_content: meetingData.meeting_content,
      sentiment_score: mockAnalysis.sentiment_score,
      created_at: new Date().toISOString()
    };

    return NextResponse.json({
      success: true,
      meeting: newMeeting,
      analysis: mockAnalysis
    });

  } catch (error) {
    console.error('Create meeting error:', error);
    return NextResponse.json({ 
      error: 'Failed to create meeting' 
    }, { status: 500 });
  }
}