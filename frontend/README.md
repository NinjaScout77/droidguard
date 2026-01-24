# DroidGuard AI v2.0 - Frontend

Modern Next.js 14 frontend with real-time WebSocket updates for autonomous Android security testing.

## Tech Stack

- **Framework:** Next.js 14 (App Router)
- **Language:** TypeScript
- **Styling:** Tailwind CSS
- **UI Components:** Radix UI primitives
- **State Management:** Zustand + TanStack React Query
- **Real-time:** Socket.IO Client
- **HTTP Client:** Axios

## Getting Started

```bash
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

## Environment Variables

Create `.env.local`:
```env
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000
```

## Features

- ✅ Dashboard with scan stats
- ✅ Real-time scan progress via WebSocket
- ✅ Decision Gate UI for exploit approval
- ✅ Finding management
- ✅ Multi-format report downloads

See full documentation in project root.
