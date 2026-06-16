import { NextResponse } from 'next/server';

export async function POST(request: Request) {
  const { searchParams } = new URL(request.url);
  let body: { message?: string; user_id?: string; session_id?: string } = {};
  try {
    body = await request.json();
  } catch {
    body = {};
  }

  const message = body.message || searchParams.get('message') || '';
  const user_id = body.user_id || searchParams.get('user_id') || 'anonymous';
  const session_id = body.session_id || searchParams.get('session_id') || 'default';

  try {
    // 转发到后端 FastAPI
    const backendResponse = await fetch(`http://127.0.0.1:8000/api/chat?message=${encodeURIComponent(message)}&user_id=${user_id}&session_id=${session_id}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
    });

    const data = await backendResponse.json();
    return NextResponse.json(data);
  } catch {
    // 后端未启动时返回模拟响应
    return NextResponse.json({
      success: true,
      data: {
        answer: "【演示模式】后端服务未启动，这是一个模拟回复。请启动后端服务以获得真实回答。",
        tool_calls: [],
        citations: [],
        tokens: 0,
      },
    });
  }
}

export async function GET() {
  return NextResponse.json({ message: "Chat API" });
}
