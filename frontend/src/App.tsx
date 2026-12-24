import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { Layout } from "./components/Layout";
import { LoginPage } from "./pages/LoginPage";
import { UnauthorizedPage } from "./pages/UnauthorizedPage";
import { AdminDashboard } from "./pages/admin/AdminDashboard";
import { AdminDoctors } from "./pages/admin/AdminDoctors";
import { AdminRecords } from "./pages/admin/AdminRecords";
import { AdminAuditLogs } from "./pages/admin/AdminAuditLogs";
import { DoctorDashboard } from "./pages/doctor/DoctorDashboard";
import { DoctorAppointments } from "./pages/doctor/DoctorAppointments";
import { DoctorAvailability } from "./pages/doctor/DoctorAvailability";
import { DoctorPatients } from "./pages/doctor/DoctorPatients";
import { DoctorChat } from "./pages/doctor/DoctorChat";
import { DoctorReviews } from "./pages/doctor/DoctorReviews";
import { PatientDashboard } from "./pages/patient/PatientDashboard";
import { PatientXray } from "./pages/patient/PatientXray";
import { PatientChatbot } from "./pages/patient/PatientChatbot";
import { PatientDoctors } from "./pages/patient/PatientDoctors";
import { PatientAppointments } from "./pages/patient/PatientAppointments";
import { PatientPrescriptions } from "./pages/patient/PatientPrescriptions";
import { PatientChat } from "./pages/patient/PatientChat";
import { PatientProfile } from "./pages/patient/PatientProfile";

const HomeRedirect: React.FC = () => {
  const { user, loading } = useAuth();
  if (loading) return null;
  if (!user) return <Navigate to="/login" replace />;
  if (user.role === "admin") return <Navigate to="/admin" replace />;
  if (user.role === "doctor") return <Navigate to="/doctor" replace />;
  return <Navigate to="/patient" replace />;
};

export const App: React.FC = () => (
  <AuthProvider>
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<HomeRedirect />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/unauthorized" element={<UnauthorizedPage />} />

        {/* Admin Routes */}
        <Route path="/admin" element={<ProtectedRoute allowedRoles={["admin"]}><Layout><AdminDashboard /></Layout></ProtectedRoute>} />
        <Route path="/admin/doctors" element={<ProtectedRoute allowedRoles={["admin"]}><Layout><AdminDoctors /></Layout></ProtectedRoute>} />
        <Route path="/admin/records" element={<ProtectedRoute allowedRoles={["admin"]}><Layout><AdminRecords /></Layout></ProtectedRoute>} />
        <Route path="/admin/audit-logs" element={<ProtectedRoute allowedRoles={["admin"]}><Layout><AdminAuditLogs /></Layout></ProtectedRoute>} />

        {/* Doctor Routes */}
        <Route path="/doctor" element={<ProtectedRoute allowedRoles={["doctor"]}><Layout><DoctorDashboard /></Layout></ProtectedRoute>} />
        <Route path="/doctor/appointments" element={<ProtectedRoute allowedRoles={["doctor"]}><Layout><DoctorAppointments /></Layout></ProtectedRoute>} />
        <Route path="/doctor/availability" element={<ProtectedRoute allowedRoles={["doctor"]}><Layout><DoctorAvailability /></Layout></ProtectedRoute>} />
        <Route path="/doctor/patients" element={<ProtectedRoute allowedRoles={["doctor"]}><Layout><DoctorPatients /></Layout></ProtectedRoute>} />
        <Route path="/doctor/chat" element={<ProtectedRoute allowedRoles={["doctor"]}><Layout><DoctorChat /></Layout></ProtectedRoute>} />
        <Route path="/doctor/reviews" element={<ProtectedRoute allowedRoles={["doctor"]}><Layout><DoctorReviews /></Layout></ProtectedRoute>} />

        {/* Patient Routes */}
        <Route path="/patient" element={<ProtectedRoute allowedRoles={["patient"]}><Layout><PatientDashboard /></Layout></ProtectedRoute>} />
        <Route path="/patient/xray" element={<ProtectedRoute allowedRoles={["patient"]}><Layout><PatientXray /></Layout></ProtectedRoute>} />
        <Route path="/patient/chatbot" element={<ProtectedRoute allowedRoles={["patient"]}><Layout><PatientChatbot /></Layout></ProtectedRoute>} />
        <Route path="/patient/doctors" element={<ProtectedRoute allowedRoles={["patient"]}><Layout><PatientDoctors /></Layout></ProtectedRoute>} />
        <Route path="/patient/appointments" element={<ProtectedRoute allowedRoles={["patient"]}><Layout><PatientAppointments /></Layout></ProtectedRoute>} />
        <Route path="/patient/prescriptions" element={<ProtectedRoute allowedRoles={["patient"]}><Layout><PatientPrescriptions /></Layout></ProtectedRoute>} />
        <Route path="/patient/chat" element={<ProtectedRoute allowedRoles={["patient"]}><Layout><PatientChat /></Layout></ProtectedRoute>} />
        <Route path="/patient/profile" element={<ProtectedRoute allowedRoles={["patient"]}><Layout><PatientProfile /></Layout></ProtectedRoute>} />

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  </AuthProvider>
);

export default App;
