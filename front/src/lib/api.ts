import { apiClient } from "./utils";

export interface UploadResponse {
  session_id: string;
  resume_storage_path: string;
  jd_storage_path: string;
  status: string;
}

export interface AnalyzeResponse {
  task_id: string;
  status: string;
  message: string;
}

export interface PathwayStatusResponse {
  session_id: string;
  status: "processing" | "complete" | "failed";
  message: string;
  result?: unknown; // The actual LearningPath when complete
}

export const api = {
  uploadDocuments: async (resumeFile: File, jdFile: File): Promise<UploadResponse> => {
    const formData = new FormData();
    formData.append("resume_file", resumeFile);
    formData.append("jd_file", jdFile);

    const res = await apiClient.post("/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" }
    });
    return res.data;
  },

  analyzeCandidate: async (session_id: string, candidate_name: string, target_role: string, company: string): Promise<AnalyzeResponse> => {
    const payload = { session_id, candidate_name, target_role, company };
    const res = await apiClient.post("/analyze", payload);
    return res.data;
  },

  getPathwayStatus: async (session_id: string): Promise<PathwayStatusResponse> => {
    const res = await apiClient.get(`/pathway/${session_id}`);
    return res.data;
  }
};
