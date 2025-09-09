import { NextRequest, NextResponse } from 'next/server';
import { getDatabase } from '@/lib/database';
import { createSimpleToken } from '@/lib/auth';
import * as bcrypt from 'bcrypt';

export async function POST(request: NextRequest) {
  try {
    const { username, email, password, fullName } = await request.json();

    if (!username || !email || !password || !fullName) {
      return NextResponse.json({ 
        error: 'All fields are required' 
      }, { status: 400 });
    }

    const db = getDatabase();
    
    // Check if user already exists
    const existingUser = db.getUserByUsername(username);
    if (existingUser) {
      return NextResponse.json({ 
        error: 'Username already exists' 
      }, { status: 400 });
    }

    // Hash password
    const saltRounds = 10;
    const passwordHash = await bcrypt.hash(password, saltRounds);

    // Create new user
    const userId = db.createUser({
      username,
      email,
      full_name: fullName,
      password_hash: passwordHash
    });

    // Generate token
    const token = createSimpleToken(userId, username);

    return NextResponse.json({
      success: true,
      token: token,
      user: {
        id: userId,
        username: username,
        email: email,
        full_name: fullName
      }
    });

  } catch (error) {
    console.error('Register API Error:', error);
    return NextResponse.json({ 
      error: 'Internal server error' 
    }, { status: 500 });
  }
}