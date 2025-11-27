import React, { useState, useEffect } from 'react';
import { MergePRModal } from './MergePRModal';
import { getApiBasePath } from '../../lib/runtimeConfig';
import { TranslatedTitle } from './TranslatedTitle';

interface PullRequest {
  article_url: string;
  pr_number: number;
  pr_url: string;
  branch_name: string;
  created_at: string;
  merged_at: string | null;
  status: 'open' | 'closed' | 'merged';
}

interface PRCommit {
  sha: string;
  message: string;
  author: string;
  date: string;
}

interface PRFile {
  filename: string;
  status: 'added' | 'modified' | 'removed' | 'renamed';
  additions: number;
  deletions: number;
  changes: number;
}

interface PRDetails {
  title: string;
  body: string;
  commits: PRCommit[];
  files: PRFile[];
  additions: number;
  deletions: number;
  changed_files: number;
}

interface PRDetailModalProps {
  isOpen: boolean;
  onClose: () => void;
  pr: PullRequest;
}

const API_BASE_PATH = getApiBasePath();

export const PRDetailModal: React.FC<PRDetailModalProps> = ({ isOpen, onClose, pr }) => {
  const [details, setDetails] = useState<PRDetails | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'commits' | 'files'>('commits');
  const [isMergeModalOpen, setIsMergeModalOpen] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);

  useEffect(() => {
    if (isOpen && pr) {
      fetchPRDetails();
    }
  }, [isOpen, pr]);

  const fetchPRDetails = async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await fetch(`${API_BASE_PATH}/github/pr-details/${pr.pr_number}`);
      if (!response.ok) {
        throw new Error(`Failed to fetch PR details: ${response.statusText}`);
      }

      const data: PRDetails = await response.json();
      setDetails(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'エラーが発生しました');
    } finally {
      setLoading(false);
    }
  };

  const handleMerge = async (mergeMethod: 'merge' | 'squash' | 'rebase') => {
    setIsProcessing(true);

    try {
      const response = await fetch(`${API_BASE_PATH}/github/merge-pr/${pr.pr_number}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ merge_method: mergeMethod }),
      });

      if (!response.ok) {
        throw new Error(`Failed to merge PR: ${response.statusText}`);
      }

      // マージ成功 - モーダルを閉じる
      alert('PRが正常にマージされました！');
      onClose();
    } catch (err) {
      alert(err instanceof Error ? err.message : 'マージに失敗しました');
    } finally {
      setIsProcessing(false);
    }
  };

  const handleClose = async () => {
    if (!confirm('このPRをクローズしますか？')) {
      return;
    }

    setIsProcessing(true);

    try {
      const response = await fetch(`${API_BASE_PATH}/github/close-pr/${pr.pr_number}`, {
        method: 'POST',
      });

      if (!response.ok) {
        throw new Error(`Failed to close PR: ${response.statusText}`);
      }

      // クローズ成功 - モーダルを閉じる
      alert('PRが正常にクローズされました！');
      onClose();
    } catch (err) {
      alert(err instanceof Error ? err.message : 'クローズに失敗しました');
    } finally {
      setIsProcessing(false);
    }
  };

  if (!isOpen) return null;

  const formatDate = (dateStr: string) => {
    const date = new Date(dateStr);
    return date.toLocaleDateString('ja-JP', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'open':
        return 'bg-green-100 text-green-800';
      case 'merged':
        return 'bg-purple-100 text-purple-800';
      case 'closed':
        return 'bg-gray-100 text-gray-800';
      default:
        return 'bg-gray-100 text-gray-800';
    }
  };

  const getFileStatusIcon = (status: string) => {
    switch (status) {
      case 'added':
        return <span className="text-green-600">+</span>;
      case 'modified':
        return <span className="text-yellow-600">~</span>;
      case 'removed':
        return <span className="text-red-600">-</span>;
      case 'renamed':
        return <span className="text-blue-600">→</span>;
      default:
        return null;
    }
  };

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      {/* Backdrop */}
      <div className="fixed inset-0 bg-black bg-opacity-50 transition-opacity" onClick={onClose} />

      {/* Modal */}
      <div className="flex min-h-full items-center justify-center p-4">
        <div className="relative bg-white rounded-lg shadow-xl max-w-4xl w-full max-h-[90vh] overflow-hidden">
          {/* Header */}
          <div className="sticky top-0 bg-white border-b border-gray-200 px-6 py-4 z-10">
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <div className="flex items-center space-x-3 mb-2">
                  <span className={`px-2 py-1 rounded text-xs font-semibold ${getStatusColor(pr.status)}`}>
                    {pr.status.toUpperCase()}
                  </span>
                  <span className="text-sm text-gray-600">PR #{pr.pr_number}</span>
                </div>
                <h2 className="text-xl font-bold text-gray-900">
                  {details?.title ? (
                    <TranslatedTitle
                      originalText={details.title}
                      className="inline"
                    />
                  ) : (
                    'Loading...'
                  )}
                </h2>
                <p className="text-sm text-gray-500 mt-1">
                  作成日: {formatDate(pr.created_at)}
                  {pr.merged_at && ` • マージ日: ${formatDate(pr.merged_at)}`}
                </p>
              </div>
              <button
                onClick={onClose}
                className="ml-4 text-gray-400 hover:text-gray-600 transition-colors"
              >
                <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
          </div>

          {/* Content */}
          <div className="overflow-y-auto max-h-[calc(90vh-200px)]">
            {loading && (
              <div className="flex justify-center items-center py-12">
                <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
              </div>
            )}

            {error && (
              <div className="p-6">
                <div className="bg-red-50 border border-red-200 rounded-lg p-4">
                  <p className="text-sm text-red-800">{error}</p>
                </div>
              </div>
            )}

            {!loading && !error && details && (
              <div className="p-6">
                {/* Summary Stats */}
                <div className="grid grid-cols-3 gap-4 mb-6">
                  <div className="bg-gray-50 rounded-lg p-4 text-center">
                    <div className="text-2xl font-bold text-gray-900">{details.commits.length}</div>
                    <div className="text-sm text-gray-600">コミット</div>
                  </div>
                  <div className="bg-gray-50 rounded-lg p-4 text-center">
                    <div className="text-2xl font-bold text-gray-900">{details.changed_files}</div>
                    <div className="text-sm text-gray-600">変更ファイル</div>
                  </div>
                  <div className="bg-gray-50 rounded-lg p-4 text-center">
                    <div className="text-2xl font-bold text-green-600">+{details.additions}</div>
                    <div className="text-2xl font-bold text-red-600">-{details.deletions}</div>
                    <div className="text-sm text-gray-600">行の変更</div>
                  </div>
                </div>

                {/* Description */}
                {details.body && (
                  <div className="mb-6">
                    <h3 className="text-lg font-semibold text-gray-900 mb-2">説明</h3>
                    <div className="bg-gray-50 rounded-lg p-4">
                      <pre className="whitespace-pre-wrap text-sm text-gray-700 font-sans">
                        {details.body}
                      </pre>
                    </div>
                  </div>
                )}

                {/* Tabs */}
                <div className="border-b border-gray-200 mb-4">
                  <nav className="-mb-px flex space-x-8">
                    <button
                      onClick={() => setActiveTab('commits')}
                      className={`py-2 px-1 border-b-2 font-medium text-sm transition-colors ${
                        activeTab === 'commits'
                          ? 'border-blue-500 text-blue-600'
                          : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                      }`}
                    >
                      コミット ({details.commits.length})
                    </button>
                    <button
                      onClick={() => setActiveTab('files')}
                      className={`py-2 px-1 border-b-2 font-medium text-sm transition-colors ${
                        activeTab === 'files'
                          ? 'border-blue-500 text-blue-600'
                          : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                      }`}
                    >
                      変更ファイル ({details.changed_files})
                    </button>
                  </nav>
                </div>

                {/* Tab Content */}
                {activeTab === 'commits' && (
                  <div className="space-y-3">
                    {details.commits.map((commit) => (
                      <div
                        key={commit.sha}
                        className="bg-white border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow"
                      >
                        <div className="flex items-start justify-between">
                          <div className="flex-1">
                            <p className="text-sm font-medium text-gray-900">{commit.message}</p>
                            <div className="mt-1 flex items-center space-x-3 text-xs text-gray-500">
                              <span>{commit.author}</span>
                              <span>•</span>
                              <span>{formatDate(commit.date)}</span>
                            </div>
                          </div>
                          <code className="ml-3 text-xs bg-gray-100 px-2 py-1 rounded text-gray-600">
                            {commit.sha.substring(0, 7)}
                          </code>
                        </div>
                      </div>
                    ))}
                  </div>
                )}

                {activeTab === 'files' && (
                  <div className="space-y-2">
                    {details.files.map((file, index) => (
                      <div
                        key={index}
                        className="bg-white border border-gray-200 rounded-lg p-3 hover:bg-gray-50 transition-colors"
                      >
                        <div className="flex items-center justify-between">
                          <div className="flex items-center space-x-2 flex-1">
                            {getFileStatusIcon(file.status)}
                            <code className="text-sm text-gray-900">{file.filename}</code>
                          </div>
                          <div className="flex items-center space-x-3 text-xs">
                            {file.additions > 0 && (
                              <span className="text-green-600">+{file.additions}</span>
                            )}
                            {file.deletions > 0 && (
                              <span className="text-red-600">-{file.deletions}</span>
                            )}
                            <span className="text-gray-500">{file.changes} 変更</span>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Footer */}
          <div className="sticky bottom-0 bg-gray-50 border-t border-gray-200 px-6 py-4">
            <div className="flex items-center justify-between">
              <a
                href={pr.pr_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center space-x-2 text-sm text-blue-600 hover:text-blue-800 font-medium"
              >
                <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                  <path d="M11 3a1 1 0 100 2h2.586l-6.293 6.293a1 1 0 101.414 1.414L15 6.414V9a1 1 0 102 0V4a1 1 0 00-1-1h-5z" />
                  <path d="M5 5a2 2 0 00-2 2v8a2 2 0 002 2h8a2 2 0 002-2v-3a1 1 0 10-2 0v3H5V7h3a1 1 0 000-2H5z" />
                </svg>
                <span>GitHubで開く</span>
              </a>

              <div className="flex items-center space-x-3">
                {pr.status === 'open' && (
                  <>
                    <button
                      onClick={handleClose}
                      disabled={isProcessing}
                      className="px-4 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                      {isProcessing ? '処理中...' : 'クローズ'}
                    </button>
                    <button
                      onClick={() => setIsMergeModalOpen(true)}
                      disabled={isProcessing}
                      className="px-4 py-2 rounded-md text-sm font-medium text-white bg-purple-600 hover:bg-purple-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                      マージ
                    </button>
                  </>
                )}
                <button
                  onClick={onClose}
                  className="px-4 py-2 bg-white border border-gray-300 rounded-md text-sm font-medium text-gray-700 hover:bg-gray-50 transition-colors"
                >
                  閉じる
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* マージ確認モーダル */}
      <MergePRModal
        isOpen={isMergeModalOpen}
        onClose={() => setIsMergeModalOpen(false)}
        onConfirm={handleMerge}
        prNumber={pr.pr_number}
        prTitle={details?.title || ''}
      />
    </div>
  );
};
