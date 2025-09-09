import { NextRequest, NextResponse } from 'next/server';

// Mock customer data
const mockCustomers = [
  {
    id: 1,
    customer_name: "John Smith",
    company_name: "Samsung Electronics",
    title: "VP of Engineering", 
    email: "john@samsung.com",
    phone: "+1-555-0123",
    address: "Seoul, South Korea",
    notes: "Key decision maker for enterprise solutions",
    status: "active",
    created_at: "2024-01-15",
    updated_at: "2024-01-15"
  }
];

export async function GET(
  request: NextRequest,
  { params }: { params: { id: string } }
) {
  try {
    const authHeader = request.headers.get('authorization');
    if (!authHeader || !authHeader.startsWith('Bearer ')) {
      return NextResponse.json({ error: 'Authentication required' }, { status: 401 });
    }

    const customerId = parseInt(params.id);
    const customer = mockCustomers.find(c => c.id === customerId);

    if (!customer) {
      return NextResponse.json({ error: 'Customer not found' }, { status: 404 });
    }

    return NextResponse.json({
      success: true,
      customer
    });

  } catch (error) {
    console.error('Get customer error:', error);
    return NextResponse.json({ 
      error: 'Failed to fetch customer' 
    }, { status: 500 });
  }
}