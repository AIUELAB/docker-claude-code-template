import type { Meta, StoryObj } from '@storybook/react';
import { ContributionStatsWidget } from './ContributionStatsWidget';
import type { ContributionStats } from '../../types/contributions';

const meta: Meta<typeof ContributionStatsWidget> = {
  title: 'Contributions/ContributionStatsWidget',
  component: ContributionStatsWidget,
  tags: ['autodocs'],
  parameters: {
    layout: 'padded',
  },
};

export default meta;

type Story = StoryObj<typeof ContributionStatsWidget>;

const mockStatsWithActivity: ContributionStats = {
  total_contributions: 48,
  issues: 18,
  pull_requests: 30,
  open_count: 12,
  closed_count: 16,
  merged_count: 20,
  merge_rate: 0.67, // 67%
  success_rate: 0.75, // 75%
  by_repository: {
    'anthropics/claude-code': 15,
    'openai/gpt-4': 20,
    'cursor/cursor': 13,
  },
  recent_activity: [
    {
      type: 'pull_request',
      repository: 'anthropics/claude-code',
      number: 123,
      title: 'Add new feature',
      status: 'merged',
      updated_at: new Date(Date.now() - 3600000).toISOString(),
    },
    {
      type: 'issue',
      repository: 'openai/gpt-4',
      number: 456,
      title: 'Bug report',
      status: 'open',
      updated_at: new Date(Date.now() - 7200000).toISOString(),
    },
  ],
  last_updated: new Date().toISOString(),
};

const mockStatsHighActivity: ContributionStats = {
  total_contributions: 127,
  issues: 42,
  pull_requests: 85,
  open_count: 25,
  closed_count: 32,
  merged_count: 70,
  merge_rate: 0.82, // 82%
  success_rate: 0.80, // 80%
  by_repository: {
    'anthropics/claude-code': 45,
    'openai/gpt-4': 52,
    'cursor/cursor': 30,
  },
  recent_activity: [],
  last_updated: new Date().toISOString(),
};

const mockStatsLowActivity: ContributionStats = {
  total_contributions: 8,
  issues: 5,
  pull_requests: 3,
  open_count: 3,
  closed_count: 3,
  merged_count: 2,
  merge_rate: 0.67, // 67%
  success_rate: 0.62, // 62%
  by_repository: {
    'anthropics/claude-code': 8,
  },
  recent_activity: [],
  last_updated: new Date(Date.now() - 86400000).toISOString(), // 1日前
};

/**
 * デフォルト表示（アクティビティあり）
 */
export const Default: Story = {
  args: {
    stats: mockStatsWithActivity,
    loading: false,
  },
};

/**
 * 高アクティビティ状態
 */
export const HighActivity: Story = {
  args: {
    stats: mockStatsHighActivity,
    loading: false,
  },
};

/**
 * 低アクティビティ状態
 */
export const LowActivity: Story = {
  args: {
    stats: mockStatsLowActivity,
    loading: false,
  },
};

/**
 * ローディング状態
 */
export const Loading: Story = {
  args: {
    stats: null,
    loading: true,
  },
};

/**
 * データなし状態
 */
export const NoData: Story = {
  args: {
    stats: null,
    loading: false,
  },
};

/**
 * 高マージ率（90%）
 */
export const HighMergeRate: Story = {
  args: {
    stats: {
      ...mockStatsWithActivity,
      pull_requests: 40,
      merged_count: 36,
      merge_rate: 0.9, // 90%
    },
    loading: false,
  },
};

/**
 * 低マージ率（30%）
 */
export const LowMergeRate: Story = {
  args: {
    stats: {
      ...mockStatsWithActivity,
      pull_requests: 40,
      merged_count: 12,
      merge_rate: 0.3, // 30%
    },
    loading: false,
  },
};

/**
 * Issue中心のアクティビティ
 */
export const IssueHeavy: Story = {
  args: {
    stats: {
      total_contributions: 50,
      issues: 40,
      pull_requests: 10,
      open_count: 20,
      closed_count: 23,
      merged_count: 7,
      merge_rate: 0.7,
      success_rate: 0.6,
      by_repository: {
        'anthropics/claude-code': 50,
      },
      recent_activity: [],
      last_updated: new Date().toISOString(),
    },
    loading: false,
  },
};
