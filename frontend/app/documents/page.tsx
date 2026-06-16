'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';

interface DocumentItem {
  doc_id: string;
  filename: string;
  status?: 'pending' | 'indexed' | 'failed';
  file_size?: number;
  chunk_count?: number;
}

const BACKEND_URL = process.env.NEXT_PUBLIC_BACKEND_URL || 'http://127.0.0.1:8000';

export default function DocumentsPage() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [dragActive, setDragActive] = useState(false);
  const [error, setError] = useState('');

  const loadDocuments = async () => {
    setLoading(true);
    setError('');
    try {
      const response = await fetch(`${BACKEND_URL}/api/documents`, { cache: 'no-store' });
      const data = await response.json();
      setDocuments(data.data?.documents || []);
    } catch {
      setError('无法连接后端文档接口，请确认后端已启动。');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadDocuments();
  }, []);

  const handleFileUpload = async (files: FileList | null) => {
    if (!files || files.length === 0) return;

    setUploading(true);
    setError('');
    try {
      for (const file of Array.from(files)) {
        const formData = new FormData();
        formData.append('file', file);
        const response = await fetch(`${BACKEND_URL}/api/documents/upload`, {
          method: 'POST',
          body: formData,
        });
        if (!response.ok) {
          const data = await response.json().catch(() => ({}));
          throw new Error(data.detail || `${file.name} 上传失败`);
        }
      }
      await loadDocuments();
    } catch (err) {
      setError(err instanceof Error ? err.message : '上传失败');
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (docId: string) => {
    if (!confirm('确定删除此文档？')) return;
    setError('');
    try {
      await fetch(`${BACKEND_URL}/api/documents/${docId}`, { method: 'DELETE' });
      await loadDocuments();
    } catch {
      setError('删除失败，请确认后端已启动。');
    }
  };

  const getStatusBadge = (status = 'indexed') => {
    switch (status) {
      case 'indexed':
        return <span className="px-2 py-1 bg-green-100 text-green-700 text-xs rounded-full">已索引</span>;
      case 'pending':
        return <span className="px-2 py-1 bg-yellow-100 text-yellow-700 text-xs rounded-full">处理中</span>;
      case 'failed':
        return <span className="px-2 py-1 bg-red-100 text-red-700 text-xs rounded-full">失败</span>;
      default:
        return null;
    }
  };

  const formatSize = (bytes?: number) => {
    if (!bytes) return '-';
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Link href="/" className="text-gray-500 hover:text-gray-700">← 返回首页</Link>
            <h1 className="text-xl font-bold text-gray-900">文档管理</h1>
          </div>
          <button onClick={() => void loadDocuments()} className="text-sm text-blue-600 hover:text-blue-800">
            刷新
          </button>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {error && <div className="mb-4 p-3 bg-red-50 text-red-700 text-sm rounded-lg">{error}</div>}

        <div
          className={`mb-8 border-2 border-dashed rounded-xl p-12 text-center transition-colors ${
            dragActive ? 'border-blue-500 bg-blue-50' : 'border-gray-300 hover:border-gray-400'
          }`}
          onDragOver={(event) => { event.preventDefault(); setDragActive(true); }}
          onDragLeave={() => setDragActive(false)}
          onDrop={(event) => {
            event.preventDefault();
            setDragActive(false);
            void handleFileUpload(event.dataTransfer.files);
          }}
        >
          <input
            type="file"
            multiple
            accept=".md,.pdf,.docx,.txt"
            className="hidden"
            id="file-upload"
            onChange={(event) => void handleFileUpload(event.target.files)}
            disabled={uploading}
          />
          <label htmlFor="file-upload" className="cursor-pointer">
            <div className="text-5xl mb-4">文档</div>
            <p className="text-lg font-medium text-gray-700 mb-2">
              {uploading ? '上传中...' : '拖拽文件到这里，或点击上传'}
            </p>
            <p className="text-sm text-gray-500">支持 Markdown、PDF、Word、TXT 格式</p>
          </label>
        </div>

        <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
          <div className="px-6 py-4 border-b border-gray-100 flex items-center justify-between">
            <h2 className="font-semibold text-gray-900">已上传文档 ({documents.length})</h2>
            <span className="text-sm text-gray-500">数据来自后端知识库</span>
          </div>

          {loading ? (
            <div className="p-12 text-center text-gray-500">加载中...</div>
          ) : documents.length === 0 ? (
            <div className="p-12 text-center text-gray-500">暂无文档，请上传</div>
          ) : (
            <table className="w-full">
              <thead className="bg-gray-50 border-b border-gray-100">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">文件名</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">状态</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">大小</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">分块</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">操作</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {documents.map((doc) => (
                  <tr key={doc.doc_id} className="hover:bg-gray-50">
                    <td className="px-6 py-4 text-sm font-medium text-gray-900">{doc.filename}</td>
                    <td className="px-6 py-4 whitespace-nowrap">{getStatusBadge(doc.status)}</td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{formatSize(doc.file_size)}</td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{doc.chunk_count ?? '-'}</td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm">
                      <button onClick={() => void handleDelete(doc.doc_id)} className="text-red-600 hover:text-red-800 font-medium">
                        删除
                      </button>
                    </td>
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
