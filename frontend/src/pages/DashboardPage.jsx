import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import {
  Activity,
  Award,
  CalendarCheck,
  Flame,
  MessageSquareText,
  Target,
  TrendingUp,
} from "lucide-react";
import { performanceApi, profileApi, quizApi, trainingApi } from "../api/endpoints";
import { Badge, Button, Card } from "../components/ui/UI";
import { useAuth } from "../context/AuthContext";

export default function DashboardPage() {
  const { user } = useAuth();

  const { data: profile } = useQuery({ queryKey: ["profile"], queryFn: profileApi.get });
  const { data: summary } = useQuery({
    queryKey: ["performance-summary"],
    queryFn: () => performanceApi.summary(15),
  });
  const { data: plans = [] } = useQuery({
    queryKey: ["training-plans"],
    queryFn: trainingApi.list,
  });
  const { data: attempts = [] } = useQuery({
    queryKey: ["quiz-attempts"],
    queryFn: quizApi.attempts,
  });

  const activePlan = plans.find((p) => p.status === "active") || plans[0];
  const completedDrills = activePlan?.drills?.filter((d) => d.is_completed).length || 0;
  const totalDrills = activePlan?.drills?.length || 0;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">
            Welcome back, {user?.full_name?.split(" ")[0]}
          </h1>
          <p className="text-sm text-slate-400">
            Your personalized cricket development hub backed by RAG & Gemini AI.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link to="/coach?topic=batting">
            <Button size="sm">
              <MessageSquareText className="h-4 w-4" />
              Batting Coach
            </Button>
          </Link>
          <Link to="/coach?topic=pace_bowling">
            <Button variant="secondary" size="sm">
              <Target className="h-4 w-4" />
              Bowling Coach
            </Button>
          </Link>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium uppercase">Logged Sessions</span>
            <Activity className="h-4 w-4 text-emerald-400" />
          </div>
          <p className="mt-2 text-2xl font-bold text-white">{summary?.total_sessions ?? 0}</p>
          <p className="mt-1 text-xs text-slate-400">
            Avg RPE: {summary?.average_rpe ? `${summary.average_rpe}/10` : "No RPE logged"}
          </p>
        </Card>

        <Card>
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium uppercase">Batting Form</span>
            <TrendingUp className="h-4 w-4 text-emerald-400" />
          </div>
          <p className="mt-2 text-2xl font-bold text-white">{summary?.total_runs ?? 0} runs</p>
          <p className="mt-1 text-xs text-slate-400">
            Strike Rate: {summary?.batting_strike_rate ?? "—"}
          </p>
        </Card>

        <Card>
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium uppercase">Bowling Output</span>
            <Flame className="h-4 w-4 text-amber-400" />
          </div>
          <p className="mt-2 text-2xl font-bold text-white">{summary?.total_wickets ?? 0} wkts</p>
          <p className="mt-1 text-xs text-slate-400">
            {summary?.total_overs ?? 0} overs · Econ {summary?.bowling_economy ?? "—"}
          </p>
        </Card>

        <Card>
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium uppercase">Quizzes Completed</span>
            <Award className="h-4 w-4 text-emerald-400" />
          </div>
          <p className="mt-2 text-2xl font-bold text-white">{attempts.length}</p>
          <p className="mt-1 text-xs text-slate-400">
            {attempts[0]
              ? `Latest: ${attempts[0].score}/${attempts[0].total_questions}`
              : "Take a coaching quiz"}
          </p>
        </Card>
      </div>

      {/* Profile & Active Plan */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold text-white">Player Profile</h2>
            <Link to="/profile" className="text-xs font-semibold text-emerald-400 hover:underline">
              Edit Profile
            </Link>
          </div>
          {profile ? (
            <div className="space-y-3 text-sm">
              <div className="flex flex-wrap gap-2">
                <Badge tone="emerald">{profile.playing_role.replace("_", " ")}</Badge>
                <Badge tone="slate">{profile.batting_style.replace("_", " ")}</Badge>
                <Badge tone="slate">{profile.bowling_style.replaceAll("_", " ")}</Badge>
                <Badge tone="amber">{profile.experience_level}</Badge>
              </div>
              <div>
                <p className="text-xs font-medium text-slate-400">Primary Goals</p>
                <p className="text-slate-200 mt-0.5">
                  {profile.primary_goals || "Add your seasonal goals in Player Profile."}
                </p>
              </div>
              {profile.injury_notes && (
                <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-200">
                  <strong>Injury / Load Note:</strong> {profile.injury_notes}
                </div>
              )}
            </div>
          ) : (
            <p className="text-sm text-slate-400">Loading player profile...</p>
          )}
        </Card>

        <Card className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold text-white">Active Training Plan</h2>
            <Link to="/training" className="text-xs font-semibold text-emerald-400 hover:underline">
              Manage Plans
            </Link>
          </div>
          {activePlan ? (
            <div className="space-y-3">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="font-semibold text-emerald-300">{activePlan.title}</p>
                  <p className="text-xs text-slate-400">Focus: {activePlan.focus_area}</p>
                </div>
                <Badge tone="emerald">
                  {completedDrills}/{totalDrills} drills
                </Badge>
              </div>
              <div className="h-2 w-full overflow-hidden rounded-full bg-slate-800">
                <div
                  className="h-full bg-emerald-500 transition-all"
                  style={{
                    width: totalDrills ? `${Math.round((completedDrills / totalDrills) * 100)}%` : "0%",
                  }}
                />
              </div>
              <p className="text-xs text-slate-400 line-clamp-3">{activePlan.ai_rationale}</p>
            </div>
          ) : (
            <div className="space-y-3">
              <p className="text-sm text-slate-400">
                No training plan yet. Generate a personalized 5-day cricket plan grounded in our
                coaching drills.
              </p>
              <Link to="/training">
                <Button size="sm">
                  <CalendarCheck className="h-4 w-4" />
                  Generate Training Plan
                </Button>
              </Link>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
