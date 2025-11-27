import type { Meta, StoryObj } from '@storybook/react';
import { UpdateStatsWidget } from './UpdateStatsWidget';
import type { UpdateStats } from '../../types/updates';

const meta: Meta<typeof UpdateStatsWidget> = {
  title: 'Updates/UpdateStatsWidget',
  component: UpdateStatsWidget,
  tags: ['autodocs'],
  parameters: {
    layout: 'padded',
  },
};

export default meta;

type Story = StoryObj<typeof UpdateStatsWidget>;

const mockStatsWithTrending: UpdateStats = {
  total_updates: 42,
  high_severity: 8,
  medium_severity: 20,
  low_severity: 14,
  trending_repos: 5,
  last_update: new Date(Date.now() - 3600000).toISOString(), // 1時間前
};

const mockStatsWithoutTrending: UpdateStats = {
  total_updates: 15,
  high_severity: 2,
  medium_severity: 8,
  low_severity: 5,
  trending_repos: 0,
  last_update: new Date(Date.now() - 86400000).toISOString(), // 1日前
};

const mockStatsHighActivity: UpdateStats = {
  total_updates: 127,
  high_severity: 35,
  medium_severity: 62,
  low_severity: 30,
  trending_repos: 12,
  last_update: new Date().toISOString(),
};

/**
 * デフォルト状態 - トレンドリポジトリあり
 */
export const Default: Story = {
  args: {
    stats: mockStatsWithTrending,
    loading: false,
  },
};

/**
 * トレンドリポジトリなし
 */
export const NoTrending: Story = {
  args: {
    stats: mockStatsWithoutTrending,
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
 * 最終更新なし
 */
export const NoLastUpdate: Story = {
  args: {
    stats: {
      ...mockStatsWithTrending,
      last_update: null,
    },
    loading: false,
  },
};
