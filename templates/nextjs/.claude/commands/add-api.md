# Add a new API Route

Create a new API route with proper error handling and TypeScript types.

## Structure

```
src/app/api/[endpoint]/
├── route.ts       # Route handlers (GET, POST, PUT, DELETE)
└── types.ts       # Request/Response types (optional)
```

## Template

```typescript
// src/app/api/[endpoint]/route.ts
import { NextRequest, NextResponse } from 'next/server';
import { z } from 'zod';

// Request validation schema
const createSchema = z.object({
  name: z.string().min(1).max(100),
  // ... other fields
});

// GET - List/Read
export async function GET(request: NextRequest) {
  try {
    const searchParams = request.nextUrl.searchParams;
    const page = parseInt(searchParams.get('page') ?? '1');
    const limit = parseInt(searchParams.get('limit') ?? '10');

    // Fetch data from database/service
    const data = await fetchData({ page, limit });

    return NextResponse.json({
      data,
      pagination: { page, limit, total: data.length }
    });
  } catch (error) {
    console.error('GET error:', error);
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}

// POST - Create
export async function POST(request: NextRequest) {
  try {
    const body = await request.json();

    // Validate request body
    const validated = createSchema.safeParse(body);
    if (!validated.success) {
      return NextResponse.json(
        { error: 'Validation failed', details: validated.error.flatten() },
        { status: 400 }
      );
    }

    // Create resource
    const created = await createResource(validated.data);

    return NextResponse.json({ data: created }, { status: 201 });
  } catch (error) {
    console.error('POST error:', error);
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}
```

## Best Practices

1. **Validation**: Always validate input with Zod
2. **Error Handling**: Return appropriate HTTP status codes
3. **Logging**: Log errors for debugging
4. **Types**: Use TypeScript for request/response types
