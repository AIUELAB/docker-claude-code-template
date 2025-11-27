import React from 'react';

/**
 * TabNavigation - タブナビゲーションコンポーネント
 *
 * 11/2のモダンデザインを踏襲したタブUI
 */

export interface Tab {
  id: string;
  label: string;
  icon?: string;
  count?: number;
}

interface TabNavigationProps {
  tabs: Tab[];
  activeTab: string;
  onChange: (tabId: string) => void;
  className?: string;
}

export const TabNavigation: React.FC<TabNavigationProps> = ({
  tabs,
  activeTab,
  onChange,
  className = '',
}) => {
  return (
    <div className={`flex gap-2 flex-wrap ${className}`}>
      {tabs.map((tab) => {
        const isActive = activeTab === tab.id;

        return (
          <button
            key={tab.id}
            onClick={() => onChange(tab.id)}
            className={`
              relative
              px-6 py-3
              rounded-xl
              font-semibold text-sm
              transition-all duration-300 ease-in-out
              ${
                isActive
                  ? 'bg-gradient-to-r from-[#667eea] to-[#764ba2] text-white shadow-lg scale-105'
                  : 'bg-white/90 text-gray-700 hover:bg-white hover:shadow-md hover:-translate-y-0.5'
              }
              focus:outline-none focus:ring-2 focus:ring-purple-500 focus:ring-offset-2
            `}
          >
            {/* アイコンとラベル */}
            <span className="flex items-center gap-2">
              {tab.icon && <span className="text-lg">{tab.icon}</span>}
              <span>{tab.label}</span>
              {tab.count !== undefined && (
                <span
                  className={`
                    ml-1 px-2 py-0.5 rounded-full text-xs font-bold
                    ${isActive ? 'bg-white/20 text-white' : 'bg-purple-100 text-purple-700'}
                  `}
                >
                  {tab.count}
                </span>
              )}
            </span>

            {/* アクティブインジケーター */}
            {isActive && (
              <span className="absolute bottom-0 left-1/2 -translate-x-1/2 translate-y-1 w-12 h-1 bg-white rounded-full shadow-md" />
            )}
          </button>
        );
      })}
    </div>
  );
};

/**
 * 使用例:
 *
 * const tabs = [
 *   { id: 'dashboard', label: 'ダッシュボード', icon: '📊' },
 *   { id: 'articles', label: '記事一覧', icon: '📋', count: 1902 },
 *   { id: 'settings', label: '設定', icon: '⚙️' },
 * ];
 *
 * <TabNavigation
 *   tabs={tabs}
 *   activeTab={currentTab}
 *   onChange={setCurrentTab}
 * />
 */
