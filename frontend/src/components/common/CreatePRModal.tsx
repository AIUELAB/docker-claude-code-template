import React, { useState } from 'react';

interface CreatePRModalProps {
  isOpen: boolean;
  onClose: () => void;
  onConfirm: (baseBranch: string) => Promise<void>;
  articleTitle: string;
}

export const CreatePRModal: React.FC<CreatePRModalProps> = ({
  isOpen,
  onClose,
  onConfirm,
  articleTitle,
}) => {
  const [baseBranch, setBaseBranch] = useState('main');
  const [isCreating, setIsCreating] = useState(false);

  if (!isOpen) return null;

  const handleConfirm = async () => {
    setIsCreating(true);
    try {
      await onConfirm(baseBranch);
      onClose();
    } catch (error) {
      console.error('PR creation failed:', error);
    } finally {
      setIsCreating(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      {/* オーバーレイ */}
      <div
        className="fixed inset-0 bg-black bg-opacity-50 transition-opacity"
        onClick={onClose}
      />

      {/* モーダル本体 */}
      <div className="flex min-h-full items-center justify-center p-4">
        <div className="relative bg-white rounded-lg shadow-xl max-w-lg w-full p-6">
          {/* ヘッダー */}
          <div className="flex items-start justify-between mb-4">
            <div>
              <h3 className="text-lg font-semibold text-gray-900">
                GitHub Pull Requestを作成
              </h3>
              <p className="mt-1 text-sm text-gray-500">
                この記事をGitHubリポジトリにPRとして送信します
              </p>
            </div>
            <button
              onClick={onClose}
              className="text-gray-400 hover:text-gray-500 focus:outline-none"
            >
              <svg className="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M6 18L18 6M6 6l12 12"
                />
              </svg>
            </button>
          </div>

          {/* 記事タイトル */}
          <div className="mb-4 p-3 bg-blue-50 border border-blue-200 rounded-md">
            <h4 className="text-sm font-medium text-blue-900 mb-1">記事タイトル</h4>
            <p className="text-sm text-blue-700 whitespace-normal break-words">{articleTitle}</p>
          </div>

          {/* ベースブランチ選択 */}
          <div className="mb-6">
            <label htmlFor="baseBranch" className="block text-sm font-medium text-gray-700 mb-2">
              マージ先ブランチ
            </label>
            <select
              id="baseBranch"
              value={baseBranch}
              onChange={(e) => setBaseBranch(e.target.value)}
              className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
              disabled={isCreating}
            >
              <option value="main">main</option>
              <option value="master">master</option>
              <option value="develop">develop</option>
            </select>
            <p className="mt-1 text-xs text-gray-500">
              PRをマージするベースブランチを選択してください
            </p>
          </div>

          {/* 説明 */}
          <div className="mb-6 p-4 bg-gray-50 rounded-md">
            <h4 className="text-sm font-semibold text-gray-900 mb-2">作成される内容</h4>
            <ul className="text-sm text-gray-600 space-y-1">
              <li>✓ 新しいブランチを作成</li>
              <li>✓ 記事情報をMarkdownファイルとしてコミット</li>
              <li>✓ Pull Requestを作成</li>
              <li>✓ 評価スコアとサマリーを含める</li>
            </ul>
          </div>

          {/* フッター */}
          <div className="flex justify-end space-x-3">
            <button
              onClick={onClose}
              disabled={isCreating}
              className="px-4 py-2 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              キャンセル
            </button>
            <button
              onClick={handleConfirm}
              disabled={isCreating}
              className="px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-green-600 hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500 disabled:opacity-50 disabled:cursor-not-allowed flex items-center space-x-2"
            >
              {isCreating ? (
                <>
                  <svg
                    className="animate-spin h-4 w-4"
                    fill="none"
                    viewBox="0 0 24 24"
                  >
                    <circle
                      className="opacity-25"
                      cx="12"
                      cy="12"
                      r="10"
                      stroke="currentColor"
                      strokeWidth="4"
                    />
                    <path
                      className="opacity-75"
                      fill="currentColor"
                      d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                    />
                  </svg>
                  <span>作成中...</span>
                </>
              ) : (
                <>
                  <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                    />
                  </svg>
                  <span>PRを作成</span>
                </>
              )}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
