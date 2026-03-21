"use client";

import { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useRouter } from "next/navigation";
import { ChevronDown, ChevronUp, Clock, CheckCircle, Circle, ArrowRight, ExternalLink, Download } from "lucide-react";
import { jsPDF } from "jspdf";
import autoTable from "jspdf-autotable";

type CourseNode = {
  module_id: string;
  skill_name: string;
  course?: {
    title: string;
    provider: string;
    estimated_hours: number;
    format: string;
    url?: string;
  };
  status?: string;
  reasoning_trace?: string;
  prerequisite_module_ids?: string[];
};

const MOCK_PATHWAY: CourseNode[] = [
  {
    module_id: "mod-1",
    skill_name: "Communication",
    course: {
      title: "Business Communication: Writing and Speaking",
      provider: "LinkedIn Learning",
      estimated_hours: 12,
      format: "video",
      url: "https://www.linkedin.com/learning/"
    },
    status: "pending",
    prerequisite_module_ids: []
  },
  {
    module_id: "mod-2",
    skill_name: "Problem Solving",
    course: {
      title: "Creative Problem Solving",
      provider: "Coursera",
      estimated_hours: 8,
      format: "video",
      url: "https://www.coursera.org/"
    },
    status: "pending",
    prerequisite_module_ids: []
  },
  {
    module_id: "mod-3",
    skill_name: "Leadership",
    course: {
      title: "Introduction to Leadership",
      provider: "edX",
      estimated_hours: 10,
      format: "text",
      url: "https://www.edx.org/"
    },
    status: "pending",
    prerequisite_module_ids: ["mod-1"]
  },
  {
    module_id: "mod-4",
    skill_name: "Data Analysis",
    course: {
      title: "Data Analysis with Python",
      provider: "IBM",
      estimated_hours: 20,
      format: "interactive",
      url: "https://www.ibm.com/training/cloud/data-science-professional-certificate"
    },
    status: "pending",
    prerequisite_module_ids: ["mod-2"]
  },
  {
    module_id: "mod-5",
    skill_name: "Project Management",
    course: {
      title: "Agile Project Management",
      provider: "Google",
      estimated_hours: 15,
      format: "video",
      url: "https://grow.google/certificates/project-management/"
    },
    status: "pending",
    prerequisite_module_ids: ["mod-3"]
  },
  {
    module_id: "mod-6",
    skill_name: "Cloud Computing",
    course: {
      title: "AWS Cloud Practitioner Essentials",
      provider: "Amazon",
      estimated_hours: 6,
      format: "video",
      url: "https://aws.amazon.com/training/digital/aws-cloud-practitioner-essentials/"
    },
    status: "pending",
    prerequisite_module_ids: ["mod-4"]
  },
  {
    module_id: "mod-7",
    skill_name: "Cybersecurity Fundamentals",
    course: {
      title: "Introduction to Cybersecurity",
      provider: "Cisco",
      estimated_hours: 10,
      format: "interactive",
      url: "https://www.netacad.com/courses/cybersecurity/introduction-cybersecurity"
    },
    status: "pending",
    prerequisite_module_ids: []
  },
  {
    module_id: "mod-8",
    skill_name: "Machine Learning Basics",
    course: {
      title: "Machine Learning Crash Course",
      provider: "Google",
      estimated_hours: 15,
      format: "interactive",
      url: "https://developers.google.com/machine-learning/crash-course"
    },
    status: "pending",
    prerequisite_module_ids: ["mod-4"]
  },
  {
    module_id: "mod-9",
    skill_name: "UI/UX Design Principles",
    course: {
      title: "UI/UX Design Specialization",
      provider: "CalArts (Coursera)",
      estimated_hours: 40,
      format: "video",
      url: "https://www.coursera.org/specializations/ui-ux-design"
    },
    status: "pending",
    prerequisite_module_ids: []
  },
  {
    module_id: "mod-10",
    skill_name: "Blockchain Fundamentals",
    course: {
      title: "Blockchain Basics",
      provider: "ConsenSys Academy",
      estimated_hours: 8,
      format: "video",
      url: "https://consensys.net/academy/bootcamp/"
    },
    status: "pending",
    prerequisite_module_ids: ["mod-7"]
  }
];

function CourseCard({ node, index, updateStatus, isLast }: { node: CourseNode; index: number; updateStatus: (id: string, status: string) => void; isLast: boolean }) {
  const [expanded, setExpanded] = useState(false);

  const statusIcon = {
    done:       <CheckCircle className="w-4 h-4 text-accent" />,
    "in-progress": <Circle className="w-4 h-4 text-primary animate-pulse" />,
    pending:    <Circle className="w-4 h-4 text-text-muted" />,
  }[node.status ?? "pending"] ?? <Circle className="w-4 h-4 text-text-muted" />;

  const statusColor = {
    done:          "bg-accent/20 text-accent",
    "in-progress": "bg-primary/20 text-primary",
    pending:       "bg-white/5 text-text-muted",
  }[node.status ?? "pending"] ?? "bg-white/5 text-text-muted";

  return (
    <motion.div
      initial={{ opacity: 0, x: -30 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay: index * 0.08 }}
      className="flex space-x-4"
    >
      {/* Timeline track */}
      <div className="flex flex-col items-center">
        <div className={`w-3 h-3 rounded-full mt-5 flex-shrink-0 transition-all duration-500 z-10 ${node.status === "done" ? "bg-accent shadow-[0_0_12px_rgba(34,197,94,1)]" : "bg-white/10 border border-white/20"}`} />
        {!isLast ? (
          <div className={`flex-1 w-[2px] -mt-1 transition-all duration-500 ${node.status === "done" ? "bg-accent shadow-[0_0_10px_rgba(34,197,94,0.8)]" : "bg-white/10"}`} />
        ) : <div className="flex-1 w-[2px] opacity-0" />}
      </div>

      {/* Card */}
      <div className="glass-card flex-1 p-5 mb-4 hover:border-accent/20 transition-all duration-300">
        <div className="flex items-start justify-between">
          <div className="flex-1">
            <div className="flex flex-col mb-1">
              <div className="flex items-center space-x-2">
                {statusIcon}
                <h3 className="font-display font-medium text-white text-lg">{node.course?.title || node.skill_name || "Learning Module"}</h3>
              </div>
              {node.course?.title && node.skill_name && (
                <span className="font-mono text-xs text-text-muted ml-6 mt-1">Skill Gap: {node.skill_name}</span>
              )}
            </div>
            <div className="flex items-center space-x-4 font-mono text-xs text-text-muted mt-2 ml-6">
              {node.course?.provider && <span>[{node.course.provider.toUpperCase()}]</span>}
              {node.course?.format && <span>{node.course.format}</span>}
              {node.course?.estimated_hours ? (
                <span className="flex items-center space-x-1">
                  <Clock className="w-3 h-3" />
                  <span>{node.course.estimated_hours}h</span>
                </span>
              ) : null}
              <span className={`px-2 py-0.5 rounded text-[10px] uppercase ${statusColor}`}>
                {node.status ?? "pending"}
              </span>
            </div>
          </div>

          {node.reasoning_trace && (
            <button
              onClick={() => setExpanded(!expanded)}
              className="ml-4 flex items-center space-x-1 font-mono text-xs text-text-muted hover:text-accent transition-colors"
            >
              <span>{expanded ? "HIDE" : "TRACE"}</span>
              {expanded ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
            </button>
          )}
        </div>

        {/* Prerequisite pills */}
        {node.prerequisite_module_ids && node.prerequisite_module_ids.length > 0 && (
          <div className="flex flex-wrap gap-2 mt-3 pt-3 border-t border-white/5">
            <span className="font-mono text-[10px] text-text-muted mr-1">DEPENDENCIES:</span>
            {node.prerequisite_module_ids.map((p, i) => (
              <span key={i} className="font-mono text-[10px] px-2 py-0.5 rounded bg-white/5 text-text-muted" title={p}>
                → Required module
              </span>
            ))}
          </div>
        )}

        {/* Reasoning Trace */}
        <AnimatePresence>
          {expanded && node.reasoning_trace && (
            <motion.div
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: "auto", opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              className="overflow-hidden"
            >
              <div className="mt-4 pt-4 border-t border-accent/10 font-mono text-xs text-text-muted leading-relaxed bg-[#070d1f]/60 -mx-5 px-5 py-4">
                <span className="text-accent mr-2">AI_REASONING:</span>
                {node.reasoning_trace}
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Action Button */}
        <div className="mt-4 pt-4 flex justify-between items-center border-t border-white/5">
          {node.course?.url ? (
            <a href={node.course.url} target="_blank" rel="noreferrer" className="flex items-center space-x-1 text-xs font-mono text-accent hover:text-white transition-colors">
              <span>LAUNCH RESOURCE</span>
              <ExternalLink className="w-3 h-3" />
            </a>
          ) : <div />}
          <button
            onClick={() => updateStatus(node.module_id, node.status === "done" ? "pending" : "done")}
            className={`font-mono text-xs px-4 py-1.5 rounded-full transition-all duration-300 ${
              node.status === "done"
                ? "bg-white/5 text-text-muted hover:text-white"
                : "bg-accent/10 text-accent hover:bg-accent/20 hover:shadow-[0_0_10px_rgba(34,197,94,0.3)]"
            }`}
          >
            {node.status === "done" ? "UNDO" : "MARK AS DONE"}
          </button>
        </div>
      </div>
    </motion.div>
  );
}

export default function PathwayPage() {
  const router = useRouter();
  const [pathway, setPathway] = useState<CourseNode[]>([]);
  type PathwayMeta = { candidate_name?: string; target_role?: string };
  const [meta, setMeta] = useState<PathwayMeta>({});

  useEffect(() => {
    const raw = sessionStorage.getItem("pathway_result");
    if (!raw) { return; }
    try {
      const data = JSON.parse(raw);
      setPathway(data.learning_pathway || data.learning_path || []);
      setMeta({ candidate_name: data.candidate_name, target_role: data.target_role });
    } catch { /* empty */ }
  }, [router]);

  const updateNodeStatus = (id: string, newStatus: string) => {
    const updated = pathway.map(n => n.module_id === id ? { ...n, status: newStatus } : n);
    setPathway(updated);
    
    // Persist to session storage & local history
    try {
      const raw = sessionStorage.getItem("pathway_result");
      if (raw) {
        const payload = JSON.parse(raw);
        payload.learning_pathway = updated;
        sessionStorage.setItem("pathway_result", JSON.stringify(payload));
        
        // Auto-sync interactive progress to local history
        const sessionId = sessionStorage.getItem("session_id");
        if (sessionId) {
          const histRaw = localStorage.getItem("history");
          if (histRaw) {
            const history = JSON.parse(histRaw);
            const idx = history.findIndex((h: any) => h.id === sessionId);
            if (idx !== -1) {
              history[idx].result = payload;
              localStorage.setItem("history", JSON.stringify(history));
            }
          }
        }
      }
    } catch { /* ignore */ }
  };

  const exportToPDF = () => {
    const doc = new jsPDF();
    
    doc.setFontSize(20);
    doc.setTextColor(40);
    doc.text("Personalized Learning Pathway", 14, 22);
    
    doc.setFontSize(11);
    doc.setTextColor(100);
    doc.text(`Candidate: ${meta.candidate_name ?? "—"}`, 14, 30);
    doc.text(`Target Role: ${meta.target_role ?? "—"}`, 14, 36);
    
    const tableData = pathway.map((mod, idx) => [
      `${idx + 1}. ${mod.course?.title || mod.skill_name}`,
      mod.course?.provider || "N/A",
      mod.course?.estimated_hours ? `${mod.course.estimated_hours}h` : "—",
      mod.course?.url || "—",
      mod.reasoning_trace || ""
    ]);

    autoTable(doc, {
      startY: 45,
      head: [["Module", "Provider", "Time", "Resource Link", "AI Context / Reasoning"]],
      body: tableData,
      headStyles: { fillColor: [41, 128, 185], textColor: 255 },
      styles: { fontSize: 8, cellPadding: 3 },
      columnStyles: {
        0: { cellWidth: 35 },
        1: { cellWidth: 20 },
        2: { cellWidth: 10 },
        3: { cellWidth: 45, textColor: [37, 99, 235] },
        4: { cellWidth: "auto" }
      },
      didDrawCell: (data) => {
        if (data.column.index === 3 && data.cell.raw !== "—" && data.cell.raw !== "Resource Link") {
          const url = data.cell.raw as string;
          if (url.startsWith("http")) {
            doc.link(data.cell.x, data.cell.y, data.cell.width, data.cell.height, { url });
          }
        }
      }
    });

    doc.save(`Pathway-${meta.candidate_name || "export"}.pdf`);
  };

  return (
    <div className="w-full max-w-3xl mx-auto py-12 space-y-8">

      {/* Header */}
      <motion.div initial={{ opacity: 0, y: -20 }} animate={{ opacity: 1, y: 0 }} className="space-y-4">
        <span className="font-mono text-xs text-accent tracking-widest uppercase">Learning Pathway</span>
        
        <div className="flex flex-col md:flex-row md:items-end justify-between border-b border-white/5 pb-6">
          <div>
            <h1 className="font-display text-4xl font-bold text-white">
              {meta.candidate_name ?? "—"} → <span className="text-gradient">{meta.target_role ?? "—"}</span>
            </h1>
            <p className="font-mono text-xs text-text-muted mt-2">{pathway.length} modules · Personalized by AI Engine</p>
          </div>
          
          <button 
            onClick={exportToPDF}
            className="mt-4 md:mt-0 flex items-center space-x-2 font-mono text-xs px-4 py-2 border border-white/10 rounded hover:bg-white/5 transition-colors text-white"
            title="Download PDF with Resources & Links"
          >
            <Download className="w-3 h-3" />
            <span>EXPORT PDF</span>
          </button>
        </div>
      </motion.div>

      {/* Timeline */}
      <div className="pt-4">
        {pathway.length > 0 ? (
          pathway.map((node, i) => (
            <CourseCard 
              key={node.module_id || i} 
              node={node} 
              index={i} 
              updateStatus={updateNodeStatus} 
              isLast={i === pathway.length - 1} 
            />
          ))
        ) : (
          <div className="text-center py-20 font-mono text-text-muted">
            No pathway modules found. <a href="/upload" className="text-accent underline">Try again</a>
          </div>
        )}
      </div>

      {/* View History */}
      <div className="flex justify-end">
        <button
          onClick={() => router.push("/history")}
          className="glass-button px-6 py-3 rounded-full flex items-center space-x-2 text-sm font-medium"
        >
          <span>View History</span>
          <ArrowRight className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
}
