# Add a new component

Create a new React component with proper TypeScript types and optional test file.

## Structure

```
src/components/
├── ui/              # Reusable UI components
│   └── Button/
│       ├── Button.tsx
│       ├── Button.test.tsx
│       └── index.ts
└── features/        # Feature-specific components
    └── auth/
        └── LoginForm/
            ├── LoginForm.tsx
            ├── LoginForm.test.tsx
            └── index.ts
```

## Templates

### Server Component (default)

```typescript
// src/components/[type]/[Name]/[Name].tsx
interface ${Name}Props {
  // Define props
}

export function ${Name}({ ...props }: ${Name}Props) {
  return (
    <div className="">
      {/* Component content */}
    </div>
  );
}
```

### Client Component

```typescript
// src/components/[type]/[Name]/[Name].tsx
'use client';

import { useState } from 'react';

interface ${Name}Props {
  // Define props
}

export function ${Name}({ ...props }: ${Name}Props) {
  const [state, setState] = useState();

  return (
    <div className="">
      {/* Component content */}
    </div>
  );
}
```

### Test File

```typescript
// src/components/[type]/[Name]/[Name].test.tsx
import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { ${Name} } from './${Name}';

describe('${Name}', () => {
  it('renders correctly', () => {
    render(<${Name} />);
    expect(screen.getByRole('...')).toBeInTheDocument();
  });
});
```

### Barrel Export

```typescript
// src/components/[type]/[Name]/index.ts
export { ${Name} } from './${Name}';
export type { ${Name}Props } from './${Name}';
```
