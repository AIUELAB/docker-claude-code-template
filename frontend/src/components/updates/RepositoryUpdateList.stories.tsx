import type { Meta, StoryObj } from '@storybook/react';
import { RepositoryUpdateList } from './RepositoryUpdateList';
import type { RepositoryUpdate } from '../../types/updates';

const meta: Meta<typeof RepositoryUpdateList> = {
  title: 'Updates/RepositoryUpdateList',
  component: RepositoryUpdateList,
  tags: ['autodocs'],
  parameters: {
    layout: 'fullscreen',
  },
};

export default meta;

type Story = StoryObj<typeof RepositoryUpdateList>;

const mockUpdates: RepositoryUpdate[] = [
  {
    repository: 'anthropics/claude-code',
    timestamp: new Date(Date.now() - 3600000).toISOString(), // 1時間前
    changes: [
      {
        field: 'stars',
        old_value: 15000,
        new_value: 15420,
        diff: 420,
        severity: 'high',
        reason: 'スター数が大幅に増加しました',
      },
      {
        field: 'forks',
        old_value: 1200,
        new_value: 1245,
        diff: 45,
        severity: 'medium',
        reason: 'フォーク数が増加しました',
      },
    ],
    total_severity: 'high',
  },
  {
    repository: 'openai/gpt-4',
    timestamp: new Date(Date.now() - 86400000).toISOString(), // 1日前
    changes: [
      {
        field: 'contributors',
        old_value: 85,
        new_value: 92,
        diff: 7,
        severity: 'medium',
        reason: '新しいコントリビューターが増えました',
      },
    ],
    total_severity: 'medium',
  },
  {
    repository: 'cursor/cursor',
    timestamp: new Date(Date.now() - 172800000).toISOString(), // 2日前
    changes: [
      {
        field: 'open_issues',
        old_value: 45,
        new_value: 38,
        diff: -7,
        severity: 'low',
        reason: 'イシューが解決されました',
      },
    ],
    total_severity: 'low',
  },
  {
    repository: 'microsoft/copilot',
    timestamp: new Date(Date.now() - 259200000).toISOString(), // 3日前
    changes: [
      {
        field: 'license',
        old_value: 'MIT',
        new_value: 'Apache-2.0',
        diff: null,
        severity: 'high',
        reason: 'ライセンスが変更されました',
      },
    ],
    total_severity: 'high',
  },
];

/**
 * デフォルト表示（更新履歴あり）
 */
export const Default: Story = {
  args: {
    updates: mockUpdates,
    loading: false,
  },
};

/**
 * 上位3件のみ表示
 */
export const TopThree: Story = {
  args: {
    updates: mockUpdates,
    loading: false,
    limit: 3,
  },
};

/**
 * 単一更新
 */
export const SingleUpdate: Story = {
  args: {
    updates: [mockUpdates[0]],
    loading: false,
  },
};

/**
 * ローディング状態
 */
export const Loading: Story = {
  args: {
    updates: [],
    loading: true,
  },
};

/**
 * データなし状態
 */
export const Empty: Story = {
  args: {
    updates: [],
    loading: false,
  },
};

/**
 * 多数の変化を含む更新
 */
export const ManyChanges: Story = {
  args: {
    updates: [
      {
        repository: 'anthropics/claude-code',
        timestamp: new Date().toISOString(),
        changes: [
          {
            field: 'stars',
            old_value: 15000,
            new_value: 15800,
            diff: 800,
            severity: 'high',
            reason: 'スター数が急増しました',
          },
          {
            field: 'forks',
            old_value: 1200,
            new_value: 1350,
            diff: 150,
            severity: 'high',
            reason: 'フォーク数が急増しました',
          },
          {
            field: 'contributors',
            old_value: 50,
            new_value: 65,
            diff: 15,
            severity: 'medium',
            reason: '新規コントリビューター増加',
          },
          {
            field: 'watchers',
            old_value: 800,
            new_value: 850,
            diff: 50,
            severity: 'low',
            reason: 'ウォッチャー増加',
          },
        ],
        total_severity: 'high',
      },
    ],
    loading: false,
  },
};
