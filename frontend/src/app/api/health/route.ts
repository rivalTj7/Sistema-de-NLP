import { NextResponse } from 'next/server';

export async function GET() {
  return NextResponse.json(
    {
      status: 'ok',
      service: 'cococys-frontend',
      timestamp: new Date().toISOString()
    },
    { status: 200 }
  );
}
