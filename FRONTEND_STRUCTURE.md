# Frontend Structure Documentation

## Overview

**Rapid Seal** is a Next.js-based web application for smart water leak detection and maintenance coordination. The frontend is built with Next.js 16, React 19, TypeScript, and Tailwind CSS, following the **App Router** architecture.

---

## Technology Stack

| Technology | Version | Purpose |
|------------|---------|---------|
| **Next.js** | 16.0.0 | React framework with app router |
| **React** | 19.2.0 | UI library |
| **TypeScript** | ^5 | Type safety |
| **Tailwind CSS** | ^4.1.9 | Utility-first styling |
| **Radix UI** | Various | Accessible component primitives |
| **Lucide React** | ^0.454.0 | Icon library |
| **Recharts** | 2.15.4 | Data visualization |
| **React Markdown** | ^10.1.0 | Markdown rendering (AI chat) |
| **React Syntax Highlighter** | ^16.1.0 | Code syntax highlighting (AI chat) |
| **Vercel Analytics** | latest | User analytics |

---

## Project Structure

```
SUMNet/
├── app/                          # Next.js App Router directory
│   ├── layout.tsx                # Root layout with metadata & fonts
│   ├── page.tsx                  # Dashboard home page (/)
│   ├── globals.css               # Global Tailwind CSS styles
│   ├── analytics/                # Analytics page route
│   │   └── page.tsx              # SAP Analytics Cloud dashboard
│   ├── components/               # Page-specific components
│   │   ├── AIAssistantSidebar.tsx  # AI chat sidebar component
│   │   ├── Simulator.tsx         # Telemetry simulator (not used)
│   │   └── TechnicianDashboard.tsx # Technician BI metrics
│   ├── lib/                      # App-specific utilities
│   │   └── api.ts                # Backend API client
│   ├── simulator/                # Simulator page route
│   │   └── page.tsx              # Telemetry simulation tool
│   └── technician/               # Technician portal routes
│       ├── layout.tsx            # Auth provider wrapper
│       ├── page.tsx              # Work orders list page
│       ├── login/                # Login route
│       │   └── page.tsx          # Login form (simple email input)
│       └── [workorderId]/        # Dynamic work order detail route
│           └── page.tsx          # Individual work order details
├── components/                   # Shared/reusable components
│   ├── theme-provider.tsx        # Dark mode theme provider
│   └── ui/                       # Radix UI component library (50+ components)
│       ├── button.tsx
│       ├── card.tsx
│       ├── input.tsx
│       ├── badge.tsx
│       ├── select.tsx
│       ├── toast.tsx
│       └── ... (40+ other components)
├── hooks/                        # Custom React hooks
│   ├── use-mobile.ts             # Mobile detection hook
│   └── use-toast.ts              # Toast notification hook
├── lib/                          # Global utilities
│   ├── api.ts                    # Backend API client (shared)
│   ├── auth-context.tsx          # Authentication context provider
│   └── utils.ts                  # Utility functions (cn, etc.)
├── public/                       # Static assets
│   ├── Story 1.0.jpg             # SAP Analytics Cloud dashboard image
│   ├── icon-light-32x32.png      # Light mode favicon
│   ├── icon-dark-32x32.png       # Dark mode favicon
│   ├── icon.svg                  # SVG favicon
│   └── apple-icon.png            # Apple touch icon
├── styles/                       # Legacy styles (may be unused)
│   └── globals.css
├── next.config.mjs               # Next.js configuration
├── tsconfig.json                 # TypeScript configuration
├── tailwind.config.js            # Tailwind CSS configuration (implied)
├── postcss.config.mjs            # PostCSS configuration
├── components.json               # Shadcn UI configuration
└── package.json                  # Dependencies and scripts
```

---

## Routing & Pages

### App Router Structure

The application uses **Next.js App Router** with file-based routing:

| Route | File | Description |
|-------|------|-------------|
| `/` | `app/page.tsx` | **Dashboard Home** - KPIs, live telemetry, SAP Analytics image |
| `/analytics` | `app/analytics/page.tsx` | **Analytics Dashboard** - Full-page SAP Analytics Cloud dashboard |
| `/simulator` | `app/simulator/page.tsx` | **Telemetry Simulator** - Send test sensor data to backend |
| `/technician` | `app/technician/page.tsx` | **Technician Work Orders** - List of assigned work orders |
| `/technician/login` | `app/technician/login/page.tsx` | **Login Page** - Simple email-based login |
| `/technician/[workorderId]` | `app/technician/[workorderId]/page.tsx` | **Work Order Details** - Individual work order management |

---

## Key Features & Components

### 1. **Dashboard Home (`/`)**
- **KPI Cards**: Open work orders, completed orders, high-risk segments
- **Live Telemetry Table**: Real-time sensor data from HANA Cloud
  - Auto-refresh every 10 seconds
  - Filter by segment and sensor
  - Risk level indicators (High/Medium/Normal)
- **SAP Analytics Cloud**: Embedded dashboard image
- **Quick Actions**: Navigation to technician portal and simulator

**Key Components**:
- `Card`, `Badge`, `Button`, `Select` (from `components/ui/`)
- `api.getSummary()`, `api.getTelemetry()`, `api.getSegments()`, `api.getSensors()`

---

### 2. **Technician Portal (`/technician`)**
- **Performance Dashboard**: BI metrics for technician (powered by `TechnicianDashboard.tsx`)
  - Total work orders, active orders, high priority, completion rate
  - Status breakdown (pending, in-progress, needs review, completed)
  - Average completion time
- **Work Orders List**: Filterable and sortable list
  - Filter by status: All, Pending, In Progress, Completed, Needs Review
  - Sort by: Leak probability (priority) or creation time
  - Leak probability badge (red for ≥50%)
- **AI Assistant Button**: Opens `AIAssistantSidebar` component

**Authentication**:
- Protected by `AuthProvider` from `lib/auth-context.tsx`
- Session-based authentication (email stored in `sessionStorage`)
- Redirects to `/technician/login` if not authenticated

**Key Components**:
- `TechnicianDashboard` (custom BI component)
- `AIAssistantSidebar` (AI chat sidebar)
- `api.getWorkOrders()`, `api.getTechnicianStats()`

---

### 3. **Work Order Details (`/technician/[workorderId]`)**
- **Work Order Info**: ID, segment, alert, timestamps, assigned technician
- **Workflow Actions**:
  - **Start Work Order** (PENDING → IN_PROGRESS)
  - **Upload Repair Photo** (IN_PROGRESS → AI QA verification)
  - **Re-upload Photo** (NEEDS_REVIEW → retry verification)
- **AI-Powered QA Verification**:
  - Uploads image to backend (`/workorders/{id}/upload_image`)
  - Backend calls Google Gemini Vision API (`image_qa.py`)
  - Auto-completes if leak fixed, or marks as NEEDS_REVIEW if leak persists
- **Status Cards**:
  - **NEEDS_REVIEW**: Orange alert with instructions to re-upload
  - **COMPLETED**: Green success message

**Key Components**:
- `Input` (file upload), `Button`, `Badge`, `Card`
- `api.startWorkOrder()`, `api.uploadImage()`
- `useToast()` for user feedback

---

### 4. **AI Assistant Sidebar (`AIAssistantSidebar.tsx`)**
A **GitHub Copilot-style** chat sidebar powered by **Google Gemini 2.5 Flash**.

**Features**:
- Slide-in panel from right side
- Chat interface with user/assistant messages
- **Quick Actions**: Predefined questions (e.g., "Show my high priority work orders", "What's the weather in Singapore today?")
- **Markdown Support**: Renders formatted responses with code syntax highlighting
- **Context Awareness**: Passes `technician_email` and `current_workorder` to backend

**Backend Integration**:
- Calls `/chat` endpoint with message and context
- Backend uses automatic function calling (AFC) with 5 tools:
  - `get_work_orders()`, `get_system_statistics()`, `get_segment_analysis()`, `get_high_priority_alerts()`, `get_weather()`
- Displays responses with syntax highlighting (Prism.js + oneDark theme)

**UI Components**:
- `Button`, `Input`, `Badge`, `Separator`
- `ReactMarkdown` with custom code renderer
- `SyntaxHighlighter` for code blocks

---

### 5. **Telemetry Simulator (`/simulator`)**
- **Input Form**: Configure sensor data (sensor ID, segment ID, flow rate, pressure, temperature)
- **Technician Assignment**: Specify technician email for work order assignment
- **Quick Generate Buttons**:
  - **Generate Normal**: Safe telemetry values
  - **Generate Leak**: High-risk values (triggers leak detection)
- **Results Panel**: Shows ML model prediction, alert creation, work order assignment
- **Auto-create Work Orders**: If high risk detected, creates work order and triggers BPA workflow

**Key Components**:
- `Input`, `Label`, `Button`, `Card`, `Badge`
- `api.ingestTelemetry()`

---

### 6. **Analytics Page (`/analytics`)**
- Displays full-page SAP Analytics Cloud dashboard image (`Story 1.0.jpg`)
- Static image with fallback error message

---

## Authentication System

### `lib/auth-context.tsx`
- **Context Provider**: `AuthProvider` wraps technician routes
- **State Management**: Stores `technicianEmail` in `sessionStorage`
- **Methods**:
  - `login(email)`: Sets email and saves to session storage
  - `logout()`: Clears email and session storage
  - `isAuthenticated`: Boolean flag

### Login Flow
1. User visits `/technician/login`
2. Enters email (no password required - demo system)
3. Calls `login(email)` → stores in session storage
4. Redirects to `/technician`
5. Protected routes check `isAuthenticated`, redirect if false

---

## API Client (`lib/api.ts`)

### Backend URL
- Default: `http://localhost:5000`
- Override with: `NEXT_PUBLIC_BACKEND_URL` environment variable

### API Methods

| Method | Endpoint | Description |
|--------|----------|-------------|
| `ingestTelemetry(data)` | `POST /ingest-telemetry` | Send sensor data |
| `getWorkOrders(assignedTo?, status?, sortBy?)` | `GET /workorders` | Fetch work orders |
| `startWorkOrder(workorderId)` | `POST /workorders/{id}/start` | Start work order |
| `uploadImage(workorderId, file, uploadedBy)` | `POST /workorders/{id}/upload_image` | Upload repair photo |
| `getSummary()` | `GET /summary` | Get dashboard KPIs |
| `getTelemetry(segmentId?, sensorId?, limit?)` | `GET /telemetry` | Get telemetry records |
| `getSegments()` | `GET /segments` | Get unique segment IDs |
| `getSensors(segmentId?)` | `GET /sensors` | Get unique sensor IDs |
| `getTechnicianStats(assignedTo)` | `GET /technician/stats` | Get technician BI metrics |

### TypeScript Interfaces
- `TelemetryData`: Sensor input data
- `WorkOrder`: Work order with leak probability
- `SummaryStats`: Dashboard KPIs
- `TelemetryRecord`: Telemetry table row
- `TechnicianStats`: Technician performance metrics

---

## UI Component Library

### Source
Built with **Radix UI** primitives and **shadcn/ui** conventions.

### Component Categories

#### Form Components
- `button.tsx`, `input.tsx`, `textarea.tsx`, `checkbox.tsx`, `switch.tsx`, `radio-group.tsx`, `select.tsx`, `slider.tsx`, `calendar.tsx`, `input-otp.tsx`

#### Layout Components
- `card.tsx`, `separator.tsx`, `accordion.tsx`, `tabs.tsx`, `collapsible.tsx`, `resizable.tsx`, `scroll-area.tsx`, `sidebar.tsx`

#### Overlay Components
- `dialog.tsx`, `alert-dialog.tsx`, `drawer.tsx`, `sheet.tsx`, `popover.tsx`, `tooltip.tsx`, `hover-card.tsx`, `context-menu.tsx`, `dropdown-menu.tsx`, `menubar.tsx`, `navigation-menu.tsx`

#### Feedback Components
- `toast.tsx`, `toaster.tsx`, `alert.tsx`, `badge.tsx`, `skeleton.tsx`, `spinner.tsx`, `progress.tsx`

#### Data Display
- `table.tsx`, `chart.tsx`, `carousel.tsx`, `avatar.tsx`, `aspect-ratio.tsx`, `empty.tsx`, `kbd.tsx`

#### Utility Components
- `form.tsx`, `command.tsx`, `pagination.tsx`, `breadcrumb.tsx`, `field.tsx`, `item.tsx`, `button-group.tsx`, `input-group.tsx`, `toggle.tsx`, `toggle-group.tsx`

#### Hooks
- `use-toast.ts`: Toast notification management
- `use-mobile.ts`: Mobile breakpoint detection

---

## Styling System

### Tailwind CSS
- **Configuration**: `tailwind.config.js` (implied from `postcss.config.mjs`)
- **Custom Animations**: `tailwindcss-animate` plugin
- **Utility Library**: `clsx` + `tailwind-merge` (from `lib/utils.ts`)

### Design Tokens
- **Colors**: `primary`, `secondary`, `muted`, `destructive`, `border`, `foreground`, `background`
- **Font**: Geist (sans) and Geist Mono (from Next.js fonts)
- **Icons**: Lucide React (tree-shakable icons)

### Color Coding
- **Red**: High risk, errors, destructive actions
- **Yellow**: Pending, warnings
- **Blue**: In progress, informational
- **Green**: Completed, success
- **Orange**: Needs review, manual intervention

---

## State Management

### Approach
- **React Hooks**: `useState`, `useEffect` for local state
- **Context API**: `AuthContext` for authentication
- **No Redux/Zustand**: Simple state management for this application

### Data Fetching
- **No SWR/React Query**: Direct `fetch` calls in components
- **Auto-refresh**: `setInterval` for live telemetry (10-second intervals)
- **Loading States**: Local `loading` flags for each API call

---

## Environment Variables

### Required Variables
- `NEXT_PUBLIC_BACKEND_URL`: Backend API base URL (default: `http://localhost:5000`)
- `NEXT_PUBLIC_DEFAULT_TECHNICIAN`: Default technician email for simulator (e.g., `jianwen0414@gmail.com`)
- `NEXT_PUBLIC_SAC_IFRAME_URL`: SAP Analytics Cloud iframe URL (unused in current implementation)

### Configuration Files
- `.env.local`: Local development environment variables
- `next.config.mjs`: Next.js configuration

---

## Key User Flows

### Flow 1: Technician Login & Work Order Management
1. Visit `/technician/login`
2. Enter email → Login
3. View performance dashboard and work orders list
4. Filter/sort work orders
5. Click "View Details" → `/technician/{workorderId}`
6. Start work order (if PENDING)
7. Upload repair photo → AI QA verification
8. If leak detected → NEEDS_REVIEW (re-upload)
9. If leak fixed → COMPLETED (auto-redirect)

### Flow 2: AI Assistant Usage
1. On `/technician` page, click "AI Assistant" button
2. Sidebar opens from right
3. Select quick action or type custom question
4. AI responds with Markdown-formatted answer
5. AI can call backend functions (work orders, weather, statistics)
6. View formatted responses with code highlighting

### Flow 3: Telemetry Simulation
1. Visit `/simulator`
2. Configure sensor data or use "Generate Leak" button
3. Enter technician email
4. Click "Send Telemetry"
5. Backend processes data → ML prediction
6. If high risk: Creates alert + work order + triggers BPA
7. View results panel with IDs
8. Click "View Work Order" → Navigate to work order details

---

## Performance Optimizations

### Current Optimizations
- **Tree-shaking**: Lucide React icons are tree-shakable
- **Code Splitting**: Next.js automatic code splitting by route
- **Image Optimization**: Next.js `<Image>` component (not currently used)
- **Auto-refresh Cleanup**: `clearInterval` on component unmount

### Potential Improvements
- Use `next/image` for SAP Analytics Cloud dashboard image
- Implement SWR or React Query for data fetching with caching
- Add pagination for telemetry table (currently limited to 50 records)
- Lazy load AI Assistant sidebar component
- Add service worker for offline support

---

## Development Scripts

```json
{
  "dev": "next dev",         // Start dev server (http://localhost:3000)
  "build": "next build",     // Build production bundle
  "start": "next start",     // Start production server
  "lint": "eslint ."         // Run ESLint
}
```

---

## Deployment Considerations

### Vercel Deployment (Recommended)
- Next.js is optimized for Vercel
- Automatic deployments from Git
- Environment variables configured in Vercel dashboard
- Analytics automatically enabled

### Environment Variables
- Set `NEXT_PUBLIC_BACKEND_URL` to production backend URL
- Set `NEXT_PUBLIC_DEFAULT_TECHNICIAN` to default technician email

### Static Assets
- Ensure `public/Story 1.0.jpg` exists for analytics dashboard
- Ensure favicon files exist (`icon.svg`, `icon-light-32x32.png`, etc.)

---

## Architecture Patterns

### Component Patterns
- **Client Components**: All pages use `"use client"` directive (React hooks)
- **Server Components**: Root layout is a server component (metadata, fonts)
- **Composition**: Small, reusable UI components (`components/ui/`)
- **Feature Components**: Page-specific components (`app/components/`)

### Code Organization
- **Separation of Concerns**: API logic in `lib/api.ts`, UI in components
- **Type Safety**: TypeScript interfaces for all API responses
- **Consistent Naming**: PascalCase for components, camelCase for functions
- **File Colocation**: Page-specific components in `app/components/`

---

## Integration with Backend

### Backend Repository
- Located in `backend/` directory (Python Flask app)
- Key files:
  - `app.py`: Flask routes and API endpoints
  - `ai_assistant.py`: Google Gemini AI chat with automatic function calling
  - `image_qa.py`: Google Gemini Vision for repair photo verification
  - `hana_utils.py`: SAP HANA Cloud database connection

### Data Flow
1. **Frontend** → `api.ts` → `fetch()` → **Backend** (Flask)
2. **Backend** → SAP HANA Cloud (database queries)
3. **Backend** → Google Gemini AI (chat, image QA, weather)
4. **Backend** → SAP BPA (workflow trigger)
5. **Backend** → Returns JSON to frontend

---

## AI Features

### Google Gemini Integration
- **Model**: Gemini 2.5 Flash
- **Automatic Function Calling (AFC)**: AI can call 5 backend functions
- **Weather Integration**: Google Maps Weather API + Geocoding API
- **Image QA**: Google Gemini Vision for leak detection in repair photos
- **Safety Advisory**: Weather-based work safety recommendations

### AI Tools Available
1. `get_work_orders()`: Fetch work orders for technician
2. `get_system_statistics()`: Get dashboard KPIs
3. `get_segment_analysis(segment_id)`: Analyze specific segment
4. `get_high_priority_alerts(limit)`: Get urgent alerts
5. `get_weather(location)`: Get real-time weather and safety advisory

---

## Testing & Quality Assurance

### Manual Testing Points
- ✅ Login flow (email storage in session)
- ✅ Work order filtering and sorting
- ✅ Work order start workflow
- ✅ Image upload and AI QA verification
- ✅ AI assistant chat with function calling
- ✅ Telemetry simulator with leak detection
- ✅ Auto-refresh telemetry table

### Browser Compatibility
- **Tested**: Modern browsers (Chrome, Edge, Firefox, Safari)
- **Mobile**: Responsive design with mobile-friendly sidebar

---

## Known Limitations & Future Enhancements

### Current Limitations
1. **No Password Authentication**: Login is email-only (demo system)
2. **Session Storage**: Not persistent across browser restarts
3. **Static Analytics Image**: SAP Analytics Cloud is displayed as static image
4. **No Real-time Updates**: Uses polling (10-second intervals) instead of WebSockets
5. **Limited Error Handling**: Basic toast notifications, no retry logic

### Future Enhancements
- Implement proper authentication (OAuth, JWT)
- Add WebSocket support for real-time telemetry updates
- Embed live SAP Analytics Cloud iframe (replace static image)
- Add notification system for high-priority alerts
- Implement work order assignment and reassignment
- Add mobile app (React Native or PWA)
- Add export functionality (CSV, PDF reports)

---

## Summary

**Rapid Seal** is a modern, **Next.js 16 + React 19** web application for water leak detection and maintenance coordination. It features:

- 🎨 **Clean UI**: Tailwind CSS + Radix UI + 50+ components
- 🚀 **Fast**: App Router with automatic code splitting
- 🔐 **Simple Auth**: Session-based email authentication
- 🤖 **AI-Powered**: Google Gemini chat assistant with weather integration
- 📊 **Real-time Data**: Live telemetry from SAP HANA Cloud
- 📷 **Image QA**: AI-powered repair verification
- 📈 **Analytics**: SAP Analytics Cloud dashboard integration
- 🔧 **Technician Tools**: Work order management with BI metrics

The frontend is **production-ready**, **type-safe**, and **maintainable** with clear separation of concerns and comprehensive component library.
