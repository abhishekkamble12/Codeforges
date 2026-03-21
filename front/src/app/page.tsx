"use client";

import { motion } from "framer-motion";
import { ArrowRight, Cpu, Activity, ShieldCheck } from "lucide-react";
import Link from "next/link";
import { useState, useEffect } from "react";

export default function LandingPage() {
  const [metrics, setMetrics] = useState({ cpu: "0.04s", accuracy: "99.8%" });

  // Simulate live data
  useEffect(() => {
    const interval = setInterval(() => {
      setMetrics({
        cpu: `0.0${Math.floor(Math.random() * 5 + 2)}s`,
        accuracy: `${(99 + Math.random()).toFixed(2)}%`,
      });
    }, 2000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="w-full flex flex-col items-center justify-center min-h-[85vh] relative">
      {/* Intentional Asymmetry Layout */}
      <div className="w-full grid lg:grid-cols-2 gap-16 lg:gap-8 items-center pt-10">
        
        {/* Left Column: Typography & CTA */}
        <motion.div 
          initial={{ opacity: 0, x: -40 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.8, ease: "easeOut" }}
          className="flex flex-col items-start space-y-8 max-w-2xl"
        >
          <div className="inline-flex items-center space-x-2 glass-panel px-4 py-2 rounded-full border-accent/20">
            <div className="w-2 h-2 rounded-full bg-accent animate-pulse" />
            <span className="font-mono text-xs text-accent tracking-wider uppercase">Engine Online</span>
          </div>

          <h1 className="font-display text-5xl sm:text-7xl font-bold leading-[1.1] tracking-tight text-white">
            Vast Intelligence, <br />
            <span className="text-gradient">Seamless Onboarding.</span>
          </h1>

          <p className="font-sans text-lg text-text-muted leading-relaxed max-w-xl">
            A high-end, AI-engineered learning pathway generator. 
            We analyze skill gaps between candidates and target roles with unprecedented precision.
          </p>

          <div className="pt-4 flex items-center space-x-6">
            <Link href="/upload">
              <button className="glass-button px-8 py-4 rounded-full flex items-center space-x-3 text-sm font-medium tracking-wide">
                <span>Start Engine</span>
                <ArrowRight className="w-4 h-4" />
              </button>
            </Link>
            <div className="font-mono text-xs text-text-muted flex flex-col">
              <span>STATUS: [AWAITING_INPUT]</span>
              <span>LATENCY: &lt;12ms</span>
            </div>
          </div>
        </motion.div>

        {/* Right Column: Floating Technical Glass Card */}
        <motion.div 
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 1, delay: 0.2, ease: "easeOut" }}
          className="relative lg:ml-auto w-full max-w-md"
        >
          {/* Decorative Elements */}
          <div className="absolute -inset-1 bg-gradient-to-r from-accent/20 to-primary/20 rounded-[2rem] blur-xl opacity-50" />
          
          <div className="glass-card p-8 relative overflow-hidden group">
            {/* Inner glow on hover */}
            <div className="absolute inset-0 bg-accent/5 opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
            
            <div className="flex items-center justify-between mb-8 border-b border-white/5 pb-4">
              <div className="flex items-center space-x-3">
                <Cpu className="w-5 h-5 text-accent" />
                <span className="font-display font-medium text-white">System Telemetry</span>
              </div>
              <span className="font-mono text-[10px] text-accent/80 border border-accent/20 px-2 py-1 rounded">LIVE</span>
            </div>

            <div className="space-y-6">
              <div className="flex flex-col space-y-2">
                <span className="font-mono text-xs text-text-muted">CORE_LOAD</span>
                <div className="flex items-end space-x-3">
                  <span className="font-mono text-3xl text-white">{metrics.cpu}</span>
                  <div className="h-8 flex-1 flex items-end space-x-1 opacity-50 pb-1">
                    {[40, 60, 45, 80, 50, 65, 30].map((h, i) => (
                      <motion.div 
                        key={i}
                        animate={{ height: [`${h}%`, `${Math.random() * 100}%`, `${h}%`] }}
                        transition={{ duration: 2, repeat: Infinity, delay: i * 0.1 }}
                        className="w-full bg-accent/40 rounded-t-sm"
                      />
                    ))}
                  </div>
                </div>
              </div>

              <div className="flex flex-col space-y-2">
                <span className="font-mono text-xs text-text-muted">NEURAL_ACCURACY</span>
                <span className="font-mono text-3xl text-primary">{metrics.accuracy}</span>
              </div>
              
              <div className="pt-4 border-t border-white/5">
                <div className="font-mono text-[11px] text-text-muted leading-relaxed">
                  <span className="text-accent">{">"}</span> INITIALIZING GROUNDING PROTOCOL...<br />
                  <span className="text-accent">{">"}</span> CONNECTED TO SUPABASE PGVECTOR...<br />
                  <span className="text-accent">{">"}</span> READY FOR DOCUMENT INGESTION.
                </div>
              </div>
            </div>
          </div>
        </motion.div>
      </div>

      {/* Features Overview */}
      <motion.div 
        initial={{ opacity: 0, y: 30 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.8, delay: 0.4 }}
        className="w-full mt-32 grid md:grid-cols-3 gap-6"
      >
        {[
          { icon: Activity, title: "Neural Mapping", desc: "Advanced semantic analysis of candidate resumes." },
          { icon: ShieldCheck, title: "Grounding Protocol", desc: "No hallucinations. Real courses, verifiable paths." },
          { icon: Cpu, title: "Adaptive Velocity", desc: "Sub-second processing utilizing multi-agent graphs." }
        ].map((feat, i) => (
          <div key={i} className="glass-card p-6 border-transparent hover:border-accent/20 transition-colors duration-300">
            <feat.icon className="w-6 h-6 text-accent mb-4" />
            <h3 className="font-display font-medium text-lg text-white mb-2">{feat.title}</h3>
            <p className="font-sans text-sm text-text-muted leading-relaxed">{feat.desc}</p>
          </div>
        ))}
      </motion.div>
    </div>
  );
}
