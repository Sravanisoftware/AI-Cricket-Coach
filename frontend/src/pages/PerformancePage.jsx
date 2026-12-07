import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Trash2 } from "lucide-react";
import { extractErrorMessage } from "../api/client";
import { performanceApi } from "../api/endpoints";
import {
  Badge,
  Button,
  Card,
  ErrorBanner,
  Input,
  Select,
  Textarea,
} from "../components/ui/UI";

const todayISO = () => new Date().toISOString().split("T")[0];

export default function PerformancePage() {
  const queryClient = useQueryClient();
  const [form, setForm] = useState({
    session_date: todayISO(),
    session_type: "nets",
    runs_scored: "",
    balls_faced: "",
    dismissal_type: "",
    overs_bowled: "",
    wickets_taken: "",
    runs_conceded: "",
    rpe_score: "7",
    self_reflection: "",
  });

  const { data: logs = [] } = useQuery({
    queryKey: ["performance-logs"],
    queryFn: () => performanceApi.list(30),
  });
  const { data: summary } = useQuery({
    queryKey: ["performance-summary"],
    queryFn: () => performanceApi.summary(15),
  });

  const createMutation = useMutation({
    mutationFn: performanceApi.create,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["performance-logs"] });
      queryClient.invalidateQueries({ queryKey: ["performance-summary"] });
      setForm((prev) => ({
        ...prev,
        runs_scored: "",
        balls_faced: "",
        dismissal_type: "",
        overs_bowled: "",
        wickets_taken: "",
        runs_conceded: "",
        self_reflection: "",
      }));
    },
  });

  const deleteMutation = useMutation({
    mutationFn: performanceApi.remove,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["performance-logs"] });
      queryClient.invalidateQueries({ queryKey: ["performance-summary"] });
    },
  });

  const toIntOrNull = (val) => (val === "" ? null : parseInt(val, 10));
  const toFloatOrNull = (val) => (val === "" ? null : parseFloat(val));

  const handleSubmit = (e) => {
    e.preventDefault();
    createMutation.mutate({
      session_date: form.session_date,
      session_type: form.session_type,
      runs_scored: toIntOrNull(form.runs_scored),
      balls_faced: toIntOrNull(form.balls_faced),
      dismissal_type: form.dismissal_type.trim() || null,
      overs_bowled: toFloatOrNull(form.overs_bowled),
      wickets_taken: toIntOrNull(form.wickets_taken),
      runs_conceded: toIntOrNull(form.runs_conceded),
      rpe_score: toIntOrNull(form.rpe_score),
      self_reflection: form.self_reflection.trim() || null,
    });
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Performance & Session Logs</h1>
        <p className="text-sm text-slate-400">
          Log net practice, matches, and workload RPE so your AI Coach spots form and dismissal
          patterns.
        </p>
      </div>

      {summary && (
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
          <Card>
            <p className="text-xs text-slate-400">Total Runs</p>
            <p className="text-xl font-bold text-white">{summary.total_runs}</p>
          </Card>
          <Card>
            <p className="text-xs text-slate-400">Strike Rate</p>
            <p className="text-xl font-bold text-emerald-400">
              {summary.batting_strike_rate ?? "—"}
            </p>
          </Card>
          <Card>
            <p className="text-xs text-slate-400">Wickets / Overs</p>
            <p className="text-xl font-bold text-white">
              {summary.total_wickets} / {summary.total_overs}
            </p>
          </Card>
          <Card>
            <p className="text-xs text-slate-400">Economy / Avg RPE</p>
            <p className="text-xl font-bold text-amber-300">
              {summary.bowling_economy ?? "—"} / {summary.average_rpe ?? "—"}
            </p>
          </Card>
        </div>
      )}

      <Card>
        <h2 className="text-base font-semibold text-white mb-4">Log New Session</h2>
        <form onSubmit={handleSubmit} className="space-y-4">
          {createMutation.isError && (
            <ErrorBanner message={extractErrorMessage(createMutation.error)} />
          )}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <Input
              label="Date"
              type="date"
              required
              value={form.session_date}
              onChange={(e) => setForm({ ...form, session_date: e.target.value })}
            />
            <Select
              label="Session Type"
              value={form.session_type}
              onChange={(e) => setForm({ ...form, session_type: e.target.value })}
            >
              <option value="nets">Nets</option>
              <option value="match">Match</option>
              <option value="skill_drill">Skill Drill</option>
              <option value="fitness">Fitness / S&C</option>
            </Select>
            <Input
              label="Session RPE (1-10)"
              type="number"
              min={1}
              max={10}
              value={form.rpe_score}
              onChange={(e) => setForm({ ...form, rpe_score: e.target.value })}
            />
            <Input
              label="Runs Scored"
              type="number"
              min={0}
              value={form.runs_scored}
              onChange={(e) => setForm({ ...form, runs_scored: e.target.value })}
            />
            <Input
              label="Balls Faced"
              type="number"
              min={0}
              value={form.balls_faced}
              onChange={(e) => setForm({ ...form, balls_faced: e.target.value })}
            />
            <Input
              label="Dismissal Type"
              placeholder="e.g. LBW, Caught Slip, Not Out"
              value={form.dismissal_type}
              onChange={(e) => setForm({ ...form, dismissal_type: e.target.value })}
            />
            <Input
              label="Overs Bowled"
              type="number"
              step="0.1"
              min={0}
              value={form.overs_bowled}
              onChange={(e) => setForm({ ...form, overs_bowled: e.target.value })}
            />
            <Input
              label="Wickets Taken"
              type="number"
              min={0}
              value={form.wickets_taken}
              onChange={(e) => setForm({ ...form, wickets_taken: e.target.value })}
            />
            <Input
              label="Runs Conceded"
              type="number"
              min={0}
              value={form.runs_conceded}
              onChange={(e) => setForm({ ...form, runs_conceded: e.target.value })}
            />
          </div>
          <Textarea
            label="Session Reflection"
            rows={2}
            placeholder="What felt strong? What technical issues showed up?"
            value={form.self_reflection}
            onChange={(e) => setForm({ ...form, self_reflection: e.target.value })}
          />
          <Button type="submit" loading={createMutation.isPending}>
            Save Session Log
          </Button>
        </form>
      </Card>

      <Card>
        <h2 className="text-base font-semibold text-white mb-4">Recent Sessions</h2>
        {logs.length === 0 ? (
          <p className="text-sm text-slate-400">No sessions logged yet.</p>
        ) : (
          <div className="space-y-3">
            {logs.map((log) => (
              <div
                key={log.id}
                className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between rounded-xl border border-slate-800 bg-slate-950/80 p-3.5 text-sm"
              >
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-semibold text-white">{log.session_date}</span>
                    <Badge tone="emerald">{log.session_type}</Badge>
                    {log.rpe_score && <Badge tone="amber">RPE {log.rpe_score}</Badge>}
                  </div>
                  <p className="text-xs text-slate-300">
                    {log.runs_scored !== null && `Batting: ${log.runs_scored} (${log.balls_faced ?? 0}b)`}
                    {log.dismissal_type && ` · ${log.dismissal_type}`}
                    {log.overs_bowled !== null &&
                      ` | Bowling: ${log.wickets_taken ?? 0}/${log.runs_conceded ?? 0} (${log.overs_bowled} ov)`}
                  </p>
                  {log.self_reflection && (
                    <p className="text-xs text-slate-400">{log.self_reflection}</p>
                  )}
                </div>
                <button
                  type="button"
                  onClick={() => deleteMutation.mutate(log.id)}
                  className="self-start sm:self-center p-2 text-slate-400 hover:text-rose-400"
                  title="Delete log"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
