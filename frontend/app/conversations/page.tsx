'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';

interface Conversation {
  conversation_id: string;
  user_id: string;
  session_id: string;
  platform: string;
  message_count: number;
  created_at: string;
  updated_at: string;
}

const BACKEND_URL = process.env.NEXT_PUBLIC_BACKEND_URL || 'http://127.0.0.1:8000';

export default function ConversationsPage() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadConversations = async () => {
    setLoading(true);
    setError('');
    try {
      const response = await fetch(`${BACKEND_URL}/api/conversations`, { cache: 'no-store' });
      const data = await response.json();
      setConversations(data.data?.conversations || []);
    } catch {
      setError('无法连接后端对话日志接口，请确认后端已启动。');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadConversations();
  }, []);

  const getPlatformBadge = (platform: string) => {
    switch (platform) {
      case 'dingtalk':
        return <span className="px-2 py-1 bg-blue-100 text-blue-700 text-xs rounded-full">钉钉</span>;
      case 'web':
        return <span className="px-2 py-1 bg-green-100 text-green-700 text-xs rounded-full">网页</span>;
      case 'mcp':
        return <span className="px-2 py-1 bg-purple-100 text-purple-700 text-xs rounded-full">MCP</span>;
      default:
        return <span className="px-2 py-1 bg-gray-100 text-gray-700 text-xs rounded-full">{platform}</span>;
    }
  };

  const formatTime = (iso: string) => new Date(iso).toLocaleString('zh-CN');

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Link href="/" className="text-gray-500 hover:text-gray-700">← 返回首页</Link>
            <h1 className="text-xl font-bold text-gray-900">对话日志</h1>
          </div>
          <button onClick={() => void loadConversations()} className="text-sm text-blue-600 hover:text-blue-800">
            刷新
          </button>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {error && <div className="mb-4 p-3 bg-red-50 text-red-700 text-sm rounded-lg">{error}</div>}
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
          {loading ? (
            <div className="p-12 text-center text-gray-500">加载中...</div>
          ) : conversations.length === 0 ? (
            <div className="p-12 text-center text-gray-500">暂无对话记录</div>
          ) : (
            <table className="w-full">
              <thead className="bg-gray-50 border-b border-gray-100">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">会话 ID</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">用户</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">平台</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">消息数</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">创建时间</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">最后更新</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {conversations.map((conv) => (
                  <tr key={conv.conversation_id} className="hover:bg-gray-50">
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-mono text-gray-900">
                      {conv.conversation_id.slice(0, 28)}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-700">{conv.user_id}</td>
                    <td className="px-6 py-4 whitespace-nowrap">{getPlatformBadge(conv.platform)}</td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">{conv.message_count}</td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{formatTime(conv.created_at)}</td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{formatTime(conv.updated_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </main>
    </div>
  );
}
