import type { Meta, StoryObj } from '@storybook/react';
import { TrendingReposList } from './TrendingReposList';
import type { TrendingRepository } from '../../types/updates';

const meta: Meta<typeof TrendingReposList> = {
  title: 'Updates/TrendingReposList',
  component: TrendingReposList,
  tags: ['autodocs'],
  parameters: {
    layout: 'padded',
  },
};

export default meta;

type Story = StoryObj<typeof TrendingReposList>;

const mockTrendingRepos: TrendingRepository[] = [
  {
    repository: 'anthropics/claude-code',
    stars_increase: 1250,
    period_days: 7,
    current_stars: 15420,
    severity: 'high',
  },
  {
    repository: 'openai/gpt-4',
    stars_increase: 820,
    period_days: 7,
    current_stars: 42300,
    severity: 'high',
  },
  {
    repository: 'cursor/cursor',
    stars_increase: 450,
    period_days: 7,
    current_stars: 8950,
    severity: 'medium',
  },
  {
    repository: 'microsoft/copilot',
    stars_increase: 280,
    period_days: 7,
    current_stars: 23100,
    severity: 'medium',
  },
  {
    repository: 'vercel/ai-sdk',
    stars_increase: 120,
    period_days: 7,
    current_stars: 5670,
    severity: 'low',
  },
];

/**
 * デフォルト表示（トレンドあり）
 */
export const Default: Story = {
  args: {
    repos: mockTrendingRepos,
    loading: false,
  },
};

/**
 * 上位3件のみ表示
 */
export const TopThree: Story = {
  args: {
    repos: mockTrendingRepos,
    loading: false,
    limit: 3,
  },
};

/**
 * 少数のトレンド（2件）
 */
export const FewRepos: Story = {
  args: {
    repos: mockTrendingRepos.slice(0, 2),
    loading: false,
  },
};

/**
 * 単一リポジトリ
 */
export const SingleRepo: Story = {
  args: {
    repos: [mockTrendingRepos[0]],
    loading: false,
  },
};

/**
 * ローディング状態
 */
export const Loading: Story = {
  args: {
    repos: [],
    loading: true,
  },
};

/**
 * データなし状態
 */
export const Empty: Story = {
  args: {
    repos: [],
    loading: false,
  },
};

/**
 * 大量のデータ（10件）
 */
export const ManyRepos: Story = {
  args: {
    repos: [
      ...mockTrendingRepos,
      {
        repository: 'facebook/react',
        stars_increase: 95,
        period_days: 7,
        current_stars: 228000,
        severity: 'low',
      },
      {
        repository: 'vuejs/vue',
        stars_increase: 78,
        period_days: 7,
        current_stars: 207000,
        severity: 'low',
      },
      {
        repository: 'angular/angular',
        stars_increase: 65,
        period_days: 7,
        current_stars: 95000,
        severity: 'low',
      },
      {
        repository: 'sveltejs/svelte',
        stars_increase: 52,
        period_days: 7,
        current_stars: 78000,
        severity: 'low',
      },
      {
        repository: 'solidjs/solid',
        stars_increase: 38,
        period_days: 7,
        current_stars: 32000,
        severity: 'low',
      },
    ],
    loading: false,
  },
};
