import React, { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import {
  Activity,
  Bell,
  Bot,
  Calendar,
  ClipboardList,
  FileText,
  LogOut,
  Menu,
  MessageSquare,
  Search,
  ShieldCheck,
  Star,
  Stethoscope,
  UserCircle,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { apiRequest } from "../api/client";

interface NavItem {
  to: string;
  label: string;
  icon: React.ReactNode;
}

const NAV_BY_ROLE: Record<string, NavItem[]> = {
  admin: [
    { to: "/admin", label: "Dashboard", icon: <Activity className="w-4 h-4" /> },
    { to: "/admin/doctors", label: "Doctors", icon: <Stethoscope className="w-4 h-4" /> },
    { to: "/admin/records", label: "Records & Finance", icon: <ClipboardList className="w-4 h-4" /> },
    { to: "/admin/audit-logs", label: "Audit Logs", icon: <ShieldCheck className="w-4 h-4" /> },
  ],
  doctor: [
    { to: "/doctor", label: "Dashboard", icon: <Activity className="w-4 h-4" /> },
    { to: "/doctor/appointments", label: "Appointments", icon: <Calendar className="w-4 h-4" /> },
    { to: "/doctor/availability", label: "Availability & Fee", icon: <ClipboardList className="w-4 h-4" /> },
    { to: "/doctor/patients", label: "Patients & Rx", icon: <Users className="w-4 h-4" /> },
    { to: "/doctor/chat", label: "Patient Chat", icon: <MessageSquare className="w-4 h-4" /> },
    { to: "/doctor/reviews", label: "My Reviews", icon: <Star className="w-4 h-4" /> },
  ],
  patient: [
    { to: "/patient", label: "Dashboard", icon: <Activity className="w-4 h-4" /> },
    { to: "/patient/xray", label: "Chest X-Ray AI", icon: <FileText className="w-4 h-4" /> },
    { to: "/patient/chatbot", label: "AI Health Chat", icon: <Bot className="w-4 h-4" /> },
    { to: "/patient/doctors", label: "Find Doctors", icon: <Search className="w-4 h-4" /> },
    { to: "/patient/appointments", label: "Appointments & Pay", icon: <Calendar className="w-4 h-4" /> },
    { to: "/patient/prescriptions", label: "Prescriptions", icon: <ClipboardList className="w-4 h-4" /> },
    { to: "/patient/chat", label: "Doctor Chat", icon: <MessageSquare className="w-4 h-4" /> },
    { to: "/patient/profile", label: "Profile", icon: <UserCircle className="w-4 h-4" /> },
  ],
};

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifications, setNotifications] = useState<any[]>([]);

  const loadNotifications = () => {
    apiRequest<{ items: any[] }>("/api/notifications")
      .then((res) => {
        setNotifications(res.items);
        setUnreadCount(res.items.filter((n) => !n.is_read).length);
      })
      .catch(() => {});
  };

  useEffect(() => {
    if (user) loadNotifications();
  }, [user, location.pathname]);

  const handleMarkRead = async (id: number) => {
    await apiRequest(`/api/notifications/${id}/read`, { method: "POST" });
    loadNotifications();
  };

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  const navItems = user ? NAV_BY_ROLE[user.role] || [] : [];

  return (
    <div className="h-screen overflow-hidden flex bg-[#F5F8FC]">
      {/* Mobile backdrop */}
      {mobileOpen && (
        <div
          className="fixed inset-0 z-30 bg-[#102A43]/40 lg:hidden"
          onClick={() => setMobileOpen(false)}
        />
      )}

      {/* Full-height Deep Navy Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 h-full bg-[#102A43] text-white flex flex-col shrink-0 transform transition-transform lg:translate-x-0 lg:static ${
          mobileOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex items-center justify-between px-5 py-4 border-b border-white/10">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-[#0D9488] flex items-center justify-center font-bold text-white shadow-sm">
              <Stethoscope className="w-5 h-5" />
            </div>
            <div>
              <p className="font-bold text-sm leading-tight tracking-tight text-white">PulmoCare AI</p>
              <p className="text-[11px] text-teal-300 uppercase tracking-wider font-medium">
                {user?.role} Portal
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setMobileOpen(false)}
            className="lg:hidden text-slate-300 hover:text-white"
            aria-label="Close navigation"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto p-3 space-y-1">
          {navItems.map((item) => {
            const active = location.pathname === item.to;
            return (
              <Link
                key={item.to}
                to={item.to}
                onClick={() => setMobileOpen(false)}
                className={`flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  active
                    ? "bg-[#0D9488] text-white shadow-sm"
                    : "text-slate-300 hover:bg-white/10 hover:text-white"
                }`}
              >
                {item.icon}
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        <div className="p-4 border-t border-white/10 text-xs text-slate-300">
          <p className="font-medium text-white truncate">{user?.full_name}</p>
          <p className="text-[11px] text-slate-400 truncate">{user?.email}</p>
        </div>
      </aside>

      {/* Scrollable Main Content Column */}
      <div className="flex-1 flex flex-col min-w-0 h-full overflow-hidden">
        <header className="bg-white border-b border-slate-200/80 px-4 lg:px-8 py-3 flex items-center justify-between shrink-0 z-20">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-2 rounded-lg text-[#243B53] hover:bg-slate-100"
              aria-label="Open navigation"
            >
              <Menu className="w-5 h-5" />
            </button>
            <span className="text-sm text-[#627D98] hidden sm:inline">
              Signed in as <strong className="text-[#243B53] font-semibold">{user?.full_name}</strong>
            </span>
          </div>

          <div className="flex items-center gap-3 relative">
            <button
              type="button"
              onClick={() => setNotifOpen(!notifOpen)}
              className="relative p-2 rounded-lg text-[#243B53] hover:bg-slate-100 transition-colors"
              aria-label="Notifications"
            >
              <Bell className="w-5 h-5" />
              {unreadCount > 0 && (
                <span className="absolute top-1 right-1 w-4 h-4 rounded-full bg-[#F97360] text-white text-[10px] font-bold flex items-center justify-center">
                  {unreadCount}
                </span>
              )}
            </button>

            {notifOpen && (
              <div className="absolute right-0 top-12 w-80 bg-white border border-slate-200 rounded-xl shadow-lg p-3 z-50 max-h-80 overflow-y-auto">
                <p className="text-xs font-semibold text-[#627D98] uppercase mb-2">Notifications</p>
                {notifications.length === 0 ? (
                  <p className="text-sm text-[#627D98] py-2">No notifications.</p>
                ) : (
                  <div className="space-y-2">
                    {notifications.map((n) => (
                      <div
                        key={n.id}
                        className={`p-2.5 rounded-lg border text-xs ${
                          n.is_read
                            ? "bg-slate-50 border-slate-200"
                            : "bg-teal-50/70 border-teal-200"
                        }`}
                      >
                        <p className="font-semibold text-[#243B53]">{n.title}</p>
                        <p className="text-[#627D98] mt-0.5">{n.message}</p>
                        {!n.is_read && (
                          <button
                            type="button"
                            onClick={() => handleMarkRead(n.id)}
                            className="text-[#0D9488] font-semibold mt-1 hover:underline"
                          >
                            Mark as read
                          </button>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-medium text-[#243B53] border border-slate-300 bg-white hover:bg-slate-50 transition-colors"
            >
              <LogOut className="w-4 h-4" />
              Sign Out
            </button>
          </div>
        </header>

        <main className="flex-1 overflow-y-auto p-4 lg:p-8">
          <div className="max-w-7xl w-full mx-auto">{children}</div>
        </main>
      </div>
    </div>
  );
};
