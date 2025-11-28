# Add a new page

Create a new page at the specified route with the following structure:

1. **Page Component** (`src/app/[route]/page.tsx`)
   - Server Component by default
   - Proper TypeScript types for params/searchParams
   - SEO metadata

2. **Layout** (if needed) (`src/app/[route]/layout.tsx`)
   - Only if specific layout is required

3. **Components** (`src/components/features/[feature]/`)
   - Feature-specific components
   - Client components marked with 'use client'

## Usage

Specify the route path when running this command, e.g., `/about`, `/dashboard/settings`

## Template

```typescript
// src/app/[route]/page.tsx
import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'Page Title',
  description: 'Page description',
};

interface PageProps {
  params: Promise<{ slug?: string }>;
  searchParams: Promise<{ [key: string]: string | string[] | undefined }>;
}

export default async function Page({ params, searchParams }: PageProps) {
  // Fetch data if needed

  return (
    <main className="container mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold">Page Title</h1>
      {/* Page content */}
    </main>
  );
}
```
