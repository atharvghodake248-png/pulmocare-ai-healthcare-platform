import React from "react";
import { Link } from "react-router-dom";

export const UnauthorizedPage: React.FC = () => (
  <div className="min-h-screen flex flex-col items-center justify-center bg-slate-50 p-6 text-center">
    <h1 className="text-2xl font-bold text-slate-900 mb-2">Access Denied</h1>
    <p className="text-slate-600 mb-6">You do not have permission to view this page.</p>
    <Link to="/login" className="px-4 py-2 rounded-lg bg-teal-600 text-white text-sm font-medium">
      Return to Sign In
    </Link>
  </div>
);
