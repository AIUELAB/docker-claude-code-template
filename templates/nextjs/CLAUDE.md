# Claude Code Next.js Development Instructions

## Language

**CRITICAL**: Respond in **Japanese (日本語)** unless explicitly asked otherwise.

## Project Overview

This is a Next.js 15 project with TypeScript, optimized for AI-assisted development with Claude Code + MCP integration.

**Tech Stack**:
- Next.js 15 (App Router)
- TypeScript 5.x
- React 19
- TailwindCSS 4
- Backend: Supabase/Firebase (optional)
- Testing: Vitest + Playwright

## Architecture

### App Router Structure

```
src/
├── app/                    # Next.js App Router
│   ├── (auth)/            # Route group: Auth pages
│   │   ├── login/
│   │   └── register/
│   ├── (dashboard)/       # Route group: Protected pages
│   │   └── dashboard/
│   ├── api/               # API Routes
│   │   └── [...]/route.ts
│   ├── layout.tsx         # Root layout
│   └── page.tsx           # Home page
├── components/
│   ├── ui/                # Reusable UI components
│   └── features/          # Feature-specific components
├── lib/
│   ├── actions/           # Server Actions
│   ├── hooks/             # Custom React hooks
│   ├── utils/             # Utility functions
│   └── validations/       # Zod schemas
├── services/              # External API clients
└── types/                 # TypeScript types
```

### Design Patterns

- **Server Components**: Default for all components
- **Client Components**: Add `'use client'` only when necessary
- **Server Actions**: For form submissions and mutations
- **Route Handlers**: For API endpoints

## MCP Server Strategy

### Default Enabled (Essential)

| MCP | Purpose | When to Use |
|-----|---------|-------------|
| **filesystem** | File operations | Always |
| **GitHub** | Version control | Always |

### Optional (Enable When Needed)

| MCP | Purpose | Enable Command |
|-----|---------|----------------|
| **Context7** | Next.js/React docs | `--c7` flag |
| **Playwright** | E2E testing | `--play` flag |
| **Supabase** | BaaS integration | Full profile |

## Coding Standards

### TypeScript Style

```typescript
// ✅ Good: Server Component with typed props
interface PageProps {
  params: Promise<{ slug: string }>;
  searchParams: Promise<{ [key: string]: string | string[] | undefined }>;
}

export default async function Page({ params, searchParams }: PageProps) {
  const { slug } = await params;
  const data = await fetchData(slug);

  return <Component data={data} />;
}
```

```typescript
// ✅ Good: Server Action with validation
'use server';

import { z } from 'zod';
import { revalidatePath } from 'next/cache';

const schema = z.object({
  title: z.string().min(1).max(100),
  content: z.string().min(1),
});

export async function createPost(formData: FormData) {
  const validated = schema.safeParse({
    title: formData.get('title'),
    content: formData.get('content'),
  });

  if (!validated.success) {
    return { error: validated.error.flatten() };
  }

  // ... create post logic
  revalidatePath('/posts');
  return { success: true };
}
```

### Naming Conventions

| Type | Convention | Example |
|------|------------|---------|
| Components | PascalCase | `UserCard.tsx` |
| Hooks | camelCase with use | `useAuth.ts` |
| Server Actions | camelCase | `createPost.ts` |
| Utils | camelCase | `formatDate.ts` |
| Types | PascalCase | `User.ts` |

### File Naming

```
components/
├── ui/
│   ├── Button.tsx         # Component
│   ├── Button.test.tsx    # Unit test
│   └── index.ts           # Barrel export
└── features/
    └── auth/
        ├── LoginForm.tsx
        └── LoginForm.test.tsx
```

## Slash Commands

Available commands in `.claude/commands/`:

- `/add-page` - Add a new page with layout
- `/add-api` - Add a new API route
- `/add-component` - Add a new component with tests
- `/test` - Run Vitest tests
- `/e2e` - Run Playwright E2E tests
- `/lint` - Run ESLint + Prettier

## Common Workflows

### Adding a New Page

1. Create page file in `app/[route]/page.tsx`
2. Add layout if needed `app/[route]/layout.tsx`
3. Create components in `components/features/`
4. Add server actions if needed
5. Write tests

### API Route Development

```typescript
// app/api/posts/route.ts
import { NextRequest, NextResponse } from 'next/server';

export async function GET(request: NextRequest) {
  const searchParams = request.nextUrl.searchParams;
  const page = searchParams.get('page') ?? '1';

  // ... fetch logic
  return NextResponse.json({ data: posts });
}

export async function POST(request: NextRequest) {
  const body = await request.json();
  // ... create logic
  return NextResponse.json({ data: newPost }, { status: 201 });
}
```

### Form Handling with Server Actions

```typescript
// components/features/posts/CreatePostForm.tsx
'use client';

import { useActionState } from 'react';
import { createPost } from '@/lib/actions/posts';

export function CreatePostForm() {
  const [state, action, isPending] = useActionState(createPost, null);

  return (
    <form action={action}>
      <input name="title" disabled={isPending} />
      <textarea name="content" disabled={isPending} />
      <button type="submit" disabled={isPending}>
        {isPending ? 'Creating...' : 'Create'}
      </button>
      {state?.error && <p className="text-red-500">{state.error}</p>}
    </form>
  );
}
```

## Testing

### Unit Tests (Vitest)

```bash
# Run all tests
npm test

# Run with coverage
npm run test:coverage

# Watch mode
npm run test:watch
```

### E2E Tests (Playwright)

```bash
# Run E2E tests
npm run test:e2e

# UI mode
npm run test:e2e:ui

# Generate tests
npx playwright codegen localhost:3000
```

## Security Rules

### Critical (Never Skip)

1. **Never** commit `.env.local` or any env files with secrets
2. **Always** validate user input with Zod
3. **Never** expose server-only code to client
4. **Always** use parameterized queries (no SQL injection)

### Important

1. Use `'use server'` directive for Server Actions
2. Implement CSRF protection for mutations
3. Use proper authentication middleware
4. Sanitize user-generated content

## Environment Variables

```bash
# Required
PROJECT_NAME=my-project
NEXT_PUBLIC_APP_URL=http://localhost:3000

# Database (choose one)
DATABASE_URL=postgresql://...
# or Supabase
NEXT_PUBLIC_SUPABASE_URL=https://xxx.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=xxx
SUPABASE_SERVICE_ROLE_KEY=xxx

# Optional - AI
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...

# Optional - Auth
NEXTAUTH_SECRET=xxx
NEXTAUTH_URL=http://localhost:3000
```

## Performance Optimization

### Image Optimization

```tsx
import Image from 'next/image';

<Image
  src="/hero.jpg"
  alt="Hero"
  width={1200}
  height={600}
  priority  // Above-the-fold images
  placeholder="blur"
/>
```

### Dynamic Imports

```tsx
import dynamic from 'next/dynamic';

const HeavyComponent = dynamic(() => import('./HeavyComponent'), {
  loading: () => <Skeleton />,
  ssr: false,  // Client-only if needed
});
```

### Caching Strategies

```typescript
// Static data (cached indefinitely)
const data = await fetch(url, { cache: 'force-cache' });

// Revalidate every hour
const data = await fetch(url, { next: { revalidate: 3600 } });

// No cache
const data = await fetch(url, { cache: 'no-store' });
```

## Troubleshooting

### Common Issues

```bash
# Clear Next.js cache
rm -rf .next

# Clear node_modules and reinstall
rm -rf node_modules package-lock.json
npm install

# Reset TypeScript
rm -rf node_modules/.cache
```

### Build Errors

```bash
# Check for TypeScript errors
npx tsc --noEmit

# Check for ESLint errors
npm run lint
```

## References

- [Next.js Documentation](https://nextjs.org/docs)
- [React 19 Documentation](https://react.dev)
- [TailwindCSS Documentation](https://tailwindcss.com/docs)
- [Vercel Deployment](https://vercel.com/docs)
