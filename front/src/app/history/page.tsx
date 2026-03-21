"use client";

import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { ArrowRight, Plus, Trash2 } from "lucide-react";

type HistoryEntry = {
  id: string;
  date: string;
  candidate_name: string;
  target_role: string;
  result:
    | {
        overall_readiness_score?: number;
        skills_gap_analysis?: Array<{ criticality?: string }>;
      }
    | null;
};

export default function HistoryPage() {
  const router = useRouter();
  const [entries, setEntries] = useState<HistoryEntry[]>([]);

  useEffect(() => {
    const raw = localStorage.getItem("history");
    if (raw) {
      try { setEntries(JSON.parse(raw)); } catch { setEntries([]); }
    }
  }, []);

  const openEntry = (entry: HistoryEntry) => {
    sessionStorage.setItem("pathway_result", JSON.stringify(entry.result));
    sessionStorage.setItem("session_id", entry.id);
    sessionStorage.setItem("candidate_name", entry.candidate_name);
    sessionStorage.setItem("target_role", entry.target_role);
    router.push("/dashboard");
  };

  const deleteEntry = (id: string) => {
    const updated = entries.filter(e => e.id !== id);
    setEntries(updated);
    localStorage.setItem("history", JSON.stringify(updated));
  };

  return (
    <div className="w-full max-w-5xl mx-auto py-12 space-y-10">

      {/* Header */}
      <motion.div initial={{ opacity: 0, y: -20 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between">
        <div className="space-y-1">
          <span className="font-mono text-xs text-accent tracking-widest uppercase">Session Archive</span>
          <h1 className="font-display text-4xl font-bold text-white">Analysis History</h1>
        </div>
        <Link href="/upload">
          <button className="glass-button px-6 py-3 rounded-full flex items-center space-x-2 text-sm font-medium">
            <Plus className="w-4 h-4" />
            <span>New Analysis</span>
          </button>
        </Link>
      </motion.div>

      {/* Empty State */}
      {entries.length === 0 ? (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="flex flex-col items-center justify-center py-32 space-y-6"
        >
          <div className="w-24 h-24 rounded-full bg-accent/5 flex items-center justify-center">
            <span className="font-mono text-4xl text-accent/20">∅</span>
          </div>
          <div className="text-center space-y-2">
            <p className="font-mono text-sm text-text-muted">NO_SESSIONS_FOUND</p>
            <p className="font-sans text-xs text-text-muted/60">Your completed analyses will appear here.</p>
          </div>
          <Link href="/upload">
            <button className="glass-button px-6 py-3 rounded-full text-sm font-medium flex items-center space-x-2">
              <span>Start New Analysis</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </Link>
        </motion.div>
      ) : (
        <div className="space-y-3">
          {entries.map((entry, i) => {
            const score = entry.result?.overall_readiness_score ?? 0;
            const gaps = entry.result?.skills_gap_analysis?.length ?? 0;
            return (
              <motion.div
                key={entry.id}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.05 }}
                className="glass-card p-5 flex items-center justify-between hover:border-accent/15 transition-all duration-300 group"
              >
                <div className="flex items-center space-x-6">
                  {/* Score Ring */}
                  <div className="relative w-14 h-14 flex-shrink-0">
                    <svg width="56" height="56" viewBox="0 0 56 56" className="-rotate-90">
                      <circle cx="28" cy="28" r="22" fill="none" stroke="#ffffff08" strokeWidth="4"/>
                      <circle cx="28" cy="28" r="22" fill="none" stroke="#22C55E" strokeWidth="4"
                        strokeDasharray={`${2 * Math.PI * 22}`}
                        strokeDashoffset={`${2 * Math.PI * 22 * (1 - score / 100)}`}
                      />
                    </svg>
                    <div className="absolute inset-0 flex items-center justify-center">
                      <span className="font-mono text-xs text-white font-bold">{score}</span>
                    </div>
                  </div>

                  <div>
                    <h3 className="font-display font-medium text-white">{entry.candidate_name}</h3>
                    <p className="font-sans text-sm text-text-muted">{entry.target_role}</p>
                    <div className="flex items-center space-x-3 mt-1 font-mono text-[10px] text-text-muted">
                      <span>{new Date(entry.date).toLocaleDateString()}</span>
                      <span>·</span>
                      <span>{gaps} gaps identified</span>
                    </div>
                  </div>
                </div>

                <div className="flex items-center space-x-3 opacity-0 group-hover:opacity-100 transition-opacity">
                  <button
                    onClick={() => openEntry(entry)}
                    className="flex items-center space-x-1 font-mono text-xs text-accent hover:text-white transition-colors px-3 py-1.5 rounded-lg bg-accent/10 hover:bg-accent/20"
                  >
                    <span>VIEW PATHWAY</span>
                    <ArrowRight className="w-3 h-3" />
                  </button>
                  <button
                    onClick={() => deleteEntry(entry.id)}
                    className="p-1.5 text-text-muted hover:text-red-400 transition-colors"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </motion.div>
            );
          })}
        </div>
      )}
    </div>
  );
}
