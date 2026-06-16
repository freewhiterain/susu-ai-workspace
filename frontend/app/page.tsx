'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';

export default function Home() {
  const router = useRouter();
  const [stats, setStats] = useState({
    conversations: 0,
    documents: 0,
    total_tokens: 0,
    avg_response_time: 0,
  });
  const [backendOnline, setBackendOnline] = useState(false);

  // 获取统计数据
  useEffect(() => {
    const loadStats = async () => {
      try {
        const [healthRes, docsRes, convRes] = await Promise.all([
          fetch('http://127.0.0.1:8000/health', { cache: 'no-store' }),
          fetch('http://127.0.0.1:8000/api/documents', { cache: 'no-store' }),
          fetch('http://127.0.0.1:8000/api/conversations', { cache: 'no-store' }),
        ]);
        const docs = await docsRes.json();
        const conversations = await convRes.json();
        setBackendOnline(healthRes.ok);
        setStats({
          conversations: conversations.data?.conversations?.length || 0,
          documents: docs.data?.documents?.length || 0,
          total_tokens: 0,
          avg_response_time: 0,
        });
      } catch {
        setBackendOnline(false);
      }
    };
    void loadStats();
  }, []);

  return (
    <div className="min-h-screen bg-gray-50">
      {/* 顶部导航 */}
      <header className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center">
              <span className="text-white font-bold text-sm">苏</span>
            </div>
            <h1 className="text-xl font-bold text-gray-900">小苏 AI 助手</h1>
          </div>
          <div className="flex items-center gap-4">
            <span className="text-sm text-gray-500">管理后台</span>
          </div>
        </div>
      </header>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* 卡片导航 */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          <div
            className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 hover:shadow-md transition-shadow cursor-pointer"
            onClick={() => router.push('/conversations')}
          >
            <div className="flex items-center justify-between mb-2">
              <p className="text-sm font-medium text-gray-500">对话总数</p>
              <div className="w-10 h-10 bg-blue-100 rounded-full flex items-center justify-center">
                <span className="text-blue-600 text-lg">💬</span>
              </div>
            </div>
            <p className="text-3xl font-bold text-gray-900">{stats.conversations}</p>
            <p className="text-xs text-green-600 mt-1">今日 +2</p>
          </div>

          <div
            className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 hover:shadow-md transition-shadow cursor-pointer"
            onClick={() => router.push('/documents')}
          >
            <div className="flex items-center justify-between mb-2">
              <p className="text-sm font-medium text-gray-500">文档数量</p>
              <div className="w-10 h-10 bg-green-100 rounded-full flex items-center justify-center">
                <span className="text-green-600 text-lg">📄</span>
              </div>
            </div>
            <p className="text-3xl font-bold text-gray-900">{stats.documents}</p>
            <p className="text-xs text-green-600 mt-1">已全部索引</p>
          </div>

          <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100">
            <div className="flex items-center justify-between mb-2">
              <p className="text-sm font-medium text-gray-500">总 Token 消耗</p>
              <div className="w-10 h-10 bg-purple-100 rounded-full flex items-center justify-center">
                <span className="text-purple-600 text-lg">🔢</span>
              </div>
            </div>
            <p className="text-3xl font-bold text-gray-900">{stats.total_tokens.toLocaleString()}</p>
            <p className="text-xs text-gray-500 mt-1">约 ¥{(stats.total_tokens * 0.000015).toFixed(2)}</p>
          </div>

          <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100">
            <div className="flex items-center justify-between mb-2">
              <p className="text-sm font-medium text-gray-500">平均响应时间</p>
              <div className="w-10 h-10 bg-orange-100 rounded-full flex items-center justify-center">
                <span className="text-orange-600 text-lg">⚡</span>
              </div>
            </div>
            <p className="text-3xl font-bold text-gray-900">{stats.avg_response_time}s</p>
            <p className="text-xs text-gray-500 mt-1">性能良好</p>
          </div>
        </div>

        {/* 快捷操作 */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">快捷操作</h2>
            <div className="space-y-3">
              <button
                onClick={() => router.push('/chat')}
                className="w-full flex items-center gap-3 p-3 rounded-lg bg-blue-50 hover:bg-blue-100 transition-colors text-left"
              >
                <span className="text-2xl">🤖</span>
                <div>
                  <p className="font-medium text-blue-700">测试聊天</p>
                  <p className="text-xs text-blue-500">在网页中与小苏对话</p>
                </div>
              </button>
              <button
                onClick={() => router.push('/documents')}
                className="w-full flex items-center gap-3 p-3 rounded-lg bg-green-50 hover:bg-green-100 transition-colors text-left"
              >
                <span className="text-2xl">📤</span>
                <div>
                  <p className="font-medium text-green-700">上传文档</p>
                  <p className="text-xs text-green-500">添加知识库内容</p>
                </div>
              </button>
              <button
                onClick={() => router.push('/settings')}
                className="w-full flex items-center gap-3 p-3 rounded-lg bg-gray-50 hover:bg-gray-100 transition-colors text-left"
              >
                <span className="text-2xl">⚙️</span>
                <div>
                  <p className="font-medium text-gray-700">系统设置</p>
                  <p className="text-xs text-gray-500">配置模型和钉钉参数</p>
                </div>
              </button>
            </div>
          </div>

          {/* 系统状态 */}
          <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">系统状态</h2>
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-gray-600">后端服务</span>
                <span className="flex items-center gap-2">
                  <span className={`w-2 h-2 rounded-full ${backendOnline ? 'bg-green-500 animate-pulse' : 'bg-red-500'}`}></span>
                  <span className={`text-sm font-medium ${backendOnline ? 'text-green-600' : 'text-red-600'}`}>
                    {backendOnline ? '运行中' : '离线'}
                  </span>
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-gray-600">LLM 提供商</span>
                <span className="px-2 py-1 bg-blue-100 text-blue-700 text-sm rounded-full">Mock</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-gray-600">钉钉机器人</span>
                <span className="px-2 py-1 bg-yellow-100 text-yellow-700 text-sm rounded-full">待配置</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-gray-600">向量数据库</span>
                <span className="px-2 py-1 bg-green-100 text-green-700 text-sm rounded-full">ChromaDB</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* 底部 */}
      <footer className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 text-center text-sm text-gray-400">
        <p>小苏 AI 助手 · 企业内部知识库 & 智能助理</p>
      </footer>
    </div>
  );
}
