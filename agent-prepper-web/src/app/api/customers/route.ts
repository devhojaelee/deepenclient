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

    // Get customers for this specific user only
    const customers = db.getCustomersByUser(userId);

    return NextResponse.json({
      success: true,
      customers: customers
    });

  } catch (error) {
    console.error('Get customers error:', error);
    return NextResponse.json({ 
      error: 'Failed to fetch customers' 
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
    const customerData = await request.json();
    
    // Basic validation
    if (!customerData.customer_name || !customerData.company_name) {
      return NextResponse.json({ 
        error: 'Customer name and company name are required' 
      }, { status: 400 });
    }

    // Create customer in database for this user
    const db = getDatabase();
    const customerId = db.createCustomer(userId, {
      customer_name: customerData.customer_name,
      company_name: customerData.company_name,
      status: customerData.status || 'active'
    });

    const newCustomer = {
      id: customerId,
      user_id: userId,
      customer_name: customerData.customer_name,
      company_name: customerData.company_name,
      status: customerData.status || 'active',
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString()
    };

    return NextResponse.json({
      success: true,
      customer: newCustomer
    });

  } catch (error) {
    console.error('Create customer error:', error);
    return NextResponse.json({ 
      error: 'Failed to create customer' 
    }, { status: 500 });
  }
}