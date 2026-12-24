import React, { useEffect, useState } from "react";
import { apiRequest } from "../../api/client";
import { Pagination } from "../../components/Pagination";

export const AdminAuditLogs: React.FC = () => {
  const [items, setItems] = useState<any[]>([]);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);

  useEffect(() => {
    apiRequest<{ items: any[]; total: number }>(`/api/admin/audit-logs?page=${page}&page_size=20`)
      .then((res) => {
        setItems(res.items);
        setTotal(res.total);
      })
      .catch(() => {});
  }, [page]);

  return (
    <div className="space-y-5">
      <h1 className="text-2xl font-bold text-slate-900">Administrative Audit Logs</h1>
      <div className="bg-white rounded-xl border border-slate-200 overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 border-b border-slate-200 text-slate-600">
            <tr>
              <th className="px-4 py-3">Timestamp</th>
              <th className="px-4 py-3">Actor</th>
              <th className="px-4 py-3">Action</th>
              <th className="px-4 py-3">Target</th>
              <th className="px-4 py-3">IP</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {items.map((l) => (
              <tr key={l.id}>
                <td className="px-4 py-3 text-xs text-slate-500">{new Date(l.created_at).toLocaleString()}</td>
                <td className="px-4 py-3 text-xs">User #{l.actor_user_id ?? "System"}</td>
                <td className="px-4 py-3 font-medium text-slate-800">{l.action}</td>
                <td className="px-4 py-3 text-xs text-slate-600">{l.target_table} #{l.target_id}</td>
                <td className="px-4 py-3 text-xs font-mono text-slate-500">{l.ip_address || "-"}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="px-4 pb-4">
          <Pagination page={page} pageSize={20} total={total} onPageChange={setPage} />
        </div>
      </div>
    </div>
  );
};
