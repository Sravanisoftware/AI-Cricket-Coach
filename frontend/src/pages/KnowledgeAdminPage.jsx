import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Database, Trash2, Upload } from "lucide-react";
import { extractErrorMessage } from "../api/client";
import { knowledgeApi } from "../api/endpoints";
import { Badge, Button, Card, ErrorBanner, Input, Select } from "../components/ui/UI";
import { useAuth } from "../context/AuthContext";

export default function KnowledgeAdminPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const canManage = user?.role === "coach" || user?.role === "admin";

  const [file, setFile] = useState(null);
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("batting");
  const [skillLevel, setSkillLevel] = useState("all");

  const { data: docs = [], isLoading } = useQuery({
    queryKey: ["knowledge-docs"],
    queryFn: knowledgeApi.list,
  });

  const seedMutation = useMutation({
    mutationFn: knowledgeApi.seed,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["knowledge-docs"] }),
  });

  const uploadMutation = useMutation({
    mutationFn: knowledgeApi.upload,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["knowledge-docs"] });
      setFile(null);
      setTitle("");
    },
  });

  const deleteMutation = useMutation({
    mutationFn: knowledgeApi.remove,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["knowledge-docs"] }),
  });

  const handleUpload = (e) => {
    e.preventDefault();
    if (!file) return;
    const formData = new FormData();
    formData.append("file", file);
    if (title.trim()) formData.append("title", title.trim());
    formData.append("category", category);
    formData.append("skill_level", skillLevel);
    uploadMutation.mutate(formData);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Coaching Knowledge Base (RAG)</h1>
          <p className="text-sm text-slate-400">
            Curated and uploaded cricket coaching documents indexed in PostgreSQL pgvector using
            Gemini Embeddings.
          </p>
        </div>
        {canManage && (
          <Button
            size="sm"
            variant="secondary"
            loading={seedMutation.isPending}
            onClick={() => seedMutation.mutate()}
          >
            <Database className="h-4 w-4" />
            Sync Curated Guides
          </Button>
        )}
      </div>

      {canManage && (
        <Card>
          <form onSubmit={handleUpload} className="space-y-4">
            <h2 className="text-base font-semibold text-white">Upload Coaching Manual</h2>
            {uploadMutation.isError && (
              <ErrorBanner message={extractErrorMessage(uploadMutation.error)} />
            )}
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <Input
                label="Document Title (optional)"
                placeholder="e.g. Left-Arm Spin Variations"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
              />
              <Select
                label="Category"
                value={category}
                onChange={(e) => setCategory(e.target.value)}
              >
                <option value="batting">Batting</option>
                <option value="pace_bowling">Pace Bowling</option>
                <option value="spin_bowling">Spin Bowling</option>
                <option value="fielding">Fielding & Keeping</option>
                <option value="tactics">Tactics</option>
                <option value="fitness">Fitness</option>
                <option value="laws_of_cricket">Laws of Cricket</option>
              </Select>
              <Select
                label="Skill Level"
                value={skillLevel}
                onChange={(e) => setSkillLevel(e.target.value)}
              >
                <option value="all">All Levels</option>
                <option value="beginner">Beginner</option>
                <option value="club">Club</option>
                <option value="academy">Academy</option>
                <option value="professional">Professional</option>
              </Select>
            </div>
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
              <input
                type="file"
                accept=".md,.txt,.pdf"
                required
                onChange={(e) => setFile(e.target.files?.[0] || null)}
                className="text-xs text-slate-300 file:mr-3 file:rounded-lg file:border-0 file:bg-slate-800 file:px-3 file:py-2 file:text-xs file:font-semibold file:text-emerald-300 hover:file:bg-slate-700"
              />
              <Button type="submit" loading={uploadMutation.isPending} disabled={!file}>
                <Upload className="h-4 w-4" />
                Ingest into Knowledge Base
              </Button>
            </div>
          </form>
        </Card>
      )}

      <Card className="space-y-3">
        <h2 className="text-base font-semibold text-white">Indexed Documents ({docs.length})</h2>
        {isLoading ? (
          <p className="text-sm text-slate-400">Loading documents...</p>
        ) : docs.length === 0 ? (
          <p className="text-sm text-slate-400">
            No documents indexed yet. Coaches or admins can sync the curated guides above.
          </p>
        ) : (
          <div className="space-y-2.5">
            {docs.map((doc) => (
              <div
                key={doc.id}
                className="flex items-center justify-between gap-3 rounded-xl border border-slate-800 bg-slate-950/80 p-3.5 text-sm"
              >
                <div className="space-y-1 min-w-0">
                  <p className="font-semibold text-white truncate">{doc.title}</p>
                  <div className="flex flex-wrap gap-1.5">
                    <Badge tone="emerald">{doc.category}</Badge>
                    <Badge tone="slate">{doc.source_type}</Badge>
                    <Badge tone="slate">{doc.chunk_count} chunks</Badge>
                    <Badge tone={doc.status === "indexed" ? "emerald" : "rose"}>
                      {doc.status}
                    </Badge>
                  </div>
                </div>
                {canManage && (
                  <button
                    type="button"
                    onClick={() => deleteMutation.mutate(doc.id)}
                    className="p-2 text-slate-400 hover:text-rose-400"
                    title="Delete document"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
