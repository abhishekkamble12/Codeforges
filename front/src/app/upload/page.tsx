"use client";

import { useState, useCallback, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useRouter } from "next/navigation";
import { Upload, FileText, Briefcase, X, CheckCircle, AlertCircle } from "lucide-react";
import { api } from "@/lib/api";

function DropZone({
  label, icon: Icon, file, onFile, onClear, accept
}: {
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  file: File | null;
  onFile: (f: File) => void;
  onClear: () => void;
  accept: string;
}) {
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragging(false);
    const f = e.dataTransfer.files[0];
    if (f) onFile(f);
  }, [onFile]);

  return (
    <motion.div
      className={`relative flex flex-col items-center justify-center rounded-2xl p-8 min-h-[240px] cursor-pointer transition-all duration-300 ${
        dragging
          ? "bg-accent/10 border-2 border-accent shadow-[0_0_40px_rgba(34,197,94,0.2)]"
          : file
          ? "bg-[#0d1f14]/60 border border-accent/30"
          : "bg-[#11192e]/50 border border-white/5 hover:border-accent/20 hover:bg-[#11192e]/80"
      } backdrop-blur-xl`}
      onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
      onDragLeave={() => setDragging(false)}
      onDrop={handleDrop}
      onClick={() => !file && inputRef.current?.click()}
      whileHover={{ scale: 1.01 }}
      whileTap={{ scale: 0.99 }}
    >
      <input
        ref={inputRef}
        type="file"
        accept={accept}
        className="hidden"
        onChange={(e) => e.target.files?.[0] && onFile(e.target.files[0])}
      />

      <AnimatePresence mode="wait">
        {file ? (
          <motion.div
            key="file"
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0 }}
            className="flex flex-col items-center space-y-3 text-center"
          >
            <CheckCircle className="w-10 h-10 text-accent" />
            <span className="font-mono text-sm text-accent">{file.name}</span>
            <span className="font-mono text-xs text-text-muted">{(file.size / 1024).toFixed(1)} KB</span>
            <button
              onClick={(e) => { e.stopPropagation(); onClear(); }}
              className="mt-2 flex items-center space-x-1 text-xs font-mono text-text-muted hover:text-white transition-colors"
            >
              <X className="w-3 h-3" /><span>Remove</span>
            </button>
          </motion.div>
        ) : (
          <motion.div
            key="empty"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="flex flex-col items-center space-y-4 text-center"
          >
            <div className="w-14 h-14 rounded-xl bg-white/5 flex items-center justify-center">
              <Icon className="w-7 h-7 text-text-muted" />
            </div>
            <div>
              <p className="font-display font-medium text-white">{label}</p>
              <p className="font-mono text-xs text-text-muted mt-1">DROP_FILE or click to browse</p>
            </div>
            <p className="font-mono text-[10px] text-text-muted/60">PDF · DOCX · TXT · max 10MB</p>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}

export default function UploadPage() {
  const router = useRouter();
  const [resume, setResume] = useState<File | null>(null);
  const [jd, setJd] = useState<File | null>(null);
  const [name, setName] = useState("");
  const [role, setRole] = useState("");
  const [company, setCompany] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async () => {
    if (!resume || !jd || !name || !role) {
      setError("ERROR: All fields + documents required.");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const uploadRes = await api.uploadDocuments(resume, jd);
      sessionStorage.setItem("session_id", uploadRes.session_id);
      sessionStorage.setItem("candidate_name", name);
      sessionStorage.setItem("target_role", role);
      sessionStorage.setItem("company", company);

      await api.analyzeCandidate(uploadRes.session_id, name, role, company);
      router.push("/processing");
    } catch (err: unknown) {
      // FastAPI returns errors like: { "detail": "..." }
      const responseData = (err as { response?: { data?: unknown } }).response?.data;
      const detail =
        typeof responseData === "string"
          ? responseData
          : typeof responseData === "object" && responseData
            ? (responseData as { detail?: unknown }).detail
            : undefined;

      const fallback =
        typeof (err as { message?: unknown }).message === "string"
          ? (err as { message: string }).message
          : "Upload failed. Please try again.";
      console.error("Upload failed:", err);
      setError((typeof detail === "string" ? detail : "") || fallback);
      setLoading(false);
    }
  };

  return (
    <div className="w-full max-w-4xl mx-auto py-12 flex flex-col space-y-10">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="space-y-2"
      >
        <span className="font-mono text-xs text-accent tracking-widest uppercase">Step 01 / Initialize</span>
        <h1 className="font-display text-4xl font-bold text-white">Document Ingestion</h1>
        <p className="font-sans text-text-muted">Upload candidate resume and target job description to begin analysis.</p>
      </motion.div>

      {/* Drop Zones */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
        className="grid md:grid-cols-2 gap-4"
      >
        <DropZone
          label="Candidate Resume"
          icon={FileText}
          file={resume}
          onFile={setResume}
          onClear={() => setResume(null)}
          accept=".pdf,.docx,.txt"
        />
        <DropZone
          label="Job Description"
          icon={Briefcase}
          file={jd}
          onFile={setJd}
          onClear={() => setJd(null)}
          accept=".pdf,.docx,.txt"
        />
      </motion.div>

      {/* Form Fields */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.2 }}
        className="glass-card p-8 space-y-6"
      >
        <h2 className="font-mono text-xs text-text-muted tracking-wider uppercase">Candidate Metadata</h2>
        <div className="grid md:grid-cols-3 gap-6">
          {[
            { label: "CANDIDATE_NAME", value: name, onChange: setName, placeholder: "e.g. Jane Smith" },
            { label: "TARGET_ROLE", value: role, onChange: setRole, placeholder: "e.g. Senior UX Designer" },
            { label: "COMPANY", value: company, onChange: setCompany, placeholder: "e.g. Acme Corp (optional)" },
          ].map((field) => (
            <div key={field.label} className="flex flex-col space-y-2">
              <label className="font-mono text-[10px] text-text-muted tracking-wider">{field.label}</label>
              <input
                type="text"
                value={field.value}
                onChange={(e) => field.onChange(e.target.value)}
                placeholder={field.placeholder}
                className="bg-[#070d1f] border-0 border-b border-white/10 focus:border-accent text-white font-mono text-sm px-0 py-2 outline-none placeholder:text-text-muted/40 transition-colors duration-200"
              />
            </div>
          ))}
        </div>
      </motion.div>

      {/* Error */}
      <AnimatePresence>
        {error && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            className="flex items-center space-x-2 font-mono text-sm text-red-400"
          >
            <AlertCircle className="w-4 h-4" />
            <span>{error}</span>
          </motion.div>
        )}
      </AnimatePresence>

      {/* CTA */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.3 }}
        className="flex items-center justify-between"
      >
        <span className="font-mono text-xs text-text-muted">
          {resume && jd ? "DOCUMENTS_READY: [TRUE]" : "DOCUMENTS_READY: [FALSE]"}
        </span>
        <button
          id="initialize-analysis-btn"
          onClick={handleSubmit}
          disabled={loading}
          className={`glass-button px-8 py-4 rounded-full text-sm font-medium flex items-center space-x-2 ${loading ? "opacity-50 cursor-not-allowed" : ""}`}
        >
          {loading ? (
            <>
              <span className="font-mono animate-pulse">INITIALIZING...</span>
            </>
          ) : (
            <>
              <Upload className="w-4 h-4" />
              <span>Initialize Analysis</span>
            </>
          )}
        </button>
      </motion.div>
    </div>
  );
}
