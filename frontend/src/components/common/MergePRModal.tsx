import React, { useState } from 'react';

interface MergePRModalProps {
  isOpen: boolean;
  onClose: () => void;
  onConfirm: (mergeMethod: 'merge' | 'squash' | 'rebase') => Promise<void>;
  prNumber: number;
  prTitle: string;
}

export const MergePRModal: React.FC<MergePRModalProps> = ({
  isOpen,
  onClose,
  onConfirm,
  prNumber,
  prTitle,
}) => {
  const [mergeMethod, setMergeMethod] = useState<'merge' | 'squash' | 'rebase'>('merge');
  const [isMerging, setIsMerging] = useState(false);

  if (!isOpen) return null;

  const handleConfirm = async () => {
    setIsMerging(true);
    try {
      await onConfirm(mergeMethod);
      onClose();
    } catch (error) {
      console.error('Merge failed:', error);
    } finally {
      setIsMerging(false);
    }
  };

  const mergeMethodInfo = {
    merge: {
      title: 'Merge Commit',
      description: 'すべてのコミットをマージコミットとしてベースブランチに追加',
      icon: '🔀',
    },
    squash: {
      title: 'Squash and Merge',
      description: 'すべてのコミットを1つのコミットにまとめてマージ',
      icon: '🗜️',
    },
    rebase: {
      title: 'Rebase and Merge',
      description: 'コミットを再ベース化してベースブランチに追加',
      icon: '📐',
    },
  };

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      {/* Backdrop */}
      <div className="fixed inset-0 bg-black bg-opacity-50 transition-opacity" onClick={onClose} />

      {/* Modal */}
      <div className="flex min-h-full items-center justify-center p-4">
        <div className="relative bg-white rounded-lg shadow-xl max-w-lg w-full p-6">
          {/* Header */}
          <div className="flex items-start justify-between mb-4">
            <div className="flex items-center space-x-2">
              <div className="flex-shrink-0 flex items-center justify-center h-10 w-10 rounded-full bg-purple-100">
                <svg
                  className="h-6 w-6 text-purple-600"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
                  />
                </svg>
              </div>
              <div>
                <h3 className="text-lg font-medium text-gray-900">PRをマージ</h3>
                <p className="text-sm text-gray-500">PR #{prNumber}</p>
              </div>
            </div>
            <button
              onClick={onClose}
              className="text-gray-400 hover:text-gray-600 transition-colors"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M6 18L18 6M6 6l12 12"
                />
              </svg>
            </button>
          </div>

          {/* PR Title */}
          <div className="mb-4 p-3 bg-blue-50 border border-blue-200 rounded-lg">
            <p className="text-sm font-medium text-blue-900">{prTitle}</p>
          </div>

          {/* Merge Method Selection */}
          <div className="mb-6">
            <label className="block text-sm font-medium text-gray-700 mb-3">
              マージ方法を選択
            </label>
            <div className="space-y-2">
              {(['merge', 'squash', 'rebase'] as const).map((method) => {
                const info = mergeMethodInfo[method];
                return (
                  <label
                    key={method}
                    className={`flex items-start p-3 border rounded-lg cursor-pointer transition-all ${
                      mergeMethod === method
                        ? 'border-purple-500 bg-purple-50'
                        : 'border-gray-200 hover:border-gray-300 bg-white'
                    }`}
                  >
                    <input
                      type="radio"
                      name="mergeMethod"
                      value={method}
                      checked={mergeMethod === method}
                      onChange={(e) => setMergeMethod(e.target.value as typeof method)}
                      className="mt-1 h-4 w-4 text-purple-600 focus:ring-purple-500 border-gray-300"
                    />
                    <div className="ml-3 flex-1">
                      <div className="flex items-center space-x-2">
                        <span className="text-lg">{info.icon}</span>
                        <span className="text-sm font-medium text-gray-900">{info.title}</span>
                      </div>
                      <p className="mt-1 text-xs text-gray-500">{info.description}</p>
                    </div>
                  </label>
                );
              })}
            </div>
          </div>

          {/* Warning */}
          <div className="mb-6 p-3 bg-yellow-50 border border-yellow-200 rounded-lg">
            <div className="flex">
              <div className="flex-shrink-0">
                <svg
                  className="h-5 w-5 text-yellow-400"
                  fill="currentColor"
                  viewBox="0 0 20 20"
                >
                  <path
                    fillRule="evenodd"
                    d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z"
                    clipRule="evenodd"
                  />
                </svg>
              </div>
              <div className="ml-3">
                <h4 className="text-sm font-medium text-yellow-800">注意</h4>
                <p className="mt-1 text-xs text-yellow-700">
                  この操作は取り消すことができません。マージ後、PRはクローズされます。
                </p>
              </div>
            </div>
          </div>

          {/* Actions */}
          <div className="flex items-center justify-end space-x-3">
            <button
              onClick={onClose}
              disabled={isMerging}
              className="px-4 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              キャンセル
            </button>
            <button
              onClick={handleConfirm}
              disabled={isMerging}
              className="px-4 py-2 border border-transparent rounded-md text-sm font-medium text-white bg-purple-600 hover:bg-purple-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center space-x-2"
            >
              {isMerging ? (
                <>
                  <svg
                    className="animate-spin h-4 w-4 text-white"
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
                    ></circle>
                    <path
                      className="opacity-75"
                      fill="currentColor"
                      d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                    ></path>
                  </svg>
                  <span>マージ中...</span>
                </>
              ) : (
                <span>マージを実行</span>
              )}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
