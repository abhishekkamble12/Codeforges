"use client";

import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { ArrowRight, TrendingDown, AlertTriangle, Clock, Target } from "lucide-react";
import { api } from "@/lib/api";

type GapItem = {
  skill_name?: string;
  gap_type?: string;
  gap_severity?: number;
  required_proficiency?: string;
  current_proficiency?: string | null;
  role_weight?: number;
  onet_code?: string;
};

type LearningModule = {
  course?: {
    estimated_hours?: number;
  };
  estimated_hours?: number;
};

type DashboardData = {
  overall_readiness_score?: number;
  skills_gap_analysis?: GapItem[];
  learning_pathway?: LearningModule[];
  learning_path?: LearningModule[];
  candidate_name?: string;
  target_role?: string;
  company?: string;
  analysis_summary?: {
    competency_coverage_percent?: number;
    skills_gap?: number;
    estimated_total_hours?: number;
  };
};

// ---------- Helpers ----------
const PROFICIENCY_SCORES: Record<string, number> = {
  beginner: 25,
  intermediate: 50,
  advanced: 75,
  expert: 100,
};

function profToNum(level?: string | null): number {
  if (!level) return 0;
  return PROFICIENCY_SCORES[level.toLowerCase()] ?? 0;
}

function severityToLabel(severity?: number): string {
  if (severity === undefined) return "low";
  if (severity >= 0.7) return "high";
  if (severity >= 0.4) return "medium";
  return "low";
}

// ---------- Skeleton ----------
function SkeletonCard() {
  return <div className="glass-card p-6 animate-pulse h-32 bg-white/5" />;
}

// ---------- Circular Progress Ring ----------
function ReadinessRing({ score }: { score: number }) {
  const r = 54;
  const circ = 2 * Math.PI * r;
  return (
    <div className="relative flex items-center justify-center w-36 h-36">
      <svg width="144" height="144" viewBox="0 0 144 144" className="-rotate-90">
        <circle cx="72" cy="72" r={r} fill="none" stroke="#ffffff08" strokeWidth="8" />
        <motion.circle
          cx="72" cy="72" r={r} fill="none" stroke="#22C55E" strokeWidth="8"
          strokeLinecap="round"
          strokeDasharray={circ}
          initial={{ strokeDashoffset: circ }}
          animate={{ strokeDashoffset: circ - (circ * score) / 100 }}
          transition={{ duration: 1.5, ease: "easeOut" }}
        />
      </svg>
      <div className="absolute flex flex-col items-center">
        <span className="font-mono text-[10px] text-text-muted">READY</span>
        <span className="font-display text-3xl font-bold text-white">{score}</span>
      </div>
    </div>
  );
}

export default function DashboardPage() {
  const router = useRouter();
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const raw = sessionStorage.getItem("pathway_result");
    if (raw) {
      try {
        setData(JSON.parse(raw) as DashboardData);
      } catch { /* empty */ }
      finally { setLoading(false); }
      return;
    }

    // Fallback: fetch from API if sessionStorage is empty (e.g. page refresh)
    const sessionId = sessionStorage.getItem("session_id");
    if (!sessionId) {
      router.push("/upload");
      return;
    }

    (async () => {
      try {
        const res = await api.getPathwayStatus(sessionId);
        if (res.status === "complete" && res.result) {
          const resultData = (res.result || res) as DashboardData;
          sessionStorage.setItem("pathway_result", JSON.stringify(resultData));
          setData(resultData);
        } else if (res.status === "processing") {
          // Still processing — redirect back to processing page
          router.push("/processing");
          return;
        } else if (res.status === "failed") {
          router.push("/upload");
          return;
        }
      } catch {
        router.push("/upload");
        return;
      } finally {
        setLoading(false);
      }
    })();
  }, [router]);

  const gaps = data?.skills_gap_analysis || [];
  const criticalCount = gaps.filter((g) => severityToLabel(g.gap_severity) === "high").length;
  const score = data?.overall_readiness_score ?? data?.analysis_summary?.competency_coverage_percent ?? 0;
  const pathData = data?.learning_pathway || (data as any)?.learning_path || [];
  const totalHours = data?.analysis_summary?.estimated_total_hours ?? pathData.reduce((a: number, c: LearningModule) => a + (c.course?.estimated_hours || c.estimated_hours || 0), 0);

  return (
    <div className="w-full max-w-6xl mx-auto py-12 space-y-10">

      {/* Header */}
      <motion.div initial={{ opacity: 0, y: -20 }} animate={{ opacity: 1, y: 0 }} className="space-y-1">
        <span className="font-mono text-xs text-accent tracking-widest uppercase">Analysis Complete</span>
        <h1 className="font-display text-4xl font-bold text-white">
          {data?.candidate_name ?? "—"} → <span className="text-gradient">{data?.target_role ?? "—"}</span>
        </h1>
        {data?.company && <p className="font-sans text-text-muted">{data.company}</p>}
      </motion.div>

      {/* Metric Cards */}
      {loading ? (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {[...Array(4)].map((_, i) => <SkeletonCard key={i} />)}
        </div>
      ) : (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="grid grid-cols-2 md:grid-cols-4 gap-4"
        >
          <div className="glass-card p-6 flex flex-col items-center space-y-2 md:col-span-1">
            <Target className="w-5 h-5 text-accent" />
            <span className="font-mono text-[10px] text-text-muted tracking-wider">READINESS SCORE</span>
            <ReadinessRing score={score} />
          </div>
          {[
            { icon: TrendingDown, label: "SKILL GAPS",     value: gaps.length,    color: "text-white" },
            { icon: AlertTriangle, label: "CRITICAL GAPS", value: criticalCount,  color: "text-amber-400" },
            { icon: Clock,        label: "EST. HOURS",    value: `${totalHours}h`, color: "text-primary" },
          ].map((m) => (
            <div key={m.label} className="glass-card p-6 flex flex-col justify-between">
              <m.icon className="w-5 h-5 text-text-muted" />
              <div>
                <span className={`font-display text-4xl font-bold ${m.color}`}>{m.value}</span>
                <p className="font-mono text-[10px] text-text-muted mt-1 tracking-wider">{m.label}</p>
              </div>
            </div>
          ))}
        </motion.div>
      )}

      {/* Skills Gap Table */}
      {!loading && gaps.length > 0 && (
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }} className="glass-card p-6 space-y-4">
          <h2 className="font-mono text-xs text-text-muted tracking-wider uppercase">Skills Gap Map</h2>
          <div className="space-y-4">
            {gaps.map((g, i: number) => {
              const crit = severityToLabel(g.gap_severity);
              const curLevel = profToNum(g.current_proficiency);
              const reqLevel = profToNum(g.required_proficiency);
              return (
              <div key={i} className="space-y-1">
                <div className="flex justify-between items-center">
                  <span className="font-sans text-sm text-white">{g.skill_name}</span>
                  <span className={`font-mono text-xs px-2 py-0.5 rounded ${
                    crit === "high" ? "bg-red-500/20 text-red-400" :
                    crit === "medium" ? "bg-amber-500/20 text-amber-400" :
                    "bg-emerald-500/20 text-emerald-400"
                  }`}>
                    {crit.toUpperCase()}
                  </span>
                </div>
                <div className="h-1.5 rounded bg-white/5 overflow-hidden">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: `${reqLevel > 0 ? (curLevel / reqLevel) * 100 : 0}%` }}
                    transition={{ duration: 1, delay: i * 0.1 }}
                    className="h-full rounded bg-gradient-to-r from-red-500 to-amber-500"
                  />
                </div>
                <div className="flex justify-between font-mono text-[10px] text-text-muted">
                  <span>Current: {g.current_proficiency ?? "None"}</span>
                  <span>Required: {g.required_proficiency ?? "—"}</span>
                </div>
              </div>
              );
            })}
          </div>
        </motion.div>
      )}

      {/* CTA */}
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.3 }} className="flex justify-end">
        <Link href="/pathway">
          <button className="glass-button px-8 py-4 rounded-full flex items-center space-x-2 text-sm font-medium">
            <span>View Learning Pathway</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        </Link>
      </motion.div>
    </div>
  );
}
