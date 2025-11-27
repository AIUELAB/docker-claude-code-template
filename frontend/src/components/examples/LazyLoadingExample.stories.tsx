import type { Meta, StoryObj } from '@storybook/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import type { Decorator } from '@storybook/react';
import React from 'react';

import {
  LazyImageExample,
  VirtualListExample,
  CombinedLazyLoadingExample,
} from './LazyLoadingExample';
import { queryKeys } from '../../lib/queryClient';
import type { Article } from '../../types/api';

const generateMockArticles = (count: number): Article[] =>
  Array.from({ length: count }, (_, index) => ({
    canonical_url: `https://example.com/articles/${index + 1}`,
    site: ['zenn', 'qiita', 'github', 'cursor'][index % 4],
    lang: 'ja',
    title: `モック記事 ${index + 1}`,
    summary:
      'Storybook用の擬似データです。モックAPI相当のレスポンスを再現するための短いサマリーを表示します。',
    published_at: new Date(Date.now() - index * 86_400_000).toISOString(),
    reading_time: Math.round(Math.random() * 10),
    popularity_score: Math.random() * 20 + 70,
    quality_score: Math.random() * 20 + 70,
    security_score: Math.random() * 10 + 80,
    compatibility_score: Math.random() * 15 + 70,
    total_score: Math.random() * 20 + 75,
    should_adopt: index % 3 === 0,
    is_adopted: index % 5 === 0,
  }));

const withMockArticles: Decorator = (Story, context) => {
  const filters = (context.parameters.queryFilters as Record<string, unknown>[]) ?? [];
  const client = new QueryClient();

  filters.forEach((filter) => {
    const limit = typeof filter.limit === 'number' ? filter.limit : 50;
    const articles = generateMockArticles(limit);

    client.setQueryData(queryKeys.articles.list(filter), {
      articles,
      total: articles.length,
    });
  });

  return (
    <QueryClientProvider client={client}>
      <Story />
    </QueryClientProvider>
  );
};

const meta: Meta<typeof LazyImageExample> = {
  title: 'Examples/LazyLoading',
  component: LazyImageExample,
  decorators: [withMockArticles],
};

export default meta;

type Story = StoryObj<typeof LazyImageExample>;

export const LazyImages: Story = {};

export const VirtualList: StoryObj<typeof VirtualListExample> = {
  render: () => <VirtualListExample />,
  parameters: {
    queryFilters: [{ limit: 1000 }],
  },
};

export const CombinedLazyLoading: StoryObj<typeof CombinedLazyLoadingExample> = {
  render: () => <CombinedLazyLoadingExample />,
  parameters: {
    queryFilters: [{ limit: 500 }],
  },
};
