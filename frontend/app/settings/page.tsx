'use client';

import { useMemo, useState } from 'react';
import Link from 'next/link';

type Provider = 'mock' | 'openai' | 'anthropic';

export default function SettingsPage() {
  const [settings, setSettings] = useState({
    llm_provider: 'mock' as Provider,
    openai_api_key: '',
    openai_base_url: 'https://api.openai.com/v1',
    openai_model: 'gpt-4o-mini',
    anthropic_api_key: '',
    anthropic_model: 'claude-3-sonnet-20240229',
    dingtalk_app_key: '',
    dingtalk_app_secret: '',
    dingtalk_webhook_secret: '',
  });

  const [saved, setSaved] = useState(false);

  const envPreview = useMemo(() => {
    return [
      `LLM_PROVIDER=${settings.llm_provider}`,
      `OPENAI_API_KEY=${settings.openai_api_key || 'your-openai-api-key-here'}`,
      `OPENAI_BASE_URL=${settings.openai_base_url}`,
      `OPENAI_MODEL=${settings.openai_model}`,
      `ANTHROPIC_API_KEY=${settings.anthropic_api_key || 'your-anthropic-api-key-here'}`,
      `ANTHROPIC_MODEL=${settings.anthropic_model}`,
      `DINGTALK_APP_KEY=${settings.dingtalk_app_key || 'your-dingtalk-app-key'}`,
      `DINGTALK_APP_SECRET=${settings.dingtalk_app_secret || 'your-dingtalk-app-secret'}`,
      `DINGTALK_WEBHOOK_SECRET=${settings.dingtalk_webhook_secret || 'your-dingtalk-webhook-secret'}`,
    ].join('\n');
  }, [settings]);

  const handleSave = async () => {
    await navigator.clipboard?.writeText(envPreview).catch(() => undefined);
    setSaved(true);
    setTimeout(() => setSaved(false), 2200);
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-4xl mx-auto px-4 h-16 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Link href="/" className="text-gray-500 hover:text-gray-700">
              返回首页
            </Link>
            <h1 className="text-xl font-bold text-gray-900">系统设置</h1>
          </div>
        </div>
      </header>

      <main className="max-w-4xl mx-auto px-4 py-8">
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6 mb-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">LLM 模型配置</h2>

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                默认模型提供商
              </label>
              <select
                value={settings.llm_provider}
                onChange={(event) => setSettings({ ...settings, llm_provider: event.target.value as Provider })}
                className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="mock">Mock（演示模式，无需 API Key）</option>
                <option value="openai">OpenAI / OpenAI-compatible 接口</option>
                <option value="anthropic">Anthropic Claude</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                OpenAI-compatible API 请求地址 Base URL
              </label>
              <input
                type="url"
                value={settings.openai_base_url}
                onChange={(event) => setSettings({ ...settings, openai_base_url: event.target.value })}
                placeholder="https://api.openai.com/v1"
                className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 font-mono"
              />
              <p className="mt-1 text-xs text-gray-500">
                兼容 OpenAI 协议的服务也填这里，例如你的中转地址或私有模型网关。
              </p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                OpenAI-compatible 模型名
              </label>
              <input
                type="text"
                value={settings.openai_model}
                onChange={(event) => setSettings({ ...settings, openai_model: event.target.value })}
                placeholder="gpt-4o-mini"
                className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 font-mono"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                OpenAI-compatible API Key
              </label>
              <input
                type="password"
                value={settings.openai_api_key}
                onChange={(event) => setSettings({ ...settings, openai_api_key: event.target.value })}
                placeholder="sk-..."
                className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 font-mono"
              />
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Anthropic API Key
                </label>
                <input
                  type="password"
                  value={settings.anthropic_api_key}
                  onChange={(event) => setSettings({ ...settings, anthropic_api_key: event.target.value })}
                  placeholder="sk-ant-..."
                  className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 font-mono"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Anthropic 模型名
                </label>
                <input
                  type="text"
                  value={settings.anthropic_model}
                  onChange={(event) => setSettings({ ...settings, anthropic_model: event.target.value })}
                  placeholder="claude-3-sonnet-20240229"
                  className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 font-mono"
                />
              </div>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6 mb-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">钉钉机器人配置</h2>

          <div className="space-y-4">
            <div className="p-4 bg-blue-50 rounded-lg mb-4">
              <p className="text-sm text-blue-700">
                钉钉需要在开发者后台创建企业内部应用，获取 AppKey 和 AppSecret。
                Webhook 地址填写：<code className="bg-blue-100 px-1 rounded">http://你的域名/api/dingtalk/webhook</code>
              </p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">AppKey</label>
              <input
                type="text"
                value={settings.dingtalk_app_key}
                onChange={(event) => setSettings({ ...settings, dingtalk_app_key: event.target.value })}
                placeholder="dingeXXX..."
                className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 font-mono"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">AppSecret</label>
              <input
                type="password"
                value={settings.dingtalk_app_secret}
                onChange={(event) => setSettings({ ...settings, dingtalk_app_secret: event.target.value })}
                placeholder="..."
                className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 font-mono"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Webhook Secret（可选）</label>
              <input
                type="password"
                value={settings.dingtalk_webhook_secret}
                onChange={(event) => setSettings({ ...settings, dingtalk_webhook_secret: event.target.value })}
                placeholder="SEC..."
                className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 font-mono"
              />
            </div>
          </div>
        </div>

        <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6 mb-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-3">写入 .env 的配置预览</h2>
          <pre className="bg-gray-900 text-gray-100 rounded-lg p-4 text-xs overflow-x-auto whitespace-pre-wrap">{envPreview}</pre>
          <p className="mt-3 text-sm text-gray-500">
            浏览器不能直接改写本地 .env 文件。点击保存会复制这些配置，你需要粘贴到项目根目录的 .env 文件，然后重启后端。
          </p>
        </div>

        <div className="flex items-center justify-between">
          <div className="text-sm text-gray-500">
            后端实际读取的是项目根目录 `.env`，不是浏览器表单状态。
          </div>
          <button
            onClick={handleSave}
            className="px-6 py-2.5 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 transition-colors"
          >
            {saved ? '已复制到剪贴板' : '复制配置'}
          </button>
        </div>
      </main>
    </div>
  );
}
