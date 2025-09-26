import { Toaster } from 'react-hot-toast';
import { BrowserRouter as Router, Routes, Route, useLocation } from 'react-router-dom';
import { ErrorBoundary } from './components/ErrorBoundary';
import ProtectedRoute from './components/ProtectedRoute';
import Sidebar from './components/Sidebar';
import LandingPage from './pages/LandingPage';
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import Dashboard from './pages/Dashboard';
import ClientsPage from './pages/ClientsPage';
import ClientMeetingsPage from './pages/ClientMeetingsPage';
import MeetingDetailsPage from './pages/MeetingDetailsPage';
import ProspectResearch from './pages/ProspectResearch';
import MeetingIntelligencePage from './pages/MeetingIntelligencePage';

function AppContent() {
  const location = useLocation();
  const isPublicRoute = ['/', '/login', '/register'].includes(location.pathname);

  return (
    <div className="min-h-screen bg-background font-sans antialiased">
      {!isPublicRoute && <Sidebar />}
      <div className={isPublicRoute ? '' : 'ml-64'}>
        <Routes>
          {/* Public routes */}
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />

          {/* Protected routes */}
          <Route path="/dashboard" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
          <Route path="/clients" element={<ProtectedRoute><ClientsPage /></ProtectedRoute>} />
          <Route path="/clients/:clientId/meetings" element={<ProtectedRoute><ClientMeetingsPage /></ProtectedRoute>} />
          <Route path="/meetings/:meetingId" element={<ProtectedRoute><MeetingDetailsPage /></ProtectedRoute>} />
          <Route path="/prospect-research" element={<ProtectedRoute><ProspectResearch /></ProtectedRoute>} />
          <Route path="/meeting-intelligence" element={<ProtectedRoute><MeetingIntelligencePage /></ProtectedRoute>} />
        </Routes>
      </div>
    </div>
  );
}

function App() {
  return (
    <ErrorBoundary>
      <Router>
        <AppContent />
      </Router>
      <Toaster
        position="top-right"
        toastOptions={{
          duration: 4000,
          style: {
            background: '#fff',
            color: '#333',
            border: '1px solid #e5e7eb',
          },
          success: {
            style: {
              border: '1px solid #10b981',
            },
          },
          error: {
            style: {
              border: '1px solid #ef4444',
            },
          },
        }}
      />
    </ErrorBoundary>
  );
}

export default App;