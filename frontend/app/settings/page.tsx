'use client';

import { useMemo, useState } from 'react';
import Link from 'next/link';

type Provider = 'mock' | 'openai' | 'anthropic';

const BACKEND_URL = process.env.NEXT_PUBLIC_BACKEND_URL || 'http://127.0.0.1:8000';

const providerModels: Record<Provider, string> = {
  mock: 'mock',
  openai: 'gpt-4o-mini',
  anthropic: 'claude-3-sonnet-20240229',
};

export default function SettingsPage() {
  const [settings, setSettings] = useState({
    llm_provider: 'mock' as Provider,
    api_key: '',
    base_url: 'https://api.openai.com/v1',
    model: providerModels.mock,
    dingtalk_app_key: '',
    dingtalk_app_secret: '',
    dingtalk_webhook_secret: '',
  });

  const [status, setStatus] = useState('');
  const [saving, setSaving] = useState(false);

  const needsApiKey = settings.llm_provider !== 'mock';
  const isOpenAICompatible = settings.llm_provider === 'openai';

  const envPreview = useMemo(() => {
    const lines = [`LLM_PROVIDER=${settings.llm_provider}`];

    if (settings.llm_provider === 'openai') {
      lines.push(
        `OPENAI_API_KEY=${settings.api_key || 'your-api-key-here'}`,
        `OPENAI_BASE_URL=${settings.base_url}`,
        `OPENAI_MODEL=${settings.model}`,
      );
    }

    if (settings.llm_provider === 'anthropic') {
      lines.push(
        `ANTHROPIC_API_KEY=${settings.api_key || 'your-api-key-here'}`,
        `ANTHROPIC_MODEL=${settings.model}`,
      );
    }

    lines.push(
      `DINGTALK_APP_KEY=${settings.dingtalk_app_key || 'your-dingtalk-app-key'}`,
      `DINGTALK_APP_SECRET=${settings.dingtalk_app_secret || 'your-dingtalk-app-secret'}`,
      `DINGTALK_WEBHOOK_SECRET=${settings.dingtalk_webhook_secret || 'your-dingtalk-webhook-secret'}`,
    );

    return lines.join('\n');
  }, [settings]);

  const handleProviderChange = (provider: Provider) => {
    setSettings({
      ...settings,
      llm_provider: provider,
      api_key: '',
      model: providerModels[provider],
      base_url: provider === 'openai' ? settings.base_url || 'https://api.openai.com/v1' : settings.base_url,
    });
    setStatus('');
  };

  const handleSave = async () => {
    setSaving(true);
    setStatus('');

    try {
      const response = await fetch(`${BACKEND_URL}/api/settings`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(settings),
      });

      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail || '保存失败');
      }

      setStatus('配置已保存到 .env，重启后端后生效。');
    } catch (error) {
      setStatus(error instanceof Error ? error.message : '保存失败，请检查后端是否启动。');
    } finally {
      setSaving(false);
    }
  };

  const handleCopy = async () => {
    await navigator.clipboard?.writeText(envPreview).catch(() => undefined);
    setStatus('配置已复制到剪贴板。');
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
        <section className="bg-white rounded-xl shadow-sm border border-gray-100 p-6 mb-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">LLM 模型配置</h2>

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">默认模型提供商</label>
              <select
                value={settings.llm_provider}
                onChange={(event) => handleProviderChange(event.target.value as Provider)}
                className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="mock">Mock（演示模式，无需 API Key）</option>
                <option value="openai">OpenAI / OpenAI-compatible 接口</option>
                <option value="anthropic">Anthropic Claude</option>
              </select>
            </div>

            {isOpenAICompatible && (
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">API 请求地址 Base URL</label>
                <input
                  type="url"
                  value={settings.base_url}
                  onChange={(event) => setSettings({ ...settings, base_url: event.target.value })}
                  placeholder="https://api.openai.com/v1"
                  className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 font-mono"
                />
              </div>
            )}

            {needsApiKey && (
              <>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">模型名</label>
                  <input
                    type="text"
                    value={settings.model}
                    onChange={(event) => setSettings({ ...settings, model: event.target.value })}
                    placeholder={providerModels[settings.llm_provider]}
                    className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 font-mono"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">API Key</label>
                  <input
                    type="password"
                    value={settings.api_key}
                    onChange={(event) => setSettings({ ...settings, api_key: event.target.value })}
                    placeholder={settings.llm_provider === 'anthropic' ? 'sk-ant-...' : 'sk-...'}
                    className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 font-mono"
                  />
                </div>
              </>
            )}
          </div>
        </section>

        <section className="bg-white rounded-xl shadow-sm border border-gray-100 p-6 mb-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">钉钉机器人配置</h2>

          <div className="space-y-4">
            <div className="p-4 bg-blue-50 rounded-lg mb-4">
              <p className="text-sm text-blue-700">
                Webhook 地址填写：
                <code className="bg-blue-100 px-1 rounded">http://你的域名/api/dingtalk/webhook</code>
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
        </section>

        <section className="bg-white rounded-xl shadow-sm border border-gray-100 p-6 mb-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-3">将保存到 .env 的配置</h2>
          <pre className="bg-gray-900 text-gray-100 rounded-lg p-4 text-xs overflow-x-auto whitespace-pre-wrap">
            {envPreview}
          </pre>
        </section>

        <div className="flex items-center justify-between gap-4">
          <div className="text-sm text-gray-500">{status || '保存后需要重启后端服务才会生效。'}</div>
          <div className="flex gap-3">
            <button
              type="button"
              onClick={handleCopy}
              className="px-5 py-2.5 border border-gray-300 text-gray-700 rounded-lg font-medium hover:bg-gray-50 transition-colors"
            >
              复制配置
            </button>
            <button
              type="button"
              onClick={handleSave}
              disabled={saving}
              className="px-6 py-2.5 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 disabled:opacity-60 transition-colors"
            >
              {saving ? '保存中...' : '保存'}
            </button>
          </div>
        </div>
      </main>
    </div>
  );
}
