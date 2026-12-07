import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckSquare, Sparkles, Square } from "lucide-react";
import { extractErrorMessage } from "../api/client";
import { trainingApi } from "../api/endpoints";
import {
  Badge,
  Button,
  Card,
  ErrorBanner,
  Input,
  Select,
  Textarea,
} from "../components/ui/UI";

export default function TrainingPlansPage() {
  const queryClient = useQueryClient();
  const [form, setForm] = useState({
    focus_area: "Batting against outswing & front-foot alignment",
    days_per_week: 5,
    session_duration_mins: 60,
    additional_context: "",
  });

  const { data: plans = [], isLoading } = useQuery({
    queryKey: ["training-plans"],
    queryFn: trainingApi.list,
  });

  const generateMutation = useMutation({
    mutationFn: trainingApi.generate,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["training-plans"] });
    },
  });

  const toggleDrillMutation = useMutation({
    mutationFn: ({ drillId, is_completed, player_feedback }) =>
      trainingApi.updateDrill(drillId, { is_completed, player_feedback }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["training-plans"] });
    },
  });

  const handleGenerate = (e) => {
    e.preventDefault();
    generateMutation.mutate({
      ...form,
      days_per_week: Number(form.days_per_week),
      session_duration_mins: Number(form.session_duration_mins),
      additional_context: form.additional_context.trim() || null,
    });
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Personalized Training Plans</h1>
        <p className="text-sm text-slate-400">
          Generate structured weekly cricket drill schedules adapted to your profile, recent logs,
          and RAG drills.
        </p>
      </div>

      {/* Generator Card */}
      <Card>
        <form onSubmit={handleGenerate} className="space-y-4">
          <div className="flex items-center gap-2 text-emerald-400 text-sm font-semibold">
            <Sparkles className="h-4 w-4" />
            Generate New AI Weekly Plan
          </div>
          {generateMutation.isError && (
            <ErrorBanner message={extractErrorMessage(generateMutation.error)} />
          )}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <Input
              label="Focus Area"
              required
              value={form.focus_area}
              onChange={(e) => setForm({ ...form, focus_area: e.target.value })}
            />
            <Select
              label="Training Days / Week"
              value={form.days_per_week}
              onChange={(e) => setForm({ ...form, days_per_week: e.target.value })}
            >
              {[2, 3, 4, 5, 6, 7].map((d) => (
                <option key={d} value={d}>
                  {d} Days
                </option>
              ))}
            </Select>
            <Select
              label="Target Session Duration"
              value={form.session_duration_mins}
              onChange={(e) => setForm({ ...form, session_duration_mins: e.target.value })}
            >
              {[30, 45, 60, 75, 90, 120].map((m) => (
                <option key={m} value={m}>
                  {m} mins
                </option>
              ))}
            </Select>
          </div>
          <Textarea
            label="Additional Context (optional)"
            rows={2}
            placeholder="e.g. Preparing for turf T20 tournament, access to bowling machine on Wednesdays"
            value={form.additional_context}
            onChange={(e) => setForm({ ...form, additional_context: e.target.value })}
          />
          <Button type="submit" loading={generateMutation.isPending}>
            Generate Plan with Gemini
          </Button>
        </form>
      </Card>

      {/* Plans List */}
      {isLoading ? (
        <p className="text-sm text-slate-400">Loading training plans...</p>
      ) : plans.length === 0 ? (
        <Card>
          <p className="text-sm text-slate-400 text-center py-6">
            No training plans generated yet. Use the form above to build your first week.
          </p>
        </Card>
      ) : (
        <div className="space-y-6">
          {plans.map((plan) => (
            <Card key={plan.id} className="space-y-4">
              <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <h2 className="text-lg font-bold text-white">{plan.title}</h2>
                  <p className="text-xs text-slate-400">
                    Focus: {plan.focus_area} · {plan.start_date} to {plan.end_date}
                  </p>
                </div>
                <Badge tone="emerald">{plan.status}</Badge>
              </div>
              {plan.ai_rationale && (
                <p className="rounded-xl bg-slate-950/70 p-3 text-xs text-slate-300 border border-slate-800">
                  {plan.ai_rationale}
                </p>
              )}
              <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                {plan.drills.map((drill) => (
                  <div
                    key={drill.id}
                    className={`rounded-xl border p-4 transition ${
                      drill.is_completed
                        ? "border-emerald-500/40 bg-emerald-500/5"
                        : "border-slate-800 bg-slate-950/80"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <span className="text-[11px] font-semibold uppercase text-emerald-400">
                          Day {drill.day_number} · {drill.duration_mins} mins · {drill.category}
                        </span>
                        <h3 className="text-sm font-semibold text-white mt-0.5">{drill.title}</h3>
                      </div>
                      <button
                        type="button"
                        onClick={() =>
                          toggleDrillMutation.mutate({
                            drillId: drill.id,
                            is_completed: !drill.is_completed,
                            player_feedback: drill.player_feedback,
                          })
                        }
                        className="text-emerald-400 hover:text-emerald-300"
                        title="Toggle drill completion"
                      >
                        {drill.is_completed ? (
                          <CheckSquare className="h-5 w-5" />
                        ) : (
                          <Square className="h-5 w-5 text-slate-500" />
                        )}
                      </button>
                    </div>
                    <p className="mt-2 text-xs text-slate-300 leading-relaxed whitespace-pre-line">
                      {drill.instructions}
                    </p>
                  </div>
                ))}
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
