import React, { useEffect, useState } from "react";
import { Star } from "lucide-react";
import { apiRequest } from "../../api/client";

export const DoctorReviews: React.FC = () => {
  const [data, setData] = useState<any>({ average_rating: 0, total_reviews: 0, items: [] });

  useEffect(() => {
    apiRequest("/api/doctor/reviews").then(setData).catch(() => {});
  }, []);

  return (
    <div className="space-y-5">
      <h1 className="text-2xl font-bold text-slate-900">Patient Ratings & Feedback</h1>
      <div className="bg-white p-5 rounded-xl border border-slate-200 flex items-center gap-4">
        <Star className="w-8 h-8 text-amber-500 fill-amber-500" />
        <div>
          <p className="text-2xl font-bold">{Number(data.average_rating).toFixed(1)} / 5.0</p>
          <p className="text-xs text-slate-500">Based on {data.total_reviews} verified completed appointments</p>
        </div>
      </div>
      <div className="space-y-3">
        {data.items.map((r: any) => (
          <div key={r.id} className="bg-white p-4 rounded-xl border border-slate-200">
            <p className="font-semibold text-sm">Rating: {r.rating}/5</p>
            <p className="text-sm text-slate-700 mt-1">{r.review_text || "No written review."}</p>
            <p className="text-xs text-slate-400 mt-1">{new Date(r.created_at).toLocaleString()}</p>
          </div>
        ))}
      </div>
    </div>
  );
};
