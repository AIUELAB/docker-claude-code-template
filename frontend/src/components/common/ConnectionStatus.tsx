import React from 'react';
import { WebSocketStatus } from '../../hooks/useWebSocket';

interface ConnectionStatusProps {
  status: WebSocketStatus;
  onReconnect?: () => void;
}

export const ConnectionStatus: React.FC<ConnectionStatusProps> = ({ status, onReconnect }) => {
  const statusConfig = {
    connecting: {
      icon: '🔄',
      text: '接続中...',
      color: 'bg-yellow-50 text-yellow-700 border-yellow-200',
      showReconnect: false,
    },
    connected: {
      icon: '✅',
      text: 'リアルタイム更新中',
      color: 'bg-green-50 text-green-700 border-green-200',
      showReconnect: false,
    },
    disconnected: {
      icon: '⚠️',
      text: '切断されました',
      color: 'bg-gray-50 text-gray-700 border-gray-200',
      showReconnect: true,
    },
    error: {
      icon: '❌',
      text: '接続エラー',
      color: 'bg-red-50 text-red-700 border-red-200',
      showReconnect: true,
    },
  };

  const config = statusConfig[status];

  return (
    <div className={`flex items-center justify-between px-4 py-2 border-l-4 ${config.color} rounded`}>
      <div className="flex items-center space-x-2">
        <span className="text-lg">{config.icon}</span>
        <span className="text-sm font-medium">{config.text}</span>
      </div>
      {config.showReconnect && onReconnect && (
        <button
          onClick={onReconnect}
          className="px-3 py-1 text-xs font-medium text-white bg-blue-600 hover:bg-blue-700 rounded transition-colors"
        >
          再接続
        </button>
      )}
    </div>
  );
};
