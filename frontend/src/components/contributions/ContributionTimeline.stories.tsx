import type { Meta, StoryObj } from '@storybook/react';
import { ContributionTimeline } from './ContributionTimeline';
import type { Contribution } from '../../types/contributions';

const meta: Meta<typeof ContributionTimeline> = {
  title: 'Contributions/ContributionTimeline',
  component: ContributionTimeline,
  tags: ['autodocs'],
  parameters: {
    layout: 'fullscreen',
  },
};

export default meta;

type Story = StoryObj<typeof ContributionTimeline>;

const mockTimelineContributions: Contribution[] = [
  {
    contribution_id: 'pr-001',
    type: 'pull_request',
    repository: 'anthropics/claude-code',
    number: 125,
    title: 'feat: Add multi-file editing support',
    url: 'https://github.com/anthropics/claude-code/pull/125',
    status: 'merged',
    created_at: new Date(Date.now() - 3600000).toISOString(), // 1時間前
    updated_at: new Date(Date.now() - 1800000).toISOString(),
    closed_at: new Date(Date.now() - 1800000).toISOString(),
    merged_at: new Date(Date.now() - 1800000).toISOString(),
    labels: ['enhancement', 'feature'],
    metadata: { milestone: 'v1.6.0', files_changed: 25 },
  },
  {
    contribution_id: 'issue-001',
    type: 'issue',
    repository: 'anthropics/claude-code',
    number: 456,
    title: '[Bug] Code suggestions not working in TypeScript files',
    url: 'https://github.com/anthropics/claude-code/issues/456',
    status: 'closed',
    created_at: new Date(Date.now() - 86400000).toISOString(), // 1日前
    updated_at: new Date(Date.now() - 43200000).toISOString(),
    closed_at: new Date(Date.now() - 43200000).toISOString(),
    merged_at: null,
    labels: ['bug', 'typescript'],
    metadata: {},
  },
  {
    contribution_id: 'pr-002',
    type: 'pull_request',
    repository: 'anthropics/claude-code',
    number: 124,
    title: 'fix: Resolve memory leak in diff viewer',
    url: 'https://github.com/anthropics/claude-code/pull/124',
    status: 'merged',
    created_at: new Date(Date.now() - 172800000).toISOString(), // 2日前
    updated_at: new Date(Date.now() - 129600000).toISOString(),
    closed_at: new Date(Date.now() - 129600000).toISOString(),
    merged_at: new Date(Date.now() - 129600000).toISOString(),
    labels: ['bug', 'performance'],
    metadata: { reviewers: ['maintainer1', 'maintainer2'] },
  },
  {
    contribution_id: 'pr-003',
    type: 'pull_request',
    repository: 'anthropics/claude-code',
    number: 123,
    title: 'docs: Update API documentation',
    url: 'https://github.com/anthropics/claude-code/pull/123',
    status: 'merged',
    created_at: new Date(Date.now() - 259200000).toISOString(), // 3日前
    updated_at: new Date(Date.now() - 216000000).toISOString(),
    closed_at: new Date(Date.now() - 216000000).toISOString(),
    merged_at: new Date(Date.now() - 216000000).toISOString(),
    labels: ['documentation'],
    metadata: {},
  },
  {
    contribution_id: 'issue-002',
    type: 'issue',
    repository: 'anthropics/claude-code',
    number: 455,
    title: '[Feature Request] Support for Rust language',
    url: 'https://github.com/anthropics/claude-code/issues/455',
    status: 'open',
    created_at: new Date(Date.now() - 345600000).toISOString(), // 4日前
    updated_at: new Date(Date.now() - 302400000).toISOString(),
    closed_at: null,
    merged_at: null,
    labels: ['enhancement', 'language-support'],
    metadata: { reactions: { '+1': 28, 'heart': 12 } },
  },
  {
    contribution_id: 'pr-004',
    type: 'pull_request',
    repository: 'anthropics/claude-code',
    number: 122,
    title: 'refactor: Modernize codebase to ES2023',
    url: 'https://github.com/anthropics/claude-code/pull/122',
    status: 'merged',
    created_at: new Date(Date.now() - 604800000).toISOString(), // 7日前
    updated_at: new Date(Date.now() - 518400000).toISOString(),
    closed_at: new Date(Date.now() - 518400000).toISOString(),
    merged_at: new Date(Date.now() - 518400000).toISOString(),
    labels: ['refactor', 'technical-debt'],
    metadata: { files_changed: 142 },
  },
];

/**
 * デフォルト表示（時系列タイムライン）
 */
export const Default: Story = {
  args: {
    contributions: mockTimelineContributions,
    loading: false,
  },
};

/**
 * 短期間のタイムライン（3件）
 */
export const ShortTimeline: Story = {
  args: {
    contributions: mockTimelineContributions.slice(0, 3),
    loading: false,
  },
};

/**
 * 単一イベント
 */
export const SingleEvent: Story = {
  args: {
    contributions: [mockTimelineContributions[0]],
    loading: false,
  },
};

/**
 * ローディング状態
 */
export const Loading: Story = {
  args: {
    contributions: [],
    loading: true,
  },
};

/**
 * データなし状態
 */
export const Empty: Story = {
  args: {
    contributions: [],
    loading: false,
  },
};

/**
 * Pull Requestのみのタイムライン
 */
export const PullRequestsOnly: Story = {
  args: {
    contributions: mockTimelineContributions.filter((c) => c.type === 'pull_request'),
    loading: false,
  },
};

/**
 * Issueのみのタイムライン
 */
export const IssuesOnly: Story = {
  args: {
    contributions: mockTimelineContributions.filter((c) => c.type === 'issue'),
    loading: false,
  },
};

/**
 * 高アクティビティタイムライン（多数のイベント）
 */
export const HighActivity: Story = {
  args: {
    contributions: [
      ...mockTimelineContributions,
      {
        contribution_id: 'pr-005',
        type: 'pull_request',
        repository: 'anthropics/claude-code',
        number: 126,
        title: 'feat: Add dark mode support',
        url: 'https://github.com/anthropics/claude-code/pull/126',
        status: 'open',
        created_at: new Date(Date.now() - 7200000).toISOString(),
        updated_at: new Date(Date.now() - 3600000).toISOString(),
        closed_at: null,
        merged_at: null,
        labels: ['enhancement', 'ui'],
        metadata: {},
      },
      {
        contribution_id: 'issue-003',
        type: 'issue',
        repository: 'anthropics/claude-code',
        number: 457,
        title: '[Bug] Extension crashes on startup',
        url: 'https://github.com/anthropics/claude-code/issues/457',
        status: 'open',
        created_at: new Date(Date.now() - 10800000).toISOString(),
        updated_at: new Date(Date.now() - 7200000).toISOString(),
        closed_at: null,
        merged_at: null,
        labels: ['bug', 'critical'],
        metadata: {},
      },
    ],
    loading: false,
  },
};

/**
 * マージ済みPRが多いタイムライン
 */
export const MostlyMerged: Story = {
  args: {
    contributions: mockTimelineContributions.map((c) =>
      c.type === 'pull_request'
        ? {
            ...c,
            status: 'merged' as const,
            closed_at: c.created_at,
            merged_at: c.created_at,
          }
        : c
    ),
    loading: false,
  },
};
