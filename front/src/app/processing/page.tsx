"use client";

import { useEffect, useState, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";

const STEPS = [
  { id: "parse",   label: "DOCUMENT_PARSING",   logs: [">> READING RESUME...", ">> EXTRACTING TEXT CONTENT...", ">> NORMALIZING TOKENS..."] },
  { id: "analyze", label: "GAP_ANALYSIS",        logs: [">> VECTORIZING SKILLS...", ">> QUERYING SUPABASE PGVECTOR...", ">> GROUNDING TO O*NET TAXONOMY..."] },
  { id: "pathway", label: "PATHWAY_GENERATION",  logs: [">> RANKING SKILL_GAPS BY CRITICALITY...", ">> GENERATING COURSE NODES...", ">> BUILDING DEPENDENCY GRAPH..."] },
];

export default function ProcessingPage() {
  const router = useRouter();
  const [stepIndex, setStepIndex] = useState(0);
  const [progress, setProgress] = useState(0);
  const [logs, setLogs] = useState<string[]>([">> ENGINE INITIALIZED.", ">> SESSION AUTHENTICATED."]);
  const pollRef = useRef<NodeJS.Timeout | null>(null);
  const logRef = useRef<HTMLDivElement>(null);

  // Simulate step progression for visual effect
  useEffect(() => {
    const interval = setInterval(() => {
      setProgress(p => {
        if (p >= 100) { clearInterval(interval); return 100; }
        return p + 0.5;
      });
    }, 120);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    if (progress > 33 && stepIndex < 1) setStepIndex(1);
    if (progress > 66 && stepIndex < 2) setStepIndex(2);
  }, [progress, stepIndex]);

  // Trickle logs
  useEffect(() => {
    const step = STEPS[stepIndex];
    if (!step) return;
    let i = 0;
    const timer = setInterval(() => {
      if (i < step.logs.length) {
        setLogs(prev => [...prev, step.logs[i]]);
        i++;
        logRef.current?.scrollTo({ top: logRef.current.scrollHeight, behavior: "smooth" });
      } else {
        clearInterval(timer);
      }
    }, 900);
    return () => clearInterval(timer);
  }, [stepIndex]);

  // Poll the backend
  useEffect(() => {
    const sessionId = sessionStorage.getItem("session_id");
    if (!sessionId) { router.push("/upload"); return; }

    pollRef.current = setInterval(async () => {
      try {
        const res = await api.getPathwayStatus(sessionId);
        if (res.status === "complete") {
          clearInterval(pollRef.current!);
          const resultData = res.result || res;
          sessionStorage.setItem("pathway_result", JSON.stringify(resultData));
          
          // Auto-save to history
          try {
            const existingStr = localStorage.getItem("history");
            const existing = existingStr ? JSON.parse(existingStr) : [];
            const entry = {
              id: sessionId,
              date: new Date().toISOString(),
              candidate_name: resultData.candidate_name,
              target_role: resultData.target_role,
              result: resultData,
            };
            if (!existing.find((e: any) => e.id === entry.id)) {
              localStorage.setItem("history", JSON.stringify([entry, ...existing]));
            }
          } catch {}

          // Small delay so the user sees 100%
          setTimeout(() => router.push("/dashboard"), 800);
        } else if (res.status === "failed") {
          clearInterval(pollRef.current!);
          setLogs(prev => [...prev, `>> ERROR: ${res.message || "Unknown error."}`]);
        }
      } catch { /* swallow polling errors */ }
    }, 3000);

    return () => { if (pollRef.current) clearInterval(pollRef.current); };
  }, [router]);

  const circumference = 2 * Math.PI * 70;

  return (
    <div className="w-full flex flex-col items-center justify-center min-h-[80vh] space-y-12">

      {/* Orbital Ring */}
      <motion.div
        initial={{ opacity: 0, scale: 0.8 }}
        animate={{ opacity: 1, scale: 1 }}
        className="relative flex items-center justify-center"
      >
        {/* Outer ambient glow */}
        <div className="absolute w-56 h-56 rounded-full bg-accent/10 blur-3xl" />

        <svg width="180" height="180" viewBox="0 0 180 180" className="-rotate-90">
          <circle cx="90" cy="90" r="70" fill="none" stroke="#ffffff08" strokeWidth="6"/>
          <motion.circle
            cx="90" cy="90" r="70"
            fill="none"
            stroke="#22C55E"
            strokeWidth="6"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={circumference - (circumference * progress) / 100}
            filter="url(#glow)"
            transition={{ duration: 0.1 }}
          />
          <defs>
            <filter id="glow">
              <feGaussianBlur stdDeviation="3" result="blur" />
              <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
            </filter>
          </defs>
        </svg>

        <div className="absolute flex flex-col items-center">
          <span className="font-mono text-xs text-accent tracking-widest">ANALYZING</span>
          <span className="font-display text-4xl font-bold text-white">{Math.round(progress)}%</span>
        </div>
      </motion.div>

      {/* Step Indicators */}
      <div className="flex items-center space-x-4">
        {STEPS.map((step, i) => (
          <div key={step.id} className="flex items-center space-x-2">
            <div className={`w-2 h-2 rounded-full transition-colors duration-500 ${i <= stepIndex ? "bg-accent shadow-[0_0_8px_rgba(34,197,94,0.8)]" : "bg-white/10"}`} />
            <span className={`font-mono text-[11px] transition-colors duration-500 ${i <= stepIndex ? "text-accent" : "text-text-muted"}`}>{step.label}</span>
            {i < STEPS.length - 1 && <div className="w-8 h-px bg-white/10 ml-2" />}
          </div>
        ))}
      </div>

      {/* Live Log */}
      <div className="glass-card w-full max-w-2xl p-6">
        <div className="flex items-center justify-between mb-4">
          <span className="font-mono text-xs text-text-muted tracking-widest">DATA_STREAM</span>
          <span className="w-2 h-2 rounded-full bg-accent animate-pulse" />
        </div>
        <div ref={logRef} className="h-40 overflow-y-auto space-y-1 font-mono text-xs text-text-muted scrollbar-thin">
          <AnimatePresence>
            {logs.map((log, i) => (
              <motion.p
                key={i}
                initial={{ opacity: 0, x: -5 }}
                animate={{ opacity: 1, x: 0 }}
                className={typeof log === 'string' && log.startsWith(">> ERROR") ? "text-red-400" : ""}
              >
                <span className="text-accent mr-2">›</span>{log}
              </motion.p>
            ))}
          </AnimatePresence>
        </div>
      </div>
    </div>
  );
}
